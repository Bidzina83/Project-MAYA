"""Offline TLS readiness only: fixed IPv4 loopback and dummy credentials.

This is not the external provider transport. It deliberately has no URL, proxy,
redirect, retry, credential selection or hostname configuration interface.
"""
from dataclasses import dataclass
import hashlib
import http.client
import io
import json
from pathlib import Path
import socket
import ssl
import threading
import time
from types import MappingProxyType

from .pilot_model_gate import GateError, PilotModelGate
from .r1_offline import R1OfflineGate


@dataclass(frozen=True)
class TLSBinding:
    ca_path: Path
    ca_sha256: str
    context: ssl.SSLContext


class DeadlineConnection(http.client.HTTPSConnection):
    """One owner and absolute deadline, including reads inside native parsing."""
    def __init__(self, port, context, seconds, *, deadline=None):
        self.owner = threading.get_ident()
        self.deadline = time.monotonic() + seconds if deadline is None else deadline
        self.phase = "connection_setup"
        self.phase_started = time.monotonic()
        self.phase_times = {}
        self.owned_socket = None
        self.readers = []
        self.responses = []
        super().__init__("127.0.0.1", port, context=context, timeout=seconds)

    def remaining(self):
        self.check_owner()
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError
        return left

    def check_owner(self):
        if threading.get_ident() != self.owner:
            raise RuntimeError("transport_owner_changed")

    def arm(self, sock):
        sock.settimeout(self.remaining())

    def enter(self, phase):
        now = time.monotonic()
        self.phase_times[self.phase] = self.phase_times.get(self.phase, 0) + (now - self.phase_started) * 1000
        self.phase, self.phase_started = phase, now

    def timings(self):
        values = dict(self.phase_times)
        values[self.phase] = values.get(self.phase, 0) + (time.monotonic() - self.phase_started) * 1000
        return {key: round(value, 3) for key, value in values.items()}

    def connect(self):
        self.remaining()
        if self.owned_socket is not None:
            raise RuntimeError("transport_reconnect_denied")
        family, address = self.peer()
        self.remaining()
        self.enter("tcp_connect")
        raw = socket.socket(family, socket.SOCK_STREAM)
        self.owned_socket = raw
        self.arm(raw)
        raw.connect(address)
        self.remaining()
        # No implicit DNS, CONNECT tunnel, system proxy or platform CA mutation.
        self.enter("tls_handshake")
        tls = self._context.wrap_socket(raw, server_hostname=self.host,
                                        do_handshake_on_connect=False)
        self.owned_socket = tls
        self.sock = tls
        self.arm(tls)
        tls.do_handshake()
        self.remaining()

    def peer(self):
        return socket.AF_INET, ("127.0.0.1", self.port)

    def send(self, data):
        self.remaining()
        if not isinstance(data, (bytes, bytearray, memoryview)):
            raise ValueError("unsupported_transport_write")
        if self.sock is None:
            self.connect()
        self.enter("request_write")
        # SSLSocket.sendall can perform several sends. Bound each native send.
        with memoryview(data).cast("B") as view:
            offset = 0
            while offset < len(view):
                self.arm(self.sock)
                count = self.sock.send(view[offset:])
                self.remaining()
                if count <= 0:
                    raise OSError("transport_write_closed")
                offset += count

    def response_class(self, sock, *args, **kwargs):
        self.remaining()
        if sock is not self.owned_socket:
            raise ValueError("unbound_response_socket")
        response = http.client.HTTPResponse(_DeadlineSocketView(self, sock), *args, **kwargs)
        self.responses.append(response)
        return response

    def getresponse(self):
        self.enter("response_headers")
        self.remaining()
        response = super().getresponse()
        self.remaining()
        return response

    def finish(self):
        self.check_owner()
        errors = []
        resources = [*self.responses, *self.readers, self]
        for resource in resources:
            try:
                resource.close()
            except Exception as error:
                errors.append(error)
        if self.owned_socket is not None and self.owned_socket.fileno() != -1:
            try:
                self.owned_socket.close()
            except Exception as error:
                errors.append(error)
        return errors


class _DeadlineRawReader(io.RawIOBase):
    def __init__(self, connection, sock, raw):
        self.connection, self.sock, self.raw = connection, sock, raw

    def readable(self):
        return True

    def readinto(self, buffer):
        self.connection.arm(self.sock)
        count = self.raw.readinto(buffer)
        self.connection.remaining()
        if count is None:
            raise BlockingIOError("transport_read_unavailable")
        return count

    def close(self):
        if not self.closed:
            self.connection.check_owner()
            try:
                self.raw.close()
            finally:
                super().close()


class _DeadlineSocketView:
    def __init__(self, connection, sock):
        self.connection, self.sock = connection, sock

    def makefile(self, mode):
        if mode != "rb":
            raise ValueError("unsupported_response_reader")
        self.connection.remaining()
        raw = self.sock.makefile("rb", buffering=0)
        reader = _DeadlineRawReader(self.connection, self.sock, raw)
        self.connection.readers.append(reader)
        return io.BufferedReader(reader)


class TLSDispatchGate(R1OfflineGate):
    def check_before_http_send(self):
        if self.cancel_requested.is_set():
            raise GateError(409, "cancelled_after_dispatch")

    def observe_upstream(self, response):
        pass

    def upstream_request_started(self):
        pass

    def _dispatch(self, raw):
        return _dispatch_tls(self, raw)


