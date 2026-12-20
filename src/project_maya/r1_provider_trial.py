"""Source-only R1 trial path. The external entry gate is closed in this revision."""
import getpass
import hashlib
import ipaddress
import json
import re
import socket
import ssl
import subprocess
import sys
import time
from types import MappingProxyType
import warnings

from .pilot_model_gate import GateError, PilotModelGate
from .r1_offline import Campaign, MANIFEST, PROPOSED_ENDPOINT
from .r1_offline_tls import DeadlineConnection, TLSDispatchGate
from .secrets import SecretRef, WindowsDPAPISecretStore

HOST = "api.openai.com"
PORT = 443
TRIAL_REF = SecretRef.parse("secret://r1/trial/openai")
LIVE_TRIAL_ENABLED = False
_ID = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
_KEY = re.compile(r"[A-Za-z0-9_-]{16,512}\Z")
# Hashes of the exact admitted user messages in the accepted synthetic wire fixtures.
_FIXTURE_HASHES = frozenset({
    "34cd06c8cd706835ab41aba4b6bb0a48df6a634440ee7cf91f915aa61f71bd23",
    "297076146be8a40ce23da4ab6aee84f65afdccfc3d23d7a159810c21d263356e",
    "48478654f7ba187d815b0a21b3f1f3972b343f9241810525a2aaf0747309f562",
    "745faaadf043e6893d09865deb3cc76d4e793d10763fda24ae08baff1dec523b",
    "25f1631c8f2374e22970654240101a75d533776e08eb79955cb02f3e11499dc7",
})


class TrialCampaign(Campaign):
    manifest = MappingProxyType({**MANIFEST, "schema": "maya.r1.trial.campaign.v1",
        "mode": "synthetic-provider-trial", "endpoint": PROPOSED_ENDPOINT,
        "credential_ref": str(TRIAL_REF), "input_microusd_per_million": 750000,
        "output_microusd_per_million": 4500000})


def _require_enabled():
    if LIVE_TRIAL_ENABLED is not True:
        raise GateError(403, "provider_trial_disabled")


def provision_trial_key(root, *, revoke=False):
    _require_enabled()
    _provision(WindowsDPAPISecretStore(root), revoke=revoke)


def _provision(store, *, revoke=False):
    if revoke:
        store.delete(TRIAL_REF)
        return
    if store.contains(TRIAL_REF):
        raise GateError(409, "trial_key_exists")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            value = getpass.getpass("Dedicated trial key: ")
        if not _KEY.fullmatch(value):
            raise ValueError
        store.write(TRIAL_REF, value)
    except Exception:
        raise GateError(403, "trial_key_setup_failed") from None


# A blocking system lookup is isolated in an owned process, not a lingering thread.
# Use one IPv4 address and no fallback. The worker makes no HTTP connections.
_RESOLVER = (
    "import socket,sys; "
    "rows=socket.getaddrinfo(sys.argv[1],443,socket.AF_INET,socket.SOCK_STREAM); "
    "print(rows[0][4][0])"
)


def _resolve_public(deadline, *, worker=_RESOLVER):
    left = deadline - time.monotonic()
    if left <= 0:
        raise TimeoutError
    try:
        result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", worker, HOST],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            timeout=left, check=True)
        address = ipaddress.IPv4Address(result.stdout.decode("ascii").strip())
        if not address.is_global or address.is_multicast:
            raise ValueError
    except subprocess.TimeoutExpired:
        raise TimeoutError from None
    except (subprocess.CalledProcessError, OSError, ValueError):
        raise OSError("provider_resolution_failed") from None
    return str(address)


def _platform_context():
    if sys.platform != "win32":
        raise OSError("provider_trust_platform_unsupported")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.verify_flags |= ssl.VERIFY_X509_STRICT
    roots = b"".join(cert for cert, encoding, trust in ssl.enum_certificates("ROOT")
                    if encoding == "x509_asn" and (trust is True or
                        "1.3.6.1.5.5.7.3.1" in trust))
    if not roots:
        raise OSError("provider_trust_unavailable")
    context.load_verify_locations(cadata=roots)
    return context


class _ProviderConnection(DeadlineConnection):
    def __init__(self, context, seconds, *, deadline, resolve, port=PORT):
        if not context.check_hostname or context.verify_mode != ssl.CERT_REQUIRED:
            raise ValueError("provider_tls_verification_required")
        super().__init__(PORT, context, seconds, deadline=deadline)
        self.host = HOST
        self._resolve, self._peer_port = resolve, port

    def peer(self):
        self.enter("dns_resolution")
        self.remaining()
        address = self._resolve(self.deadline)
        return socket.AF_INET, (str(ipaddress.IPv4Address(address)), self._peer_port)


