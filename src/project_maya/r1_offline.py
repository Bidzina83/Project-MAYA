"""R1 offline-only compatibility candidate. No real-provider transport exists here."""
import hashlib
import json
from contextlib import closing
from dataclasses import dataclass
import http.client
from pathlib import Path
import sqlite3
from types import MappingProxyType
from uuid import uuid4

from .pilot_business_memory import MemoryModelGate
from .pilot_model_gate import GateError, strict_json
from .secrets import SecretRef, SecretStoreError
from .r1_token_envelope import BUNDLE_SHA, TextEnvelope

LOGICAL_MODEL = "maya-r1-chat-v1"
PROVIDER_MODEL = "gpt-5.4-mini-2026-03-17"
PROPOSED_ENDPOINT = "https://api.openai.com/v1/chat/completions"
DUMMY_KEY = "maya-r1-offline-dummy-not-a-provider-key"
SECRET_REF = SecretRef.parse("secret://r1/offline/dummy")
PROJECTION = "maya.r1.provider_projection.v2"
SYSTEM_SHA = "adfd45bcad63b4daf79cc044c7402530d154a60d799f2e6537b2607956366a2c"
SYSTEM_PATH = Path(__file__).with_name("r1_system_instruction.txt")
MANIFEST = {
    "schema": "maya.r1.offline.campaign.v2", "mode": "offline-only",
    "model": PROVIDER_MODEL, "attempt_cap": 12, "reserve_microusd": 20000,
    "cap_microusd": 250000, "completion_tokens": 1024,
    "live_enabled": False, "token_budget_qualified": False,
    "projection": PROJECTION, "system_sha256": SYSTEM_SHA, "tokenizer_sha256": BUNDLE_SHA,
    "content_bytes_limit": 4096, "text_token_limit": 4096, "framing_allowance": 4096,
    "framing_mode": "conservative_assumption", "provider_prompt_bound_proven": False,
    "operational_envelope_reviewed": True,
}


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":")).encode()


@dataclass(frozen=True)
class PreparedTransport:
    scope: tuple
    port: int
    body: bytes
    body_sha256: str
    envelope: TextEnvelope


class Campaign:
    """Atomic, single-use reservations, never initialized on an ordinary reopen."""
    manifest = MappingProxyType(MANIFEST)
    def __init__(self, path, campaign_id):
        self.path = Path(path).resolve()
        self.campaign_id = campaign_id

    @classmethod
    def initialize(cls, path):
        path = Path(path)
        # Exclusive creation makes accidental restart/reinitialization a failure.
        with path.open("xb"):
            pass
        campaign_id = uuid4().hex
        try:
            with closing(sqlite3.connect(path)) as db:
                with db:
                    db.execute("PRAGMA synchronous=FULL")
                    db.execute("CREATE TABLE campaign (id TEXT PRIMARY KEY, manifest BLOB NOT NULL)")
                    db.execute("CREATE TABLE reservations (turn TEXT PRIMARY KEY, wire_hash TEXT NOT NULL)")
                    db.execute("INSERT INTO campaign VALUES (?, ?)", (campaign_id, encoded(dict(cls.manifest))))
        except Exception:
            # Retain failed initialization. Never repair/reset it automatically.
            raise GateError(503, "campaign_initialization_failed") from None
        return cls(path, campaign_id)

    def reserve(self, turn, wire_hash):
        if not isinstance(turn, str) or not turn or len(turn) > 64:
            raise GateError(400, "reservation_binding")
        if (not isinstance(wire_hash, str) or len(wire_hash) != 64
                or any(c not in "0123456789abcdef" for c in wire_hash)):
            raise GateError(400, "reservation_binding")
        db = None
        try:
            db = sqlite3.connect(self.path.as_uri() + "?mode=rw", uri=True, timeout=0.25)
            db.execute("PRAGMA synchronous=FULL")
            db.execute("BEGIN IMMEDIATE")
            if db.execute("SELECT id, manifest FROM campaign").fetchall() != [
                    (self.campaign_id, encoded(dict(self.manifest)))]:
                raise GateError(403, "campaign_binding")
            rows = db.execute("SELECT turn, wire_hash FROM reservations").fetchall()
            if (len(rows) >= self.manifest["attempt_cap"]
                    or (len(rows) + 1) * self.manifest["reserve_microusd"] > self.manifest["cap_microusd"]):
                raise GateError(403, "campaign_exhausted")
            if any(r[0] == turn for r in rows):
                raise GateError(409, "reservation_replay")
            db.execute("INSERT INTO reservations VALUES (?, ?)", (turn, wire_hash))
            db.commit()
        except GateError:
            raise
        except (sqlite3.Error, OSError):
            raise GateError(503, "campaign_unavailable") from None
        finally:
            if db is not None:
                db.close()


