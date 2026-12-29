from pathlib import Path
from unittest.mock import patch

import build_verify


def test_read_app_id_parses_inno_script():
    iss = Path(__file__).resolve().parents[1] / "packaging" / "BaglantiIndirici.iss"
    app_id = build_verify.read_app_id(iss)
    assert app_id == "{B6C3B9C0-9D2A-4E9F-9E77-BAGLANTIINDIRICI}"


def test_launch_check_reports_sac_block(tmp_path):
    exe = tmp_path / "BaglantiIndirici.exe"
    exe.write_bytes(b"x")
    err = OSError("blocked")
    err.winerror = 4551

    with patch("subprocess.Popen", side_effect=err):
        result = build_verify.launch_check(exe, seconds=1.0)

    assert result.ok is False
    assert "4551" in result.detail


def test_launch_check_waits_after_taskkill(tmp_path):
    exe = tmp_path / "BaglantiIndirici.exe"
    exe.write_bytes(b"x")
    waited = []

    class _FakeProc:
        pid = 12345

        def poll(self):
            return None

        def wait(self, timeout=None):
            waited.append(timeout)
            return 0

    with patch("subprocess.Popen", return_value=_FakeProc()), patch("subprocess.run"):
        result = build_verify.launch_check(exe, seconds=0.05)

    assert result.ok is True
    assert waited


def test_restore_registration_restores_shortcut_files(tmp_path):
    start_menu = tmp_path / "Baglanti Indirici"
    start_menu.mkdir()
    shortcut = start_menu / "Baglanti Indirici.lnk"
    shortcut.write_bytes(b"original-shortcut")

    saved = build_verify.save_registration("{TEST-APP-ID}", start_menu)
    shortcut.write_bytes(b"tampered")
    build_verify.restore_registration("{TEST-APP-ID}", saved, start_menu)

    assert shortcut.read_bytes() == b"original-shortcut"