class OfflineTLSGate(TLSDispatchGate):
    """Same accepted gates and projection, with separately bound local TLS trust."""
    def __init__(self, *args, ca_file, **kwargs):
        path = Path(ca_file).resolve()
        raw = path.read_bytes()
        self._trusted_ca = bytes(raw)
        self._trusted_ca_sha256 = hashlib.sha256(raw).hexdigest()
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_verify_locations(cadata=raw.decode("ascii"))
        self.tls_binding = TLSBinding(path, hashlib.sha256(raw).hexdigest(), context)
        super().__init__(*args, **kwargs)
        self.destination = f"offline:https://127.0.0.1:{self.upstream_port}/v1/chat/completions"
        self._bound_scope = self._scope()
        self._audit_scope = MappingProxyType(PilotModelGate.audit_identity(self))

    def _scope(self):
        return super()._scope() + ("maya.r1.offline-tls.owner-deadline.v1", self.tls_binding.ca_sha256)

    def check_prerequisites(self, raw):
        binding = self.tls_binding
        if (hashlib.sha256(binding.ca_path.read_bytes()).hexdigest() != binding.ca_sha256
                or not binding.context.check_hostname
                or binding.context.verify_mode != ssl.CERT_REQUIRED):
            raise GateError(403, "tls_binding_changed")
        super().check_prerequisites(raw)

    def open_upstream_connection(self, *, deadline=None):
        if self.prepared_transport is None:
            raise GateError(403, "projection_binding_changed")
        # Reconstruct from captured immutable bytes, never a late mutable context.
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_verify_locations(cadata=self._trusted_ca.decode("ascii"))
        return DeadlineConnection(self.prepared_transport.port, context,
                                  self.upstream_seconds, deadline=deadline)

    def event(self, kind, outcome, **extra):
        super().event(kind, outcome, tls_ca_sha256=self._trusted_ca_sha256,
                      transport="offline-loopback-tls-owner-v1",
                      tls_diagnostic=json.dumps(getattr(self, "transport_diagnostic", {}),
                                                sort_keys=True, separators=(",", ":")), **extra)

def _dispatch_tls(self, raw):
        started = time.monotonic()
        deadline = started + self.upstream_seconds
        connection, result, failure, observed_error = None, None, None, None
        phase = "context_setup"
        context_ms = 0
        try:
            connection = self.open_upstream_connection(deadline=deadline)
            context_ms = (time.monotonic() - started) * 1000
            connection.remaining()
            connection.connect()
            headers = self.upstream_headers()
            self.check_before_http_send()
            connection.remaining()
            self.upstream_request_started()
            connection.request("POST", "/v1/chat/completions", body=raw, headers=headers)
            response = connection.getresponse()
            self.observe_upstream(response)
            if response.status != 200:
                # Includes redirects: never follow Location or replay the body.
                raise GateError(502, self.http_error(response.status))
            body = bytearray()
            connection.enter("response_body")
            while response.length != 0:
                connection.remaining()
                chunk = response.read1(min(8192, 65537 - len(body)))
                if not chunk:
                    break
                body.extend(chunk)
                if len(body) > 65536:
                    raise GateError(502, "response_size")
            connection.remaining()
            if response.length not in (None, 0):
                raise GateError(502, "response_incomplete")
            connection.enter("response_validation")
            self.validate_response(bytes(body))
            connection.remaining()
            result = bytes(body)
        except Exception as error:
            observed_error = error
            if time.monotonic() >= deadline or isinstance(error, (TimeoutError, OSError)):
                failure = GateError(504, "upstream_uncertain")
                if isinstance(error, ssl.SSLCertVerificationError) and time.monotonic() < deadline:
                    failure = GateError(502, "tls_verification_failed")
            elif isinstance(error, GateError):
                failure = error
            else:
                failure = GateError(502, "response_invalid")
        finally:
            cleanup_errors = []
            if connection is not None:
                phase = connection.phase
                connection.enter("cleanup")
                try:
                    cleanup_errors = connection.finish()
                except Exception as error:
                    cleanup_errors = [error]
            self._credential = None
            self.transport_diagnostic = {
                "phase": phase, "elapsed_ms": round((time.monotonic() - started) * 1000, 3),
                "remaining_ms": round((deadline - time.monotonic()) * 1000, 3),
                "error_type": type(observed_error).__name__[:64] if observed_error else "",
                "errno": _error_number(observed_error, "errno"),
                "winerror": _error_number(observed_error, "winerror"),
                "cleanup_failed": bool(cleanup_errors), "cleanup_error_count": len(cleanup_errors),
                "cleanup_error_type": type(cleanup_errors[0]).__name__[:64] if cleanup_errors else "",
                "cleanup_errno": _error_number(cleanup_errors[0], "errno") if cleanup_errors else None,
                "cleanup_winerror": _error_number(cleanup_errors[0], "winerror") if cleanup_errors else None,
                "phases_ms": {"context_setup": round(context_ms, 3),
                              **(connection.timings() if connection is not None else {})},
            }
        if failure is not None:
            raise failure from None
        if cleanup_errors:
            raise GateError(503, "transport_cleanup_failed") from None
        return result


def _error_number(error, name):
    value = getattr(error, name, None)
    return value if type(value) is int else None
