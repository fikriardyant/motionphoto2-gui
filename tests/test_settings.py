import json
from dataclasses import asdict

from motionphoto2_gui.settings import (
    GuiSettings,
    apply_safe_preset,
    load_settings,
    save_settings,
)


def test_settings_roundtrip(tmp_path):
    path = tmp_path / "config.json"
    original = GuiSettings(
        input_directory="/photos",
        output_directory="/out",
        exif_match=True,
        recursive=True,
    )
    save_settings(path, original)

    loaded = load_settings(path)

    assert loaded == original


def test_corrupt_config_returns_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("not json", encoding="utf-8")

    loaded = load_settings(path)

    assert loaded == GuiSettings()


def test_safe_preset_sets_safe_flags(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path / "photos"),
        recursive=True,
        incremental_mode=True,
        keep_temp=True,
        verbose=True,
        overwrite=True,
        delete_video=True,
    )

    preset = apply_safe_preset(settings)

    assert preset.exif_match is True
    assert preset.copy_unmuxed is True
    assert preset.recursive is False
    assert preset.incremental_mode is False
    assert preset.keep_temp is False
    assert preset.verbose is False
    assert preset.overwrite is False
    assert preset.delete_video is False
    assert preset.output_directory == str(tmp_path / "photos_motion_photos")


def test_missing_config_returns_defaults(tmp_path):
    loaded = load_settings(tmp_path / "missing.json")

    assert loaded == GuiSettings()


def test_non_dict_config_returns_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("[1, 2]", encoding="utf-8")

    loaded = load_settings(path)

    assert loaded == GuiSettings()


def test_unknown_keys_ignored(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps({"nope": 1, "input_directory": "/photos"}),
        encoding="utf-8",
    )

    loaded = load_settings(path)

    assert loaded.input_directory == "/photos"
    assert loaded == GuiSettings(input_directory="/photos")


def test_wrong_types_fall_back_to_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps(
            {
                "mode": 123,
                "input_directory": "/photos",
                "exif_match": None,
                "recursive": 1,
            }
        ),
        encoding="utf-8",
    )

    loaded = load_settings(path)

    assert loaded.mode == "folder"
    assert loaded.input_directory == "/photos"
    assert loaded.exif_match is True
    assert loaded.recursive is False


def test_invalid_mode_string_falls_back(tmp_path):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"mode": "bogus"}), encoding="utf-8")

    loaded = load_settings(path)

    assert loaded.mode == "folder"


def test_preset_preserves_existing_output(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path / "photos"),
        output_directory="/chosen",
    )

    preset = apply_safe_preset(settings)

    assert preset.output_directory == "/chosen"


def test_preset_does_not_mutate_input(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path / "photos"),
        recursive=True,
        exif_match=False,
    )
    snapshot = GuiSettings(**asdict(settings))

    apply_safe_preset(settings)

    assert settings == snapshot
    assert settings.recursive is True
    assert settings.exif_match is False
    assert settings.output_directory == ""


def test_preset_blank_and_root_input_leave_output_blank():
    blank_preset = apply_safe_preset(GuiSettings())
    root_preset = apply_safe_preset(GuiSettings(input_directory="/"))

    assert blank_preset.output_directory == ""
    assert root_preset.output_directory == ""


def test_preset_trailing_slash_input(tmp_path):
    settings = GuiSettings(input_directory=str(tmp_path / "photos") + "/")

    preset = apply_safe_preset(settings)

    assert preset.output_directory == str(tmp_path / "photos_motion_photos")


def test_corrupt_config_logs_warning(tmp_path, caplog):
    import logging

    path = tmp_path / "config.json"
    path.write_text("not json", encoding="utf-8")

    with caplog.at_level(logging.WARNING):
        loaded = load_settings(path)

    assert loaded == GuiSettings()
    assert "Could not load settings" in caplog.text
