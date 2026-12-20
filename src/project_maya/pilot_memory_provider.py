"""Read-only native Hermes provider for the synthetic pilot profile only."""
import http.client
import json

from agent.memory_provider import MemoryProvider

_binding = None


def configure(port, token, session, *, fail_before_contact=False):
    global _binding
    if _binding is not None:
        raise RuntimeError("Provider already bound")
    _binding = (port, token, session, fail_before_contact)


class PilotMemoryProvider(MemoryProvider):
    name = "maya_pilot_read"

    def __init__(self):
        self.initialized = False
        self.calls = 0
        self.last_status = "pending"

    def is_available(self):
        return _binding is not None

    def initialize(self, session_id, **kwargs):
        if _binding is None or session_id != _binding[2]:
            raise ValueError("Unbound pilot session")
        self.initialized = True

    def get_tool_schemas(self):
        return []

    def prefetch(self, query, *, session_id=""):
        if not self.initialized or session_id not in ("", _binding[2]):
            raise ValueError("Uninitialized provider")
        self.calls += 1
        port, token, session, fail_before_contact = _binding
        if fail_before_contact:
            self.last_status = "failed"
            raise RuntimeError("Synthetic provider failure before contact")
        client = http.client.HTTPConnection("127.0.0.1", port, timeout=2)
        try:
            client.request("POST", "/v1/maya-memory/prefetch",
                           json.dumps({"query": query, "session": session}),
                           {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
            response = client.getresponse()
            raw = response.read(8193)
            if response.status != 200 or len(raw) > 8192:
                self.last_status = "failed"
                raise RuntimeError("Pilot read refused")
            result = json.loads(raw)
            if set(result) != {"context"} or not isinstance(result["context"], str):
                raise ValueError("Invalid read result")
            self.last_status = "ready"
            return result["context"]
        finally:
            client.close()

    def shutdown(self):
        self.initialized = False
