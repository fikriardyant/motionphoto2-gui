import pytest

from motionphoto2_gui.engine.directory import (
    ScanResult,
    match_by_exif,
    match_by_filename,
    scan_directory,
)


def test_filename_match_pairs_same_stem():
    pairs, unmatched, remaining = match_by_filename(
        ["IMG_1.jpg", "IMG_2.jpg"],
        ["IMG_1.mov", "VID_9.mp4"],
    )
    assert pairs == [("IMG_1.jpg", "IMG_1.mov")]
    assert unmatched == ["IMG_2.jpg"]
    assert remaining == ["VID_9.mp4"]


def test_filename_match_mixed_case_video_extension():
    pairs, unmatched, remaining = match_by_filename(
        ["IMG.jpg"],
        ["IMG.Mp4"],
    )
    assert pairs == [("IMG.jpg", "IMG.Mp4")]
    assert unmatched == []
    assert remaining == []


def test_filename_match_prefers_mp4_over_mov():
    pairs, unmatched, remaining = match_by_filename(
        ["IMG.jpg"],
        ["IMG.mp4", "IMG.mov"],
    )
    assert pairs == [("IMG.jpg", "IMG.mp4")]
    assert unmatched == []
    assert remaining == ["IMG.mov"]

    pairs, unmatched, remaining = match_by_filename(
        ["IMG.jpg"],
        ["IMG.mov", "IMG.mp4"],
    )
    assert pairs == [("IMG.jpg", "IMG.mp4")]
    assert unmatched == []
    assert remaining == ["IMG.mov"]


def test_exif_match_uses_content_identifier_not_filename():
    pairs, unmatched, remaining = match_by_exif(
        ["IMG_1.jpg", "IMG_2.jpg"],
        ["IMG_2.mov", "IMG_1(2).mov"],
        {"IMG_1.jpg": "aaa", "IMG_2.jpg": "bbb"},
        {"IMG_2.mov": "aaa", "IMG_1(2).mov": "bbb"},
    )
    assert pairs == [("IMG_1.jpg", "IMG_2.mov"), ("IMG_2.jpg", "IMG_1(2).mov")]
    assert unmatched == []
    assert remaining == []


def test_exif_match_ignores_wrong_same_name_video():
    pairs, unmatched, remaining = match_by_exif(
        ["IMG_1.jpg"],
        ["IMG_1.mov"],
        {"IMG_1.jpg": "aaa"},
        {"IMG_1.mov": "zzz"},
    )
    assert pairs == []
    assert unmatched == ["IMG_1.jpg"]
    assert remaining == ["IMG_1.mov"]


def test_exif_match_prefers_same_directory_for_duplicate_id():
    pairs, unmatched, remaining = match_by_exif(
        ["IMG.jpg"],
        ["sub/IMG.mov", "IMG.mov"],
        {"IMG.jpg": "aaa"},
        {"sub/IMG.mov": "aaa", "IMG.mov": "aaa"},
    )
    assert pairs == [("IMG.jpg", "IMG.mov")]
    assert unmatched == []
    assert remaining == ["sub/IMG.mov"]


def test_scan_directory_filename_mode(tmp_path):
    (tmp_path / "IMG_1.jpg").write_bytes(b"x")
    (tmp_path / "IMG_1.mov").write_bytes(b"x")
    (tmp_path / "regular.jpg").write_bytes(b"x")
    (tmp_path / "clip.mp4").write_bytes(b"x")
    (tmp_path / "notes.txt").write_text("x")

    result = scan_directory(str(tmp_path))

    assert result.pairs == [("IMG_1.jpg", "IMG_1.mov")]
    assert result.unpaired_images == ["regular.jpg"]
    assert result.unpaired_videos == ["clip.mp4"]
    assert result.unsupported == ["notes.txt"]
    assert result.already_motion == []


