"""Fetch pinned public tokenizer artifacts only; never contacts a model API."""
import argparse
import ast
import base64
import csv
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import urllib.parse
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
VOCAB_SHA = "446a9538cb6c348e3516120d7c08b09f57c36495e2acfffe59a5bf8b0cfb1a2d"


def fetch(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in {
            "pypi.org", "files.pythonhosted.org", "raw.githubusercontent.com",
            "openaipublic.blob.core.windows.net"}:
        raise ValueError("public artifact host required")
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *args):
            raise ValueError("artifact redirect refused")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    with opener.open(url, timeout=30) as r:
        data = r.read(32 * 1024 * 1024 + 1)
        if len(data) > 32 * 1024 * 1024:
            raise ValueError("artifact too large")
        return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    out = parser.parse_args().output.resolve()
    if not out.is_relative_to(ROOT):
        raise ValueError("workspace output required")
    out.mkdir(parents=True, exist_ok=False)
    vendor = out / "vendor"
    vendor.mkdir()
    components = []
    for name, version in (("tiktoken", "0.12.0"), ("regex", "2025.9.18")):
        metadata_url = f"https://pypi.org/pypi/{name}/{version}/json"
        meta_raw = fetch(metadata_url)
        meta = json.loads(meta_raw)
        choices = [u for u in meta["urls"] if u["filename"].endswith("cp313-cp313-win_amd64.whl")]
        if len(choices) != 1:
            raise ValueError("exact Python 3.13 AMD64 wheel required")
        wheel = choices[0]
        raw = fetch(wheel["url"])
        sha = hashlib.sha256(raw).hexdigest()
        if sha != wheel["digests"]["sha256"]:
            raise ValueError("wheel hash mismatch")
        (out / wheel["filename"]).write_bytes(raw)
        (out / (name + "-pypi.json")).write_bytes(meta_raw)
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            members = z.namelist()
            if len(members) != len(set(members)):
                raise ValueError("duplicate wheel member")
            records = [n for n in members if n.endswith(".dist-info/RECORD")]
            if len(records) != 1:
                raise ValueError("missing wheel RECORD")
            indexed = set()
            for row in csv.reader(io.StringIO(z.read(records[0]).decode())):
                path, digest, size = row
                indexed.add(path)
                if path == records[0]:
                    continue
                data = z.read(path)
                algorithm, value = digest.split("=", 1)
                if (algorithm != "sha256" or int(size) != len(data)
                        or base64.urlsafe_b64encode(hashlib.sha256(data).digest()).decode().rstrip("=") != value):
                    raise ValueError("wheel RECORD mismatch")
            if set(members) != indexed:
                raise ValueError("unindexed wheel contents")
            licenses = []
            for n in members:
                p = PurePosixPath(n)
                if p.is_absolute() or ".." in p.parts or "\\" in n or ":" in n:
                    raise ValueError("unsafe wheel member")
                target = vendor.joinpath(*p.parts)
                if target.exists():
                    raise ValueError("wheel collision")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(z.read(n))
                if "license" in n.lower():
                    licenses.append(n)
            if not licenses:
                raise ValueError("missing license notice")
        components.append({"name": name, "version": version, "wheel": wheel["filename"],
            "wheel_url": wheel["url"], "wheel_sha256": sha,
            "metadata_url": metadata_url, "requires_dist": meta["info"]["requires_dist"],
            "license_files": licenses})
    source = fetch("https://raw.githubusercontent.com/openai/tiktoken/0.12.0/tiktoken_ext/openai_public.py")
    (out / "openai_public-0.12.0.py").write_bytes(source)
    tree = ast.parse(source)
    values = {n.targets[0].id: ast.literal_eval(n.value) for n in tree.body
              if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
              and isinstance(n.value, ast.Constant)}
    function = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "o200k_base")
    pattern = next(n.value for n in function.body if isinstance(n, ast.Assign)
                   and isinstance(n.targets[0], ast.Name) and n.targets[0].id == "pat_str")
    if not isinstance(pattern, ast.Call) or ast.literal_eval(pattern.func.value) != "|":
        raise ValueError("unexpected encoding definition")
    vocab = fetch("https://openaipublic.blob.core.windows.net/encodings/o200k_base.tiktoken")
    if hashlib.sha256(vocab).hexdigest() != VOCAB_SHA:
        raise ValueError("vocabulary mismatch")
    (out / "o200k_base.tiktoken").write_bytes(vocab)
    (out / "encoding.json").write_text(json.dumps({"name": "maya_r1_o200k_v1",
        "pat_str": "|".join(ast.literal_eval(pattern.args[0])),
        "special_tokens": {values["ENDOFTEXT"]: 199999, values["ENDOFPROMPT"]: 200018}}, indent=2))
    manifest = {"schema": "maya.r1.tokenizer-bundle.v1", "components": components,
        "vocabulary_sha256": VOCAB_SHA,
        "files": {p.relative_to(out).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                  for p in sorted(out.rglob("*")) if p.is_file()}}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2))
    print(json.dumps({"components": [(c["name"], c["version"]) for c in components],
                      "manifest_sha256": hashlib.sha256((out / "manifest.json").read_bytes()).hexdigest()}))


if __name__ == "__main__":
    main()
