from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from . import utils

IMAGE_EXTENSIONS = {".heic", ".heif", ".avif", ".jpg", ".jpeg"}
VIDEO_EXTENSIONS = {".mp4", ".mov"}


@dataclass
class ScanResult:
    pairs: list[tuple[str, str]] = field(default_factory=list)
    unpaired_images: list[str] = field(default_factory=list)
    unpaired_videos: list[str] = field(default_factory=list)
    unsupported: list[str] = field(default_factory=list)
    already_motion: list[str] = field(default_factory=list)


def list_files(
    input_dir: str, recursive: bool
) -> tuple[list[str], list[str], list[str]]:
    base = Path(input_dir)
    if recursive:
        rel_paths = [
            str(path.relative_to(base))
            for path in sorted(base.rglob("*"))
            if path.is_file()
        ]
    else:
        rel_paths = [
            path.name for path in sorted(base.iterdir()) if path.is_file()
        ]
    images = [
        rel for rel in rel_paths if Path(rel).suffix.lower() in IMAGE_EXTENSIONS
    ]
    videos = [
        rel for rel in rel_paths if Path(rel).suffix.lower() in VIDEO_EXTENSIONS
    ]
    unsupported = [
        rel
        for rel in rel_paths
        if Path(rel).suffix.lower() not in IMAGE_EXTENSIONS
        and Path(rel).suffix.lower() not in VIDEO_EXTENSIONS
    ]
    return images, videos, unsupported


def match_by_filename(
    images: list[str], videos: list[str]
) -> tuple[list[tuple[str, str]], list[str], list[str]]:
    remaining = list(videos)
    pairs: list[tuple[str, str]] = []
    unmatched: list[str] = []
    for image in images:
        stem = str(Path(image).with_suffix(""))
        hit = None
        for ext in (".mp4", ".mov", ".MP4", ".MOV"):
            candidate = stem + ext
            if candidate in remaining:
                hit = candidate
                break
        if hit is not None:
            pairs.append((image, hit))
            remaining.remove(hit)
        else:
            unmatched.append(image)
    return pairs, unmatched, remaining


def match_by_exif(
    images: list[str],
    videos: list[str],
    image_ids: dict[str, Optional[str]],
    video_ids: dict[str, Optional[str]],
) -> tuple[list[tuple[str, str]], list[str], list[str]]:
    by_id: dict[str, list[str]] = {}
    for video in videos:
        content_id = (video_ids.get(video) or "").strip()
        if content_id:
            by_id.setdefault(content_id, []).append(video)
    pairs: list[tuple[str, str]] = []
    unmatched: list[str] = []
    used: set[str] = set()
    for image in images:
        content_id = (image_ids.get(image) or "").strip()
        candidates = by_id.get(content_id) if content_id else None
        if candidates:
            video = candidates.pop(0)
            pairs.append((image, video))
            used.add(video)
        else:
            unmatched.append(image)
    remaining = [video for video in videos if video not in used]
    return pairs, unmatched, remaining


def _id_map(
    base: Path, rel_paths: list[str], et, metadata_key: str
) -> dict[str, Optional[str]]:
    if not rel_paths:
        return {}
    metadatas = et.get_metadata([str(base / rel) for rel in rel_paths])
    return {
        rel: meta.get(metadata_key) for rel, meta in zip(rel_paths, metadatas)
    }


def scan_directory(
    input_dir: str,
    *,
    recursive: bool = False,
    exif_match: bool = False,
    et=None,
) -> ScanResult:
    base = Path(input_dir)
    images, videos, unsupported = list_files(input_dir, recursive)

    already_motion: list[str] = []
    if et is not None:
        keep: list[str] = []
        for image in images:
            if utils.is_motion_photo(str(base / image), et):
                already_motion.append(image)
            else:
                keep.append(image)
        images = keep

    if exif_match:
        if et is None:
            raise ValueError("exif_match needs an ExifTool helper")
        image_ids = _id_map(base, images, et, "MakerNotes:ContentIdentifier")
        video_ids = _id_map(base, videos, et, "QuickTime:ContentIdentifier")
        pairs, unmatched, remaining = match_by_exif(
            images, videos, image_ids, video_ids
        )
    else:
        pairs, unmatched, remaining = match_by_filename(images, videos)

    return ScanResult(
        pairs=pairs,
        unpaired_images=unmatched,
        unpaired_videos=remaining,
        unsupported=unsupported,
        already_motion=already_motion,
    )
