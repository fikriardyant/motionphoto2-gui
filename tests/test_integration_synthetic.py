import shutil
import subprocess

import pytest

from motionphoto2_gui.engine.directory import ConvertOptions, convert_directory


def _ffmpeg_pair(folder):
    jpg = folder / "IMG_0001.jpg"
    mov = folder / "IMG_0001.mov"

    def _run(args):
        try:
            subprocess.run(args, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as exc:
            raise AssertionError(f"ffmpeg failed: {exc.stderr}") from exc

    _run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "color=c=blue:s=64x64:d=1:r=10",
            "-frames:v", "1",
            str(jpg),
        ]
    )
    _run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "testsrc=s=64x64:d=1:r=10",
            str(mov),
        ]
    )
    return jpg, mov


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg missing")
@pytest.mark.skipif(shutil.which("exiftool") is None, reason="ExifTool missing")
def test_generated_pair_becomes_motion_photo(tmp_path):
    import exiftool

    jpg, mov = _ffmpeg_pair(tmp_path)
    source_size = jpg.stat().st_size
    mov_size = mov.stat().st_size

    with exiftool.ExifToolHelper() as et:
        summary = convert_directory(
            str(tmp_path),
            ConvertOptions(),
            et=et,
            log=lambda line: None,
        )

    output = tmp_path / "IMG_0001.LIVE.jpg"
    assert summary.converted == 1
    assert summary.failed == 0
    assert output.exists()
    assert output.stat().st_size > source_size + mov_size
