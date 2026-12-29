import hashlib
from pathlib import Path

import pytest

import build_exe
import build_installer
from tools import release

ROOT = Path(__file__).resolve().parents[1]
LAUNCHER_PY_SHA256 = "d1ac119e4d58648a5ddfafbe250533804f89de5a15002b767ca81d8d58e0c6a8"
LAUNCHER_VERSION_INFO_SHA256 = "8e48ca213a490e6dcc29d88ceb01098dd8fb9ede233e0609d2ab21e6bf9e5ee8"


def _lf_sha256(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def test_launcher_files_are_frozen_by_hash():
    assert _lf_sha256(ROOT / "packaging" / "launcher.py") == LAUNCHER_PY_SHA256
    assert _lf_sha256(ROOT / "packaging" / "launcher_version_info.txt") == LAUNCHER_VERSION_INFO_SHA256


def test_pyinstaller_arguments_enforce_stable_exe():
    args = build_exe.pyinstaller_arguments(ROOT)
    assert build_exe.LAUNCHER_EPOCH == 1700000000
    assert str(ROOT / "packaging" / "launcher.py") in args
    assert "--debug=noarchive" in args
    assert "--onedir" in args
    assert "--noupx" in args
    assert f"--version-file={ROOT / 'packaging' / 'launcher_version_info.txt'}" in args
    # Instagram CDP girisi icin QtWebSockets ve QtNetwork dislanmamali.
    assert "--exclude-module=PySide6.QtWebSockets" not in args
    assert "--exclude-module=PySide6.QtNetwork" not in args
    assert not build_exe.is_unused("PySide6/Qt6WebSockets.dll")
    assert not build_exe.is_unused("PySide6/Qt6Network.dll")
    assert build_exe.is_unused("PySide6/Qt6WebEngineCore.dll")


def test_check_launcher_hash_gate(tmp_path):
    exe = tmp_path / "BaglantiIndirici.exe"
    exe.write_bytes(b"stable-binary-content")
    hash_file = tmp_path / "launcher.sha256"

    with pytest.raises(SystemExit):
        build_exe.check_launcher_hash(exe, update=False, hash_file=hash_file)

    build_exe.check_launcher_hash(exe, update=True, hash_file=hash_file)
    assert hash_file.is_file()
    build_exe.check_launcher_hash(exe, update=False, hash_file=hash_file)

    exe.write_bytes(b"changed-binary-content")
    with pytest.raises(SystemExit):
        build_exe.check_launcher_hash(exe, update=False, hash_file=hash_file)


def test_inno_script_has_install_delete_and_relaunch():
    content = (ROOT / "packaging" / "BaglantiIndirici.iss").read_text(encoding="utf-8")
    assert "PrivilegesRequired=lowest" in content
    assert "[InstallDelete]" in content
    assert r'Name: "{app}\_internal"' in content
    assert r'Name: "{app}\lib\yt_dlp"' in content
    assert "RelaunchAfterUpdate" in content
    assert "OutputBaseFilename=BaglantiIndirici-Setup-{#AppVersion}" in content


def test_prune_old_installers_keeps_only_current(tmp_path):
    current = tmp_path / "BaglantiIndirici-Setup-1.0.2.exe"
    current_sha = tmp_path / "BaglantiIndirici-Setup-1.0.2.exe.sha256"
    old = tmp_path / "BaglantiIndirici-Setup-1.0.1.exe"
    old_sha = tmp_path / "BaglantiIndirici-Setup-1.0.1.exe.sha256"
    for path in (current, current_sha, old, old_sha):
        path.write_bytes(b"x")

    removed = build_installer.prune_old_installers(current)
    assert set(removed) == {old, old_sha}
    assert current.exists()
    assert current_sha.exists()
    assert not old.exists()
    assert not old_sha.exists()


def test_release_check_tag_and_workflow_guard(tmp_path):
    version_file = tmp_path / "version.py"
    version_file.write_text('__version__ = "1.2.3"\n', encoding="utf-8")
    assert release.check_tag("v1.2.3", version_file) == 0
    assert release.check_tag("v1.2.4", version_file) == 1

    workflow = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "--no-verify" not in workflow
    assert "python build_installer.py" in workflow
    assert 'python-version: "3.13"' in workflow
