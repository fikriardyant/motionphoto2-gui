import importlib

import pytest

from motionphoto2_gui.engine.Muxer import MuxError, Muxer


def test_missing_image_raises_mux_error(tmp_path):
    image = tmp_path / "missing.jpg"
    video = tmp_path / "clip.mov"
    video.write_bytes(b"fake")
    with pytest.raises(MuxError):
        Muxer(
            image_fpath=str(image),
            video_fpath=str(video),
            exiftool=None,
        )


def test_missing_video_raises_mux_error(tmp_path):
    image = tmp_path / "photo.jpg"
    image.write_bytes(b"fake")
    video = tmp_path / "missing.mov"
    with pytest.raises(MuxError):
        Muxer(
            image_fpath=str(image),
            video_fpath=str(video),
            exiftool=None,
        )


def test_missing_output_directory_raises_mux_error(tmp_path):
    image = tmp_path / "photo.jpg"
    image.write_bytes(b"fake")
    video = tmp_path / "clip.mov"
    video.write_bytes(b"fake")
    output_directory = tmp_path / "missing_dir"
    with pytest.raises(MuxError, match="Output directory doesn't exist"):
        Muxer(
            image_fpath=str(image),
            video_fpath=str(video),
            exiftool=None,
            output_directory=str(output_directory),
        )


def test_overwrite_with_output_fpath_raises_mux_error(tmp_path):
    image = tmp_path / "photo.jpg"
    image.write_bytes(b"fake")
    video = tmp_path / "clip.mov"
    video.write_bytes(b"fake")
    output_fpath = tmp_path / "output.jpg"
    with pytest.raises(MuxError, match="overwrite option"):
        Muxer(
            image_fpath=str(image),
            video_fpath=str(video),
            exiftool=None,
            output_fpath=str(output_fpath),
            overwrite=True,
        )


def test_output_fpath_with_output_directory_raises_mux_error(tmp_path):
    image = tmp_path / "photo.jpg"
    image.write_bytes(b"fake")
    video = tmp_path / "clip.mov"
    video.write_bytes(b"fake")
    output_directory = tmp_path / "out"
    output_directory.mkdir()
    output_fpath = tmp_path / "output.jpg"
    with pytest.raises(MuxError, match="output directory"):
        Muxer(
            image_fpath=str(image),
            video_fpath=str(video),
            exiftool=None,
            output_fpath=str(output_fpath),
            output_directory=str(output_directory),
        )


def test_engine_modules_import():
    for name in (
        "motionphoto2_gui.engine.Muxer",
        "motionphoto2_gui.engine.utils",
        "motionphoto2_gui.engine.constants",
        "motionphoto2_gui.engine.SamsungTags",
    ):
        assert importlib.import_module(name) is not None


def test_no_xmp_mux_does_not_raise_name_error(tmp_path):
    image = tmp_path / "photo.jpg"
    image.write_bytes(b"fake-image")
    video = tmp_path / "clip.mov"
    video.write_bytes(b"fake-video")

    class FakeExifTool:
        def get_metadata(self, paths):
            return [{} for _ in paths]

    muxer = Muxer(
        image_fpath=str(image),
        video_fpath=str(video),
        exiftool=FakeExifTool(),
        no_xmp=True,
    )
    muxer.mux()
    assert (tmp_path / "photo.LIVE.jpg").exists()