def open_trial_gate(*args, campaign, secret_root, selected=False, **kwargs):
    if selected is not True:
        raise GateError(403, "provider_trial_not_selected")
    _require_enabled()
    return _TrialGate(*args, campaign=campaign, secret_store=WindowsDPAPISecretStore(secret_root),
        **kwargs)


class _TrialGate(TLSDispatchGate):
    """Internal implementation; no installed entry point or runtime enable flag."""
    policy_target = "model:openai-r1-trial"
    audit_mode = "synthetic-provider-trial"

    def __init__(self, *args, campaign, secret_store, **kwargs):
        if type(campaign) is not TrialCampaign:
            raise GateError(403, "trial_campaign_required")
        self._store_binding = secret_store
        self.provider_request_id = ""
        self.provider_response_id = ""
        self.http_attempts = 0
        self.provider_response_observed = False
        super().__init__(*args, campaign=campaign, secret_store=secret_store,
            upstream_port=PORT, upstream_seconds=30, **kwargs)
        self.destination = PROPOSED_ENDPOINT
        self._bound_scope = self._scope()
        self._audit_scope = MappingProxyType(PilotModelGate.audit_identity(self))

    def _scope(self):
        return super()._scope() + (self.policy_target, str(TRIAL_REF), id(self.secret_store),
            type(self.campaign), self.upstream_seconds)

    def prepare_body(self, raw):
        wire = super().prepare_body(raw)
        content = json.loads(wire)["messages"][1]["content"]
        if hashlib.sha256(content.encode()).hexdigest() not in _FIXTURE_HASHES:
            raise GateError(403, "trial_fixture_not_admitted")
        return wire

    def reserve_dispatch(self):
        try:
            value = self._store_binding.read(TRIAL_REF)
            if not _KEY.fullmatch(value):
                raise ValueError
        except Exception:
            raise GateError(403, "trial_secret_unavailable") from None
        self.campaign.reserve(self.turn, self.body_hash)
        self._credential = value

    def check_commitment(self, raw):
        try:
            super().check_commitment(raw)
            if self._store_binding.read(TRIAL_REF) != self._credential:
                raise GateError(403, "trial_secret_changed")
        except GateError:
            self._credential = None
            raise
        except Exception:
            self._credential = None
            raise GateError(403, "trial_secret_unavailable") from None

    def execute(self, raw):
        try:
            return super().execute(raw)
        finally:
            self._credential = None

    def upstream_headers(self):
        if self._credential is None:
            raise GateError(403, "trial_secret_unavailable")
        return {"Content-Type": "application/json", "Authorization": "Bearer " + self._credential}

    def open_upstream_connection(self, *, deadline):
        _require_enabled()
        return _ProviderConnection(_platform_context(), self.upstream_seconds,
            deadline=deadline, resolve=_resolve_public)

    def upstream_request_started(self):
        self.http_attempts += 1

    def observe_upstream(self, response):
        self.provider_response_observed = True
        value = response.getheader("x-request-id", "")
        if _ID.fullmatch(value) and value.startswith("req_") and self._credential not in value:
            self.provider_request_id = value

    def validate_provider_fields(self, value):
        if self._credential and _contains_credential(value, self._credential):
            raise GateError(502, "response_invalid")

    def validate_response(self, raw):
        if self._credential and self._credential.encode("ascii") in raw:
            raise GateError(502, "response_invalid")
        super().validate_response(raw)
        value = json.loads(raw).get("id")
        if isinstance(value, str) and _ID.fullmatch(value) and value.startswith("chatcmpl-"):
            self.provider_response_id = value

    def event(self, kind, outcome, **extra):
        usage = {k: str(self.usage[k]) for k in ("prompt_tokens", "completion_tokens", "total_tokens")} if self.usage else {}
        super().event(kind, outcome, http_attempts=str(self.http_attempts),
            provider_response_observed=str(self.provider_response_observed).lower(),
            provider_request_id=self.provider_request_id, provider_response_id=self.provider_response_id,
            tls_diagnostic=json.dumps(getattr(self, "transport_diagnostic", {})), **usage, **extra)


def _contains_credential(value, credential):
    if isinstance(value, str):
        return credential in value
    if isinstance(value, dict):
        return any(credential in key or _contains_credential(item, credential)
                   for key, item in value.items())
    if isinstance(value, list):
        return any(_contains_credential(item, credential) for item in value)
    return False