def test_scan_directory_recursive_pairs_nested(tmp_path):
    sub = tmp_path / "sub"
    sub.mkdir()
    (sub / "IMG_1.jpg").write_bytes(b"x")
    (sub / "IMG_1.mov").write_bytes(b"x")

    result = scan_directory(str(tmp_path), recursive=True)

    assert result.pairs == [("sub/IMG_1.jpg", "sub/IMG_1.mov")]


def test_scan_directory_recursive_root_video_does_not_pair_subfolder_image(
    tmp_path,
):
    sub = tmp_path / "sub"
    sub.mkdir()
    (tmp_path / "IMG_1.mov").write_bytes(b"x")
    (sub / "IMG_1.jpg").write_bytes(b"x")

    result = scan_directory(str(tmp_path), recursive=True)

    assert result.pairs == []
    assert result.unpaired_images == ["sub/IMG_1.jpg"]
    assert result.unpaired_videos == ["IMG_1.mov"]


@pytest.mark.parametrize("recursive", [False, True])
def test_scan_directory_empty_folder(tmp_path, recursive):
    result = scan_directory(str(tmp_path), recursive=recursive)

    assert result == ScanResult()
    assert result.pairs == []
    assert result.unpaired_images == []
    assert result.unpaired_videos == []
    assert result.unsupported == []
    assert result.already_motion == []


def test_scan_exif_match_without_et_raises(tmp_path):
    with pytest.raises(ValueError, match="needs an ExifTool helper"):
        scan_directory(str(tmp_path), exif_match=True, et=None)


def test_scan_directory_already_motion_partition(tmp_path):
    class FakeEt:
        def execute(self, *args, **kwargs):
            path = str(args[-1]) if args else ""
            if "MOTION" in path:
                return b"\x00\x00\x00\x18ftypmp42"
            return b""

    (tmp_path / "MOTION.jpg").write_bytes(b"x")
    (tmp_path / "MOTION.mov").write_bytes(b"x")
    (tmp_path / "IMG_1.jpg").write_bytes(b"x")

    result = scan_directory(str(tmp_path), et=FakeEt())

    assert result.already_motion == ["MOTION.jpg"]
    assert result.pairs == []
    assert result.unpaired_images == ["IMG_1.jpg"]
    assert result.unpaired_videos == ["MOTION.mov"]


def test_scan_directory_exif_mode_with_fake_et(tmp_path):
    class FakeEt:
        def execute(self, *args, **kwargs):
            return b""

        def get_metadata(self, paths):
            metadatas = []
            for path in paths:
                path_str = str(path)
                if path_str.lower().endswith(".jpg"):
                    metadatas.append(
                        {
                            "SourceFile": path,
                            "MakerNotes:ContentIdentifier": "aaa",
                        }
                    )
                elif path_str.lower().endswith(".mov"):
                    metadatas.append(
                        {
                            "SourceFile": path,
                            "QuickTime:ContentIdentifier": "aaa",
                        }
                    )
                else:
                    metadatas.append({"SourceFile": path})
            return list(reversed(metadatas))

    subfolder = tmp_path / "input"
    subfolder.mkdir()
    (subfolder / "IMG_1.jpg").write_bytes(b"x")
    (subfolder / "IMG_1(2).mov").write_bytes(b"x")

    result = scan_directory(
        str(subfolder), exif_match=True, et=FakeEt()
    )

    assert result.pairs == [("IMG_1.jpg", "IMG_1(2).mov")]
    assert result.unpaired_images == []
    assert result.unpaired_videos == []


@pytest.mark.parametrize("recursive", [False, True])
def test_missing_directory_raises(tmp_path, recursive):
    with pytest.raises(FileNotFoundError):
        scan_directory(str(tmp_path / "nope"), recursive=recursive)

    file_path = tmp_path / "file.txt"
    file_path.write_text("x")
    with pytest.raises(FileNotFoundError):
        scan_directory(str(file_path), recursive=recursive)
