"""Local-only pinned text counting; provider framing is an approved assumption."""
import base64
import csv
from dataclasses import dataclass
import hashlib
import importlib
import importlib.metadata
import io
import json
from pathlib import Path
import sys

from .pilot_model_gate import GateError

VOCAB_SHA = "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"
# Filled from the verified public-artifact preparation record before qualification.
BUNDLE_SHA = "dab6f188ce70cdfbc3ab14d413834e37e5707700269ca21d990cb525558eb80f"
BYTE_LIMIT = 4096
TEXT_TOKEN_LIMIT = 4096
FRAMING_ALLOWANCE = 4096


def check_bounds(byte_count, text_tokens):
    if (type(byte_count) is not int or type(text_tokens) is not int
            or not 0 <= byte_count <= BYTE_LIMIT or not 0 <= text_tokens <= TEXT_TOKEN_LIMIT):
        raise GateError(413, "token_envelope_exceeded")


@dataclass(frozen=True)
class TextEnvelope:
    wire_sha256: str
    text_tokens: int
    content_bytes: int
    tokenizer_sha256: str
    framing_allowance: int = FRAMING_ALLOWANCE
    provider_prompt_bound_proven: bool = False


class LocalTokenizer:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.verify()
        vendor = self.root / "vendor"
        versions = {d.metadata["Name"]: d.version
                    for d in importlib.metadata.distributions(path=[str(vendor)])}
        if versions != {"tiktoken": "0.12.0", "regex": "2025.9.18"}:
            raise GateError(503, "tokenizer_versions")
        sys.path.insert(0, str(vendor))
        try:
            tiktoken = importlib.import_module("tiktoken")
            regex = importlib.import_module("regex")
            if not all(Path(m.__file__).resolve().is_relative_to(vendor) for m in (tiktoken, regex)):
                raise GateError(503, "tokenizer_origin")
        finally:
            sys.path.remove(str(vendor))
        definition = json.loads((self.root / "encoding.json").read_bytes())
        raw = (self.root / "o200k_base.tiktoken").read_bytes()
        ranks = {}
        for row in csv.reader(io.StringIO(raw.decode("ascii")), delimiter=" "):
            token, rank = base64.b64decode(row[0], validate=True), int(row[1])
            if not token or token in ranks:
                raise GateError(503, "tokenizer_vocabulary")
            ranks[token] = rank
        if (len(ranks) != 199998 or len(set(ranks.values())) != len(ranks)
                or any(bytes([b]) not in ranks for b in range(256))):
            raise GateError(503, "tokenizer_vocabulary")
        self.encoding = tiktoken.Encoding(name=definition["name"], pat_str=definition["pat_str"],
            mergeable_ranks=ranks, special_tokens=definition["special_tokens"])

    def verify(self):
        try:
            raw = (self.root / "manifest.json").read_bytes()
            if hashlib.sha256(raw).hexdigest() != BUNDLE_SHA:
                raise ValueError("manifest")
            manifest = json.loads(raw)
            for name, sha in manifest["files"].items():
                path = (self.root / name).resolve()
                if not path.is_relative_to(self.root) or hashlib.sha256(path.read_bytes()).hexdigest() != sha:
                    raise ValueError("asset")
            if hashlib.sha256((self.root / "o200k_base.tiktoken").read_bytes()).hexdigest() != VOCAB_SHA:
                raise ValueError("vocabulary")
        except (OSError, ValueError, KeyError, TypeError):
            raise GateError(503, "tokenizer_assets_unavailable") from None

    def envelope(self, wire):
        self.verify()
        try:
            body = json.loads(wire)
            messages = body["messages"]
            if len(messages) != 2 or [m["role"] for m in messages] != ["system", "user"]:
                raise ValueError("shape")
            values = [m[k] for m in messages for k in ("role", "content")]
            byte_count = sum(len(v.encode("utf-8", errors="strict")) for v in values)
            if byte_count > BYTE_LIMIT:
                raise GateError(413, "token_envelope_exceeded")
            tokens = sum(len(self.encoding.encode_ordinary(v)) for v in values)
            check_bounds(byte_count, tokens)
            return TextEnvelope(hashlib.sha256(wire).hexdigest(), tokens, byte_count, BUNDLE_SHA)
        except (ValueError, TypeError, KeyError, UnicodeError):
            raise GateError(400, "tokenizer_input_rejected") from None
