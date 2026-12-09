import threading
from pathlib import Path

from motionphoto2_gui.engine import directory
from motionphoto2_gui.engine.directory import (
    ConvertOptions,
    convert_directory,
    convert_pair,
)


class FakeExifTool:
    def execute(self, *args, **kwargs):
        return b""

    def get_metadata(self, paths):
        return [{"SourceFile": p} for p in paths]


class FakeMuxer:
    calls = []
    cancel_event = None

    def __init__(self, image_fpath, video_fpath, **kwargs):
        self.image_fpath = image_fpath
        self.video_fpath = video_fpath
        self.kwargs = kwargs

    def mux(self):
        type(self).calls.append((self.image_fpath, self.video_fpath, self.kwargs))
        if "BAD" in self.image_fpath:
            raise RuntimeError("boom")
        if type(self).cancel_event is not None:
            type(self).cancel_event.set()


def setup_function():
    FakeMuxer.calls = []
    FakeMuxer.cancel_event = None


def _write_pair(folder, stem):
    (folder / f"{stem}.jpg").write_bytes(b"img")
    (folder / f"{stem}.mov").write_bytes(b"vid")


def test_convert_pair_passes_kwargs(monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)

    convert_pair(
        "IMG.jpg",
        "IMG.mov",
        "OUT.jpg",
        et=FakeExifTool(),
        delete_video=True,
        overwrite=False,
        keep_temp=True,
        verbose=True,
    )

    assert len(FakeMuxer.calls) == 1
    kwargs = FakeMuxer.calls[0][2]
    assert kwargs["output_fpath"] == "OUT.jpg"
    assert kwargs["delete_video"] is True
    assert kwargs["delete_temp"] is False
    assert kwargs["overwrite"] is False
    assert kwargs["verbose"] is True
    assert "output_directory" not in kwargs


def test_convert_counts_and_muxes_pairs(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    _write_pair(tmp_path, "IMG_1")
    _write_pair(tmp_path, "IMG_2")
    (tmp_path / "regular.jpg").write_bytes(b"x")
    out = tmp_path / "out"

    summary = convert_directory(
        str(tmp_path),
        ConvertOptions(
            output_directory=str(out),
            delete_video=True,
            keep_temp=True,
            verbose=True,
        ),
        et=FakeExifTool(),
        log=lambda line: None,
    )

    assert summary.converted == 2
    assert summary.failed == 0
    assert len(FakeMuxer.calls) == 2
    kwargs = FakeMuxer.calls[0][2]
    assert Path(kwargs["output_directory"]) == out.resolve()
    assert kwargs["delete_temp"] is False
    assert kwargs["delete_video"] is True
    assert kwargs["verbose"] is True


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
    assert summary.copied == 2
    assert (out_dir / "regular.jpg").exists()
    assert (out_dir / "clip.mp4").exists()


def test_failing_copy_continues(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    _write_pair(tmp_path, "IMG_1")
    (tmp_path / "regular.jpg").write_bytes(b"x")
    (tmp_path / "clip.mp4").write_bytes(b"x")
    out_dir = tmp_path / "out"
    real_copy = directory.shutil.copy2

    def failing_copy(src, dst):
        if Path(src).name == "regular.jpg":
            raise OSError("disk full")
        return real_copy(src, dst)

    monkeypatch.setattr(directory.shutil, "copy2", failing_copy)

    summary = convert_directory(
        str(tmp_path),
        ConvertOptions(output_directory=str(out_dir), copy_unmuxed=True),
        et=FakeExifTool(),
        log=lambda line: None,
    )

    assert summary.converted == 1
    assert summary.failed == 1
    assert any("regular.jpg" in failure for failure in summary.failures)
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


def test_cancel_on_last_pair_skips_copy(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    _write_pair(tmp_path, "IMG_1")
    (tmp_path / "regular.jpg").write_bytes(b"x")
    out_dir = tmp_path / "out"
    event = threading.Event()
    FakeMuxer.cancel_event = event

    summary = convert_directory(
        str(tmp_path),
        ConvertOptions(output_directory=str(out_dir), copy_unmuxed=True),
        et=FakeExifTool(),
        log=lambda line: None,
        cancel_event=event,
    )

    assert summary.cancelled is True
    assert summary.converted == 1
    assert summary.copied == 0
    assert not (out_dir / "regular.jpg").exists()


def test_cancel_during_copy_stops_remaining(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    (tmp_path / "aaa.jpg").write_bytes(b"x")
    (tmp_path / "bbb.jpg").write_bytes(b"x")
    out_dir = tmp_path / "out"
    event = threading.Event()
    real_copy = directory.shutil.copy2

    def copying_then_cancelling(src, dst):
        result = real_copy(src, dst)
        event.set()
        return result

    monkeypatch.setattr(directory.shutil, "copy2", copying_then_cancelling)

    summary = convert_directory(
        str(tmp_path),
        ConvertOptions(output_directory=str(out_dir), copy_unmuxed=True),
        et=FakeExifTool(),
        log=lambda line: None,
        cancel_event=event,
    )

    assert summary.cancelled is True
    assert summary.copied == 1
    assert (out_dir / "aaa.jpg").exists()
    assert not (out_dir / "bbb.jpg").exists()


def test_incremental_skips_existing_flat(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    _write_pair(tmp_path, "IMG_1")
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    (out_dir / "IMG_1.jpg").write_bytes(b"prefix-vid-suffix")

    summary = convert_directory(
        str(tmp_path),
        ConvertOptions(output_directory=str(out_dir), incremental_mode=True),
        et=FakeExifTool(),
        log=lambda line: None,
    )

    assert summary.skipped == 1
    assert summary.converted == 0
    assert FakeMuxer.calls == []


def test_incremental_skips_existing_recursive(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    sub = tmp_path / "sub"
    sub.mkdir()
    _write_pair(sub, "IMG_1")
    out_dir = tmp_path / "out"
    (out_dir / "sub").mkdir(parents=True)
    (out_dir / "sub" / "IMG_1.jpg").write_bytes(b"prefix-vid-suffix")

    summary = convert_directory(
        str(tmp_path),
        ConvertOptions(
            output_directory=str(out_dir),
            recursive=True,
            incremental_mode=True,
        ),
        et=FakeExifTool(),
        log=lambda line: None,
    )

    assert summary.skipped == 1
    assert FakeMuxer.calls == []


def test_progress_sequence(tmp_path, monkeypatch):
    monkeypatch.setattr(directory, "Muxer", FakeMuxer)
    _write_pair(tmp_path, "IMG_1")
    _write_pair(tmp_path, "IMG_2")
    seen = []

    convert_directory(
        str(tmp_path),
        ConvertOptions(),
        et=FakeExifTool(),
        log=lambda line: None,
        progress=lambda index, total: seen.append((index, total)),
    )

    assert seen == [(0, 2), (1, 2), (2, 2)]
