"""Verified inputs and internal-only assembly for the frozen synthetic pilot."""
import argparse
import base64
import csv
from email.parser import BytesParser
import hashlib
import importlib.metadata
import io
import json
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import sys
import tomllib
import urllib.parse
import urllib.request
import zipfile

from packaging.markers import default_environment
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.tags import sys_tags
from packaging.utils import canonicalize_name, parse_wheel_filename
from packaging.version import Version

ROOT = Path(__file__).resolve().parents[1]
FORK = ROOT.parent / "hermes-agent"
ACCEPTED = ROOT / ".codex-build/reset-stage4-report-fix-20261211"
PIN = "b13e2fd6948a59eeb59fe618914147d97a2ee90a"
PYTHON_URL = "https://www.python.org/ftp/python/3.13.14/python-3.13.14-embed-amd64.zip"
PYTHON_SHA = "90b4e5b9898b72d744650524bff92377c367f44bd5fbd09e3148656c080ad907"
TOOLING = ROOT / ".codex-build/hermes-governance-build-tools-20261002/Scripts/python.exe"
HOSTS = {"www.python.org", "pypi.org", "files.pythonhosted.org"}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_json(path):
    return json.loads(path.read_bytes())


def save(path, value):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, ensure_ascii=True)


class OfficialRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def check_url(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != "https" or parsed.hostname not in HOSTS or parsed.username or parsed.password:
        raise ValueError("unapproved_download_host")


def download(url, path, expected=None):
    check_url(url)
    if not path.exists():
        opener = urllib.request.build_opener(OfficialRedirects())
        with opener.open(url, timeout=60) as response:
            check_url(response.geturl())
            raw = response.read(150_000_001)
        if len(raw) > 150_000_000:
            raise ValueError("download_size_limit")
        if expected and hashlib.sha256(raw).hexdigest() != expected:
            raise ValueError("download_digest_mismatch")
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as stream:
            stream.write(raw)
    if expected and sha(path) != expected:
        raise ValueError("cached_digest_mismatch")
    return path


def safe_members(archive):
    names = archive.namelist()
    folded = set()
    for name in names:
        p = PurePosixPath(name)
        if (p.is_absolute() or ".." in p.parts or ":" in name or "\\" in name
                or name.casefold() in folded):
            raise ValueError("unsafe_archive_member")
        folded.add(name.casefold())
    if sum(i.file_size for i in archive.infolist()) > 750_000_000:
        raise ValueError("archive_size_limit")
    return names


def wheel_info(path):
    with zipfile.ZipFile(path) as archive:
        names = safe_members(archive)
        metadata_names = [n for n in names if n.endswith(".dist-info/METADATA")]
        if len(metadata_names) != 1:
            raise ValueError("wheel_metadata_count")
        prefix = metadata_names[0].rsplit("/", 1)[0]
        metadata = BytesParser().parsebytes(archive.read(metadata_names[0]))
        records = list(csv.reader(io.StringIO(archive.read(prefix + "/RECORD").decode())))
        listed = set()
        for name, digest, size in records:
            if name in listed or name not in names:
                raise ValueError("wheel_record_inventory")
            listed.add(name)
            if name in {prefix + "/RECORD", prefix + "/RECORD.jws", prefix + "/RECORD.p7s"}:
                continue
            data = archive.read(name)
            expected = "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
            if digest != expected or size != str(len(data)):
                raise ValueError("wheel_record_digest")
        files = {n for n in names if not n.endswith("/")}
        if files - listed - {prefix + "/RECORD.jws", prefix + "/RECORD.p7s"}:
            raise ValueError("unrecorded_wheel_member")
        notices = [n for n in files if n.startswith(prefix + "/licenses/") or any(PurePosixPath(n).name.upper().startswith(s)
                                          for s in ("LICENSE", "LICENCE", "COPYING", "NOTICE", "COPYRIGHT", "MAYA-PROPRIETARY"))]
        if not notices:
            raise ValueError("missing_license_text:" + metadata["Name"])
        for declared in metadata.get_all("License-File", []):
            matches = files & {prefix + "/licenses/" + declared, prefix + "/" + declared}
            if not matches:
                raise ValueError("missing_declared_license_file")
            notices.extend(matches)
        if metadata.get("Requires-Python") and Version("3.13.14") not in SpecifierSet(metadata["Requires-Python"]):
            raise ValueError("unsupported_wheel_python")
        return {"name": canonicalize_name(metadata["Name"]), "version": metadata["Version"],
                "requires": metadata.get_all("Requires-Dist", []),
                "license_expression": metadata.get("License-Expression"),
                "license_metadata": metadata.get("License"), "notices": sorted(set(notices)),
                "record_verified_files": len(files)}


def requirement_strings(values):
    return sorted(str(Requirement(r)) for r in values or [])


def frozen_graph(root_infos):
    pending = [(name, set()) for name in root_infos]
    extras, versions, requires = {}, {}, {}
    while pending:
        name, requested = pending.pop()
        name = canonicalize_name(name)
        if name in extras and requested <= extras[name]:
            continue
        extras.setdefault(name, set()).update(requested)
        if name in root_infos:
            version, dependencies = root_infos[name]["version"], root_infos[name]["requires"]
        else:
            installed = importlib.metadata.distribution(name)
            version, dependencies = installed.version, installed.requires or []
        versions[name], requires[name] = version, dependencies
        for text in dependencies:
            req = Requirement(text)
            if req.marker and not any(req.marker.evaluate({**default_environment(), "extra": extra})
                                      for extra in ("", *extras[name])):
                continue
            target = canonicalize_name(req.name)
            selected = root_infos[target]["version"] if target in root_infos else importlib.metadata.version(target)
            if req.url:
                if target != "hermes-agent" or req.url != (
                        "git+https://github.com/Bidzina83/hermes-agent.git@" + PIN):
                    raise ValueError("unapproved_dependency_url")
            elif Version(selected) not in req.specifier:
                raise ValueError("frozen_dependency_conflict:" + text)
            pending.append((target, set(req.extras)))
    return {name: {"version": versions[name], "requires": requires[name], "extras": sorted(extras[name])}
            for name in sorted(versions)}


def prepare(output):
    if (output / "inputs.json").exists():
        raise ValueError("preparation_already_frozen")
    output.mkdir(parents=True, exist_ok=True)
    temp = output / "tmp"
    temp.mkdir(exist_ok=True)
    env = {k: v for k, v in __import__("os").environ.items()
           if k in {"SYSTEMROOT", "WINDIR", "PATH"}}
    env.update(TEMP=str(temp), TMP=str(temp), PIP_CACHE_DIR=str(output / "pip-cache"))
    accepted = read_json(ACCEPTED / "freeze.json")
    for name, expected in accepted["source"].items():
        if sha(ROOT / name) != expected:
            raise ValueError("accepted_maya_runtime_changed")
    actual = sorted((d.metadata["Name"], d.version) for d in importlib.metadata.distributions())
    if [list(row) for row in actual] != accepted["installed_dependencies"]:
        raise ValueError("characterized_inventory_changed")
    if subprocess.check_output(["git", "-C", str(FORK), "rev-parse", "HEAD"], text=True).strip() != PIN:
        raise ValueError("hermes_commit_changed")
    if subprocess.check_output(["git", "-c", "core.fsmonitor=false", "-C", str(FORK), "status", "--porcelain"]):
        raise ValueError("hermes_source_dirty")
    wheels = output / "wheels"
    wheels.mkdir(exist_ok=True)
    source = output / "maya-source"
    if not source.exists():
        shutil.copytree(ROOT / "src", source / "src", ignore=shutil.ignore_patterns("__pycache__", "*.egg-info"))
        for name in ("setup.py", "setup.cfg", "pyproject.toml", "MAYA-PROPRIETARY-NOTICE.txt"):
            shutil.copyfile(ROOT / name, source / name)
    if not list(wheels.glob("project_maya-*.whl")):
        result = subprocess.run([str(TOOLING), "-m", "pip", "wheel", "--no-index", "--no-deps",
            "--no-build-isolation", "--no-cache-dir", "--wheel-dir", str(wheels), str(source)],
            cwd=output, env=env, capture_output=True, timeout=180)
        (output / "maya-build.stdout.txt").write_bytes(result.stdout)
        (output / "maya-build.stderr.txt").write_bytes(result.stderr)
        if result.returncode:
            raise RuntimeError("maya_wheel_build_failed")
    hermes_name = next(n for n in accepted["wheels"] if n.startswith("hermes_agent-"))
    hermes = ACCEPTED / "wheels" / hermes_name
    if sha(hermes) != accepted["wheels"][hermes_name]:
        raise ValueError("accepted_hermes_wheel_changed")
    if not (wheels / hermes.name).exists():
        shutil.copyfile(hermes, wheels / hermes.name)
    root_paths = [next(wheels.glob("project_maya-*.whl")), wheels / hermes.name]
    root_infos = {info["name"]: info for info in (wheel_info(p) for p in root_paths)}
    if root_infos["project-maya"]["license_metadata"] != "Proprietary":
        raise ValueError("maya_license_metadata_not_proprietary")
    graph = frozen_graph(root_infos)
    published = {canonicalize_name(n): v for n, v in accepted["installed_dependencies"]}
    for name, row in graph.items():
        if name not in root_infos and published.get(name) != row["version"]:
            raise ValueError("dependency_not_characterized")
    provenance = []
    for path in root_paths:
        provenance.append({"file": path.name, "sha256": sha(path), "origin": "local_source_build",
            "source": PIN if path.name.startswith("hermes_") else "workspace_frozen_sources",
            **wheel_info(path)})
    tag_order = {tag: index for index, tag in enumerate(sys_tags())}
    for name, row in graph.items():
        if name in root_infos:
            continue
        version = row["version"]
        metadata_url = f"https://pypi.org/pypi/{name}/{version}/json"
        api_path = download(metadata_url, output / "pypi" / f"{name}-{version}.json")
        api = read_json(api_path)
        if canonicalize_name(api["info"]["name"]) != name or api["info"]["version"] != version:
            raise ValueError("pypi_identity_mismatch")
        candidates = []
        for item in api["urls"]:
            if item["packagetype"] != "bdist_wheel" or item.get("yanked"):
                continue
            n, v, _, tags = parse_wheel_filename(item["filename"])
            matching = tags & tag_order.keys()
            if n == name and str(v) == version and matching:
                candidates.append((min(tag_order[t] for t in matching), item["filename"], item))
        if not candidates:
            raise ValueError("no_compatible_frozen_wheel:" + name)
        _, _, chosen = min(candidates)
        path = download(chosen["url"], wheels / chosen["filename"], chosen["digests"]["sha256"])
        info = wheel_info(path)
        if info["name"] != name or info["version"] != version:
            raise ValueError("wheel_identity_mismatch")
        if requirement_strings(info["requires"]) != requirement_strings(row["requires"]):
            raise ValueError("characterized_dependency_metadata_changed:" + name)
        provenance.append({"file": path.name, "sha256": sha(path), "origin": "pypi_binary_wheel",
            "url": chosen["url"], "release_metadata_url": metadata_url,
            "release_metadata_sha256": sha(api_path), **info})
        print("Verified", name, version, flush=True)
    runtime = download(PYTHON_URL, output / "python-3.13.14-embed-amd64.zip", PYTHON_SHA)
    sbom = download(PYTHON_URL + ".spdx.json", output / "python-sbom.json")
    sbom_data = read_json(sbom)
    python_package = next(p for p in sbom_data["packages"] if p["name"].lower() == "cpython")
    if not any(c["algorithm"] == "SHA256" and c["checksumValue"] == PYTHON_SHA
               for c in python_package["checksums"]):
        raise ValueError("runtime_sbom_digest_mismatch")
    with zipfile.ZipFile(runtime) as archive:
        safe_members(archive)
        if "LICENSE.txt" not in archive.namelist() or "python.exe" not in archive.namelist():
            raise ValueError("runtime_missing_required_members")
    save(output / "inputs.json", {"schema": "maya.pilot.package.inputs.v1", "graph": graph,
        "wheels": provenance, "runtime": {"file": runtime.name, "url": PYTHON_URL,
            "sha256": PYTHON_SHA, "release_page": "https://www.python.org/downloads/release/python-31314/",
            "sbom_sha256": sha(sbom)},
        "maya_build_inputs": {n: sha(ROOT / n) for n in ("setup.py", "setup.cfg", "pyproject.toml", "MAYA-PROPRIETARY-NOTICE.txt")},
        "accepted_entry_freeze_sha256": sha(ACCEPTED / "freeze.json"),
        "accepted_source": accepted["source"], "packager_sha256": sha(Path(__file__)),
        "redistribution_approved": False, "production_qualified": False})
    print("Frozen verified inputs:", output / "inputs.json", flush=True)


def assemble(output):
    inputs = read_json(output / "inputs.json")
    for name, expected in inputs["accepted_source"].items():
        if sha(ROOT / name) != expected:
            raise ValueError("accepted_source_changed_after_preparation")
    for name, expected in inputs["maya_build_inputs"].items():
        if sha(ROOT / name) != expected:
            raise ValueError("build_metadata_changed_after_preparation")
    paths = [output / "wheels" / row["file"] for row in inputs["wheels"]]
    for path, row in zip(paths, inputs["wheels"]):
        if sha(path) != row["sha256"] or wheel_info(path)["name"] != row["name"]:
            raise ValueError("assembly_wheel_changed")
    runtime = output / inputs["runtime"]["file"]
    if sha(runtime) != PYTHON_SHA:
        raise ValueError("assembly_runtime_changed")
    stage = output / "staging" / "Maya-Reset-Pilot"
    stage.mkdir(parents=True, exist_ok=False)
    python = stage / "python"
    with zipfile.ZipFile(runtime) as archive:
        safe_members(archive)
        archive.extractall(python)
    (python / "python313._pth").write_text("python313.zip\n.\nLib/site-packages\nimport site\n", encoding="ascii")
    lock = output / "requirements.lock"
    with lock.open("x", encoding="ascii") as stream:
        for row in sorted(inputs["wheels"], key=lambda r: r["name"]):
            stream.write(row["name"] + "==" + row["version"] + " --hash=sha256:" + row["sha256"] + "\n")
    install = output / "wheel-install"
    env = {k: v for k, v in __import__("os").environ.items() if k in {"SYSTEMROOT", "WINDIR", "PATH"}}
    env.update(TEMP=str(output / "tmp"), TMP=str(output / "tmp"),
               PIP_CONFIG_FILE=__import__("os").devnull)
    result = subprocess.run([str(TOOLING), "-m", "pip", "install", "--no-index", "--no-deps",
        "--only-binary=:all:", "--no-compile", "--ignore-installed", "--no-cache-dir", "--require-hashes",
        "--find-links", str(output / "wheels"), "--target", str(install), "-r", str(lock)],
        cwd=output, env=env, capture_output=True, timeout=180)
    (output / "offline-install.stdout.txt").write_bytes(result.stdout)
    (output / "offline-install.stderr.txt").write_bytes(result.stderr)
    if result.returncode:
        raise RuntimeError("offline_wheel_install_failed")
    libraries = python / "Lib/site-packages"
    def exclude(directory, names):
        excluded = {n for n in names if n == "__pycache__" or n.endswith(".pyc")}
        if Path(directory) == install:
            excluded.update({"bin"} & set(names))
        if Path(directory).name.endswith(".dist-info"):
            excluded.update({"direct_url.json"} & set(names))
        return excluded
    shutil.copytree(install, libraries, ignore=exclude)
    # Console launchers contain build-machine interpreter paths and are not
    # selected pilot entry points. Keep only actual portable library records.
    for record in libraries.glob("*.dist-info/RECORD"):
        rows = []
        for name, _, _ in csv.reader(io.StringIO(record.read_text(encoding="utf-8"))):
            target = (libraries / name).resolve()
            if not target.is_relative_to(libraries.resolve()) or not target.is_file():
                continue
            if target == record.resolve():
                rows.append((name, "", ""))
            else:
                data = target.read_bytes()
                digest = "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b"=").decode()
                rows.append((name, digest, str(len(data))))
        with record.open("w", encoding="utf-8", newline="") as stream:
            csv.writer(stream).writerows(rows)
    notices = stage / "notices"
    for row in inputs["wheels"]:
        with zipfile.ZipFile(output / "wheels" / row["file"]) as archive:
            for name in row["notices"]:
                destination = notices / "components" / row["name"] / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(archive.read(name))
    (notices / "python").mkdir(parents=True)
    shutil.copyfile(python / "LICENSE.txt", notices / "python/LICENSE.txt")
    shutil.copyfile(output / "python-sbom.json", notices / "python/SBOM.spdx.json")
    save(notices / "components.json", inputs["wheels"])
    provenance = stage / "provenance"
    provenance.mkdir()
    save(provenance / "inputs.json", inputs)
    shutil.copyfile(lock, provenance / lock.name)
    for name in ("Start-Maya.cmd", "README.txt"):
        text = (ROOT / "scripts/pilot_package" / name).read_text(encoding="utf-8")
        (stage / name).write_bytes(text.replace("\n", "\r\n").encode("ascii"))
    shutil.copyfile(ROOT / "MAYA-PROPRIETARY-NOTICE.txt", stage / "MAYA-PROPRIETARY-NOTICE.txt")
    members = {str(p.relative_to(stage)).replace("\\", "/"): sha(p)
               for p in sorted(stage.rglob("*")) if p.is_file()}
    manifest = {"schema": "maya.pilot.portable.manifest.v1", "files": members,
                "inputs_sha256": sha(output / "inputs.json"), "hermes_commit": PIN,
                "maya_license": "Proprietary", "maya_copyright_holder": "Bidzina Tsereteli",
                "purpose": "internal_synthetic_evaluation", "redistribution_approved": False,
                "production_qualified": False, "clean_windows_qualified": False}
    save(stage / "manifest.json", manifest)
    archive_path = output / "Maya-Reset-Pilot-Internal.zip"
    with zipfile.ZipFile(archive_path, "x", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(stage.rglob("*")):
            if path.is_file():
                archive.write(path, "Maya-Reset-Pilot/" + str(path.relative_to(stage)).replace("\\", "/"))
    with zipfile.ZipFile(archive_path) as archive:
        safe_members(archive)
        expected = {"Maya-Reset-Pilot/" + n for n in members} | {"Maya-Reset-Pilot/manifest.json"}
        if set(archive.namelist()) != expected:
            raise ValueError("package_member_inventory_mismatch")
        for name, expected_sha in {**members, "manifest.json": sha(stage / "manifest.json")}.items():
            if hashlib.sha256(archive.read("Maya-Reset-Pilot/" + name)).hexdigest() != expected_sha:
                raise ValueError("package_readback_mismatch")
    save(output / "assembly.json", {"archive": archive_path.name, "sha256": sha(archive_path),
        "bytes": archive_path.stat().st_size, "manifest_sha256": sha(stage / "manifest.json"),
        "payload_files": len(members), "assembly_packager_sha256": sha(Path(__file__)),
        "portable_assembly": True, "extracted_verification_complete": False,
        "redistribution_approved": False, "production_qualified": False})
    print("Assembled internal candidate:", archive_path, flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--phase", choices=["prepare", "assemble"], default="prepare")
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / ".codex-build"):
        raise ValueError("packaging_output_outside_build_area")
    if args.phase == "prepare":
        prepare(output)
    else:
        assemble(output)


if __name__ == "__main__":
    main()
