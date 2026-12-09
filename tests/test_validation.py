from motionphoto2_gui.settings import GuiSettings
from motionphoto2_gui.validation import exiftool_missing, validate_settings


def test_folder_mode_needs_existing_input(tmp_path):
    settings = GuiSettings(input_directory=str(tmp_path))
    assert validate_settings(settings) == []

    settings.input_directory = str(tmp_path / "missing")
    assert validate_settings(settings) == ["Input folder does not exist."]


def test_copy_unmuxed_needs_output(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path), copy_unmuxed=True
    )
    assert "Copy Unmuxed needs an output folder." in validate_settings(settings)


def test_output_plus_overwrite_rejected(tmp_path):
    out_dir = tmp_path / "out"
    settings = GuiSettings(
        input_directory=str(tmp_path),
        output_directory=str(out_dir),
        overwrite=True,
    )
    errors = validate_settings(settings)
    assert "Output folder cannot combine with Overwrite." in errors


def test_same_input_output_rejected_with_copy_unmuxed(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path),
        output_directory=str(tmp_path),
        copy_unmuxed=True,
    )
    assert "Output folder must differ from input folder." in validate_settings(
        settings
    )


def test_single_mode_needs_both_files(tmp_path):
    settings = GuiSettings(mode="single")
    errors = validate_settings(settings)
    assert "Pick an input image file." in errors
    assert "Pick an input video file." in errors


def test_exiftool_missing_check():
    assert exiftool_missing(which=lambda name: None) is True
    assert exiftool_missing(which=lambda name: "/usr/bin/exiftool") is False
