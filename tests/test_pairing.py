from motionphoto2_gui.engine.directory import (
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
