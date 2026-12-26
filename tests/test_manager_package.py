"""Offline checks for the Manager builder. These tests need no downloaded runtime."""

import json
import os
import re
import stat
from zipfile import ZipFile, ZipInfo

import pytest
from conftest import REPO


@pytest.fixture
def builder(monkeypatch):
    monkeypatch.syspath_prepend(str(REPO / "tools"))
    import build_runtime
    import verify_package

    return build_runtime, verify_package


def test_runtime_pins_match_skill(builder):
    build, _ = builder
    pins = json.loads((build.LOCKS / "python.json").read_text())
    archives = pins["install_only_stripped"]
    assert archives.keys() == {
        "aarch64-apple-darwin",
        "x86_64-apple-darwin",
        "x86_64-pc-windows-msvc",
        "x86_64-unknown-linux-gnu",
    }
    for digest in [*archives.values(), pins["source_sha256"]]:
        assert re.fullmatch("[a-f0-9]{64}", digest)
    lock = (build.LOCKS / "requirements.lock").read_text().replace("\\\n", " ")
    packages = [row.split() for row in lock.splitlines() if row and not row.startswith("#")]
    for pin, *hashes in packages:
        assert "==" in pin
        assert hashes and all(re.fullmatch("--hash=sha256:[a-f0-9]{64}", h) for h in hashes)
    direct = (REPO / "skills/persona-swarm/requirements.txt").read_text().splitlines()
    assert set(direct) <= {pin for pin, *_ in packages}


def test_offline_cache_fails_closed(tmp_path, builder):
    build, _ = builder
    args = (tmp_path, "test.tar.gz", "https://example.invalid/test", "0" * 64)
    with pytest.raises(FileNotFoundError, match="Missing offline asset"):
        build.fetch(*args, offline=True)
    (tmp_path / "test.tar.gz").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        build.fetch(*args, offline=True)


def test_portable_payload(tmp_path, builder):
    build, verify = builder
    source = tmp_path / "skill"
    (source / "__pycache__").mkdir(parents=True)
    (source / "__pycache__/entry.pyc").write_bytes(b"cache")
    (source / "SKILL.md").write_text("ตัวอย่าง", encoding="utf8")
    archive = tmp_path / "skill.zip"
    total = build.pack(source, archive)
    digest = build.sha256(archive)
    assert total == len("ตัวอย่าง".encode())
    build.pack(source, archive)
    dest = tmp_path / "ใหม่ project"
    with pytest.raises(ValueError, match="Invalid package digest"):
        verify.unpack(archive, dest, "0" * 64, total)
    with pytest.raises(ValueError, match="Unexpected installed size"):
        verify.unpack(archive, dest, digest, total + 1)
    verify.unpack(archive, dest, digest, total)
    assert (dest / "SKILL.md").read_text(encoding="utf8") == "ตัวอย่าง"
    (source / ".persona-swarm").mkdir()
    (source / ".persona-swarm/product.md").write_bytes(b"private")
    with pytest.raises(ValueError, match="Invalid payload source"):
        build.pack(source, archive)


@pytest.mark.skipif(os.name == "nt", reason="Only Unix runtimes have a bin/python3 link")
def test_interpreter_is_packaged_as_executable_file(tmp_path, builder):
    build, verify = builder
    source = tmp_path / "python"
    (source / "bin").mkdir(parents=True)
    exe = source / "bin/python3.11"
    exe.write_bytes(b"mock")
    exe.chmod(0o755)
    (source / "bin/python3").symlink_to(exe.name)
    archive = tmp_path / "python.zip"
    with pytest.raises(ValueError, match="Unexpected link"):
        build.pack(source, archive)
    total = build.pack(source, archive, runtime=True)
    verify.unpack(archive, tmp_path / "out", build.sha256(archive), total)
    output = tmp_path / "out/bin/python3"
    assert output.read_bytes() == b"mock"
    assert not output.is_symlink() and os.access(output, os.X_OK)
    assert not (output.parent / exe.name).exists()


