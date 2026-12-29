from core import settings


def test_load_theme_handles_corrupt_or_non_dict_json(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "get_user_data_dir", lambda: str(tmp_path))
    settings_file = tmp_path / "settings.json"

    settings_file.write_text("[]", encoding="utf-8")
    assert settings.load_theme() == "dark"

    settings_file.write_text("{bozuk json", encoding="utf-8")
    assert settings.load_theme() == "dark"


def test_save_and_load_theme_preserves_other_keys(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "get_user_data_dir", lambda: str(tmp_path))
    settings_file = tmp_path / "settings.json"
    settings_file.write_text('{"other": 123}', encoding="utf-8")

    settings.save_theme("light")

    assert settings.load_theme() == "light"
    assert '"other": 123' in settings_file.read_text(encoding="utf-8")
