import threading

from motionphoto2_gui.engine import directory
from motionphoto2_gui.engine.directory import ConvertOptions, convert_directory


class FakeExifTool:
    def execute(self, *args, **kwargs):
        return b""

    def get_metadata(self, paths):
        return [{"SourceFile": p} for p in paths]


class FakeMuxer:
    calls = []
    fail_stems = set()
    cancel_event = None

    def __init__(self, image_fpath, video_fpath, **kwargs):
        self.image_fpath = image_fpath
        self.video_fpath = video_fpath

    def mux(self):
        type(self).calls.append((self.image_fpath, self.video_fpath))
        if "BAD" in self.image_fpath:
            raise RuntimeError("boom")
        if type(self).cancel_event is not None:
            type(self).cancel_event.set()


def setup_function():
    FakeMuxer.calls = []
    FakeMuxer.fail_stems = set()
    FakeMuxer.cancel_event = None


def _write_pair(folder, stem):
    (folder / f"{stem}.jpg").write_bytes(b"img")
    (folder / f"{stem}.mov").write_bytes(b"vid")


def test_convert_counts_and_muxes_pairs(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    _write_pair(tmp_path, "IMG_1")
    _write_pair(tmp_path, "IMG_2")
    (tmp_path / "regular.jpg").write_bytes(b"x")

    summary = convert_directory(
        str(tmp_path),
        ConvertOptions(),
        et=FakeExifTool(),
        log=lambda line: None,
    )

    assert summary.converted == 2
    assert summary.failed == 0
    assert len(FakeMuxer.calls) == 2


def test_convert_continues_after_one_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    _write_pair(tmp_path, "BAD_1")
    _write_pair(tmp_path, "IMG_2")

    summary = convert_directory(
        str(tmp_path),
        ConvertOptions(),
        et=FakeExifTool(),
        log=lambda line: None,
    )

    assert summary.converted == 1
    assert summary.failed == 1
    assert len(summary.failures) == 1


def test_copy_unmuxed_copies_unpaired_files(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    _write_pair(tmp_path, "IMG_1")
    (tmp_path / "regular.jpg").write_bytes(b"x")
    (tmp_path / "clip.mp4").write_bytes(b"x")
    out_dir = tmp_path / "out"

    summary = convert_directory(
        str(tmp_path),
        ConvertOptions(output_directory=str(out_dir), copy_unmuxed=True),
        et=FakeExifTool(),
        log=lambda line: None,
    )

    assert summary.converted == 1
    assert (out_dir / "regular.jpg").exists()
    assert (out_dir / "clip.mp4").exists()


def test_cancel_stops_between_pairs(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    _write_pair(tmp_path, "IMG_1")
    _write_pair(tmp_path, "IMG_2")
    event = threading.Event()
    FakeMuxer.cancel_event = event

    summary = convert_directory(
        str(tmp_path),
        ConvertOptions(),
        et=FakeExifTool(),
        log=lambda line: None,
        cancel_event=event,
    )

    assert summary.cancelled is True
    assert summary.converted == 1
    assert len(FakeMuxer.calls) == 1
