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