class R1OfflineGate(MemoryModelGate):
    """Reuse accepted policy/lifecycle gates; map native bytes before approval.

    Only a caller-selected loopback fixture port is possible. Dummy-key enforcement
    prevents accidentally reading or forwarding a real credential in this candidate.
    """
    model_name = PROVIDER_MODEL
    policy_target = "model:openai-r1-offline"
    audit_mode = "offline-only"
    answer_text = None
    instruction_sha256 = SYSTEM_SHA

    def instruction_bytes(self):
        return SYSTEM_PATH.read_bytes()

    def __init__(self, *args, campaign, secret_store, tokenizer, **kwargs):
        super().__init__(*args, **kwargs)
        self.destination = f"offline:http://127.0.0.1:{self.upstream_port}/v1/chat/completions"
        self.campaign = campaign
        self.secret_store = secret_store
        self.tokenizer = tokenizer
        self.native_hash = ""
        self.prepared_wire = None
        self._credential = None
        self.usage = None
        self.source_ids = []
        self.projection_version = PROJECTION
        self.prepared_transport = None
        self._bound_scope = self._scope()
        self._audit_scope = MappingProxyType(super().audit_identity())

    def audit_identity(self):
        return self._audit_scope

    def _scope(self):
        return (self.actor, self.session, self.turn, self.token, self.destination,
                self.model_name, self.upstream_port, self.campaign.campaign_id,
                str(self.campaign.path), self.projection_version, self.instruction_sha256, BUNDLE_SHA)

    def prepare_body(self, raw):
        try:
            if not 1 <= len(raw) <= 16384:
                raise ValueError("size")
            b = strict_json(raw)
            if (set(b) != {"model", "messages", "max_tokens", "stream", "options"}
                    or b["model"] != LOGICAL_MODEL or type(b["max_tokens"]) is not int
                    or b["max_tokens"] != 1024 or b["stream"] is not False
                    or b["options"] != {"num_ctx": 65536}
                    or not isinstance(b["messages"], list) or len(b["messages"]) != 2
                    or not all(isinstance(m, dict) for m in b["messages"])
                    or [m.get("role") for m in b["messages"]] != ["system", "user"]):
                raise ValueError("profile")
            for m in b["messages"]:
                if (set(m) != {"role", "content"} or m["role"] not in {"system", "user", "assistant"}
                        or not isinstance(m["content"], str)):
                    raise ValueError("message")
            self.native_hash = hashlib.sha256(raw).hexdigest()
            self.memory.require(raw)
            system = self.instruction_bytes()
            if hashlib.sha256(system).hexdigest() != self.instruction_sha256:
                raise GateError(503, "system_artifact_changed")
            messages = [{"role": "system", "content": system.decode("utf-8")}, b["messages"][1]]
            self.prepared_wire = encoded({"messages": messages, "model": PROVIDER_MODEL,
                "max_completion_tokens": 1024, "stream": False, "store": False,
                "reasoning_effort": "none", "service_tier": "default"})
            envelope = self.tokenizer.envelope(self.prepared_wire)
            self.prepared_transport = PreparedTransport(self._bound_scope, self.upstream_port,
                self.prepared_wire, hashlib.sha256(self.prepared_wire).hexdigest(), envelope)
            return self.prepared_wire
        except (ValueError, TypeError, KeyError, RecursionError):
            raise GateError(400, "request_rejected") from None

    def check_prerequisites(self, raw):
        if self._scope() != self._bound_scope:
            raise GateError(403, "scope_changed")
        if raw != self.prepared_wire:
            raise GateError(403, "wire_changed")
        binding = self.prepared_transport
        if (binding is None or binding.scope != self._bound_scope or raw != binding.body
                or hashlib.sha256(raw).hexdigest() != binding.body_sha256
                or self.tokenizer.envelope(raw) != binding.envelope
                or hashlib.sha256(self.instruction_bytes()).hexdigest() != self.instruction_sha256):
            raise GateError(403, "projection_binding_changed")
        super().check_prerequisites(raw)

    def check_commitment(self, raw):
        if not self.gateway.authorize(self.request).allowed:
            raise GateError(403, "policy_denied")
        self.check_prerequisites(raw)

    def open_upstream_connection(self):
        binding = self.prepared_transport
        if binding is None:
            raise GateError(403, "projection_binding_changed")
        return http.client.HTTPConnection("127.0.0.1", binding.port, timeout=self.upstream_seconds)

    def reserve_dispatch(self):
        try:
            value = self.secret_store.read(SECRET_REF)
            if value != DUMMY_KEY:
                raise SecretStoreError("offline_dummy_required")
        except Exception:
            raise GateError(403, "offline_secret_unavailable") from None
        self.campaign.reserve(self.turn, self.body_hash)
        self._credential = value

    def upstream_headers(self):
        if self._credential != DUMMY_KEY:
            raise GateError(403, "offline_secret_unavailable")
        return {"Content-Type": "application/json", "Authorization": "Bearer " + self._credential}

    def _dispatch(self, raw):
        try:
            return super()._dispatch(raw)
        finally:
            self._credential = None

    def close(self):
        self._credential = None
        super().close()

    def http_error(self, status):
        if status in (401, 403):
            return "provider_auth_denied"
        if status == 429:
            return "provider_rate_limited"
        return "provider_http_failed"

    def validate_response(self, raw):
        try:
            b = strict_json(raw)
            self.validate_provider_fields(b)
            choices = b["choices"]
            if b["model"] != PROVIDER_MODEL or not isinstance(choices, list) or len(choices) != 1:
                raise ValueError("model_or_choices")
            c = choices[0]
            m = c["message"]
            if (c["finish_reason"] != "stop" or m["role"] != "assistant"
                    or m.get("tool_calls") or m.get("function_call") or m.get("refusal")
                    or not isinstance(m["content"], str) or len(m["content"]) > 4096):
                raise ValueError("message")
            answer = strict_json(m["content"].encode())
            self.validate_provider_fields(answer)
            usage = b["usage"]
            if (not isinstance(usage, dict)
                    or any(type(usage.get(k)) is not int or usage[k] < 0 for k in
                           ("prompt_tokens", "completion_tokens", "total_tokens"))
                    or usage["prompt_tokens"] > 8192 or usage["completion_tokens"] > 1024
                    or usage["total_tokens"] != usage["prompt_tokens"] + usage["completion_tokens"]):
                raise ValueError("usage")
            self.validate_answer_content(answer)
            self.answer_text, self.usage = m["content"], usage
            self.source_ids = answer["source_ids"]
        except (ValueError, TypeError, KeyError, RecursionError):
            raise GateError(502, "response_invalid") from None

    def validate_answer_content(self, answer):
        if (set(answer) != {"answer", "source_ids", "abstained"}
                or type(answer["abstained"]) is not bool or not isinstance(answer["answer"], str)
                or not 1 <= len(answer["answer"]) <= 2048
                or not isinstance(answer["source_ids"], list)
                or not all(isinstance(s, str) for s in answer["source_ids"])
                or len(answer["source_ids"]) != len(set(answer["source_ids"]))):
            raise ValueError("answer_schema")
        permitted = {r["id"] for r in self.memory.records}
        if (not set(answer["source_ids"]) <= permitted
                or not answer["abstained"] and not answer["source_ids"]):
            raise ValueError("citation")

    def validate_provider_fields(self, value):
        """Optional checks on decoded fields before publishing validated state."""

    def event(self, kind, outcome, **extra):
        binding = self.prepared_transport
        envelope = binding.envelope if binding else None
        super().event(kind, outcome, native_body_sha256=self.native_hash,
                      campaign=self._bound_scope[7], mode=self.audit_mode,
                      token_budget_qualified="false", projection=self._bound_scope[9],
                      system_sha256=self.instruction_sha256, tokenizer_sha256=BUNDLE_SHA,
                      content_bytes=str(envelope.content_bytes if envelope else 0),
                      text_tokens=str(envelope.text_tokens if envelope else 0),
                      framing_allowance="4096", framing_mode="conservative_assumption",
                      provider_prompt_bound_proven="false", **extra)
