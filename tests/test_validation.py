import os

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


def test_blank_folder_message():
    assert "Pick an input folder." in validate_settings(GuiSettings())


def test_incremental_needs_output(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path), incremental_mode=True
    )
    assert "Incremental Mode needs an output folder." in validate_settings(settings)


def test_copy_overwrite_without_output(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path), copy_unmuxed=True, overwrite=True
    )
    assert "Copy Unmuxed cannot combine with Overwrite." in validate_settings(settings)


def test_copy_delete_video_rejected(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path),
        output_directory=str(tmp_path / "out"),
        copy_unmuxed=True,
        delete_video=True,
    )
    assert "Copy Unmuxed cannot combine with Delete Video." in validate_settings(
        settings
    )


def test_valid_single_pair_passes(tmp_path):
    image = tmp_path / "IMG.jpg"
    video = tmp_path / "IMG.mov"
    image.write_bytes(b"image")
    video.write_bytes(b"video")
    settings = GuiSettings(
        mode="single", input_image=str(image), input_video=str(video)
    )
    assert validate_settings(settings) == []


def test_single_mode_ignores_folder_flags(tmp_path):
    image = tmp_path / "IMG.jpg"
    video = tmp_path / "IMG.mov"
    image.write_bytes(b"image")
    video.write_bytes(b"video")
    settings = GuiSettings(
        mode="single",
        input_image=str(image),
        input_video=str(video),
        copy_unmuxed=True,
        incremental_mode=True,
    )
    assert validate_settings(settings) == []


def test_single_output_file_overwrite_rejected(tmp_path):
    image = tmp_path / "IMG.jpg"
    video = tmp_path / "IMG.mov"
    image.write_bytes(b"image")
    video.write_bytes(b"video")
    settings = GuiSettings(
        mode="single",
        input_image=str(image),
        input_video=str(video),
        output_file=str(tmp_path / "OUT.jpg"),
        overwrite=True,
    )
    assert "Output file cannot combine with Overwrite." in validate_settings(settings)


def test_folder_output_path_is_file_rejected(tmp_path):
    afile = tmp_path / "afile"
    afile.write_bytes(b"file")
    settings = GuiSettings(
        input_directory=str(tmp_path), output_directory=str(afile)
    )
    assert "Output folder is not a folder." in validate_settings(settings)


def test_single_output_parent_missing_rejected(tmp_path):
    image = tmp_path / "IMG.jpg"
    video = tmp_path / "IMG.mov"
    image.write_bytes(b"image")
    video.write_bytes(b"video")
    settings = GuiSettings(
        mode="single",
        input_image=str(image),
        input_video=str(video),
        output_file=str(tmp_path / "missing" / "OUT.jpg"),
    )
    assert "Output file folder does not exist." in validate_settings(settings)


def test_single_same_image_and_video_rejected(tmp_path):
    same = tmp_path / "IMG.jpg"
    same.write_bytes(b"same")
    settings = GuiSettings(
        mode="single", input_image=str(same), input_video=str(same)
    )
    assert "Image and video files must differ." in validate_settings(settings)


def test_unknown_mode_rejected(tmp_path):
    settings = GuiSettings(mode="bogus", input_directory=str(tmp_path))
    assert "Select a mode." in validate_settings(settings)


def test_same_folder_via_symlink_rejected(tmp_path):
    real = tmp_path / "real"
    real.mkdir()
    link = tmp_path / "link"
    os.symlink(real, link, target_is_directory=True)
    settings = GuiSettings(
        input_directory=str(real),
        output_directory=str(link),
        copy_unmuxed=True,
    )
    assert "Output folder must differ from input folder." in validate_settings(settings)
