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
