import base64
import csv
import configparser
import importlib.util
import io
import hashlib
from pathlib import Path
import zipfile
from types import SimpleNamespace

import pytest

MODULE = Path(__file__).resolve().parents[1] / "scripts/package_maya_reset_stage4.py"
spec = importlib.util.spec_from_file_location("pilot_packager", MODULE)
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


def fixture_wheel(tmp_path, *, tamper=False, python=">=3.11", author=True):
    prefix = "fixture-1.0.dist-info/"
    files = {"fixture.py": b"value = 1\n", prefix + "licenses/LICENSE": b"Fixture license text\n",
             prefix + "METADATA": ("Metadata-Version: 2.4\nName: fixture\nVersion: 1.0\n"
                 + "Requires-Python: " + python + "\nLicense-File: LICENSE\n"
                 + ("License-File: AUTHORS\n" if author else "") + "\n").encode()}
    if author:
        files[prefix + "licenses/AUTHORS"] = "Copyright: synthetic author \u201d\n".encode()
    output = io.StringIO()
    rows = []
    for name, raw in files.items():
        rows.append((name, "sha256=" + base64.urlsafe_b64encode(hashlib.sha256(raw).digest()).rstrip(b"=").decode(), len(raw)))
    rows.append((prefix + "RECORD", "", ""))
    csv.writer(output).writerows(rows)
    files[prefix + "RECORD"] = output.getvalue().encode()
    if tamper:
        files["fixture.py"] = b"value = 2\n"
    path = tmp_path / "fixture-1.0-py3-none-any.whl"
    with zipfile.ZipFile(path, "w") as archive:
        for name, raw in files.items():
            archive.writestr(name, raw)
    return path


def test_utf8_publisher_metadata_is_independent_of_windows_codepage(tmp_path):
    path = tmp_path / "release.json"
    path.write_bytes('{"author":"synthetic \u201d author"}'.encode("utf-8"))
    assert packager.read_json(path)["author"] == "synthetic \u201d author"


def test_declared_authors_notice_is_retained(tmp_path):
    info = packager.wheel_info(fixture_wheel(tmp_path))
    assert info["record_verified_files"] == 5
    assert any(n.endswith("/AUTHORS") for n in info["notices"])
    assert any(n.endswith("/LICENSE") for n in info["notices"])


def test_tampered_wheel_record_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="wheel_record_digest"):
        packager.wheel_info(fixture_wheel(tmp_path, tamper=True))


def test_wheel_for_wrong_python_is_rejected(tmp_path):
    with pytest.raises(ValueError, match="unsupported_wheel_python"):
        packager.wheel_info(fixture_wheel(tmp_path, python=">=3.14"))


@pytest.mark.parametrize("name", ["../outside", "/absolute", "C:/outside", "bad\\path"])
def test_unsafe_archive_paths_are_rejected(name):
    archive = SimpleNamespace(namelist=lambda: [name], infolist=lambda: [])
    with pytest.raises(ValueError, match="unsafe_archive_member"):
        packager.safe_members(archive)


def test_unapproved_download_host_is_rejected():
    with pytest.raises(ValueError, match="unapproved_download_host"):
        packager.check_url("http://pypi.org/unsecured")
    with pytest.raises(ValueError, match="unapproved_download_host"):
        packager.check_url("https://unknown.invalid/package.whl")


def test_cached_download_still_requires_the_expected_hash(tmp_path):
    path = tmp_path / "cached.whl"
    path.write_bytes(b"bad")
    with pytest.raises(ValueError, match="cached_digest_mismatch"):
        packager.download("https://files.pythonhosted.org/cached.whl", path, "0" * 64)


def test_maya_metadata_uses_the_approved_proprietary_notice():
    root = MODULE.parents[1]
    config = configparser.ConfigParser()
    config.read(root / "setup.cfg", encoding="utf-8")
    assert config["metadata"]["license"] == "Proprietary"
    notice = root / config["metadata"]["license_files"]
    assert "Copyright (c) 2026 Bidzina Tsereteli." in notice.read_text(encoding="utf-8")