@pytest.mark.parametrize("name", ["../escape", "/absolute", "C:/drive", "entry:stream", "link"])
def test_unpack_rejects_unsafe_members(tmp_path, name, builder):
    build, verify = builder
    archive = tmp_path / "payload.zip"
    with ZipFile(archive, "w") as z:
        entry = ZipInfo(name)
        kind = stat.S_IFLNK if name == "link" else stat.S_IFREG
        entry.external_attr = (kind | 0o644) << 16
        z.writestr(entry, b"x")
    with pytest.raises(ValueError, match="Unexpected package member"):
        verify.unpack(archive, tmp_path / "out", build.sha256(archive), 1)
    assert not (tmp_path / "escape").exists()


def test_allow_only_native_or_intel_to_apple_silicon(builder):
    build, _ = builder
    for target in json.loads((build.LOCKS / "python.json").read_text())["install_only_stripped"]:
        assert build.build_mode(target, target) == "native"
    assert build.build_mode(build.INTEL_MAC, build.ARM_MAC) == "apple-silicon"
    for host in ("x86_64-unknown-linux-gnu", "x86_64-pc-windows-msvc"):
        with pytest.raises(ValueError, match="native runner"):
            build.build_mode(host, build.ARM_MAC)


def test_mac_verification_rejects_a_different_app(tmp_path, builder):
    import verify_mac_app

    build, _ = builder
    app = tmp_path / "Test.app"
    binary = app / "Contents/MacOS/persona-swarm-manager"
    binary.parent.mkdir(parents=True)
    meta = {
        "version": json.loads((build.TAURI / "tauri.conf.json").read_text())["version"],
        "target": build.ARM_MAC,
        "python": "bin/python3",
    }
    manifest = json.dumps(meta)
    (tmp_path / "payload.json").write_text(manifest)
    binary.write_bytes(b"wrong app")
    with pytest.raises(ValueError, match="manifest"):
        verify_mac_app.verify(app, tmp_path, build.ARM_MAC)
    binary.write_bytes(manifest.encode())
    (tmp_path / "python.zip").write_bytes(b"unexpected runtime")
    with pytest.raises(ValueError, match="python archive"):
        verify_mac_app.verify(app, tmp_path, build.ARM_MAC)


def test_minimum_matches_built_mac_app(builder):
    import verify_mac_app as mac

    build, _ = builder
    config = json.loads((build.TAURI / "tauri.conf.json").read_text())
    minimum = config["bundle"]["macOS"]["minimumSystemVersion"]
    assert minimum == "13.3"
    info = {"CFBundleShortVersionString": config["version"], "LSMinimumSystemVersion": minimum}
    mac.check_plist(info, config["version"], minimum)
    with pytest.raises(ValueError, match="version"):
        mac.check_plist(info, "other", minimum)
    with pytest.raises(ValueError, match="LSMinimumSystemVersion"):
        mac.check_plist({**info, "LSMinimumSystemVersion": "10.13"}, config["version"], minimum)


def test_check_macos_load_commands(builder):
    import verify_mac_app as mac

    legacy = "  cmd LC_VERSION_MIN_MACOSX\n cmdsize 16\n version 10.15\n sdk 14.0\n"
    modern = "  cmd LC_BUILD_VERSION\n cmdsize 32\n platform 1\n minos 13.3.0\n sdk 26.0\n"
    assert mac.check_minimum(legacy, "13.3", "python") == "10.15"
    assert mac.check_minimum(modern, "13.3", "app") == "13.3.0"
    with pytest.raises(ValueError, match="above declared"):
        mac.check_minimum(modern.replace("13.3.0", "13.10"), "13.3", "app")
    for invalid in ("", legacy + modern, "sdk 14.0\n"):
        with pytest.raises(ValueError, match="Cannot identify"):
            mac.check_minimum(invalid, "13.3", "app")
