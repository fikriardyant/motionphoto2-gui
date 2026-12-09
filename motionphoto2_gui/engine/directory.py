from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import exiftool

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
    if not base.is_dir():
        raise FileNotFoundError(f"Input directory does not exist: {base}")
    if recursive:
        rel_paths = [
            path.relative_to(base).as_posix()
            for path in sorted(base.rglob("*"))
            if path.is_file()
        ]
    else:
        rel_paths = [
            path.name for path in sorted(base.iterdir()) if path.is_file()
        ]
    images: list[str] = []
    videos: list[str] = []
    unsupported: list[str] = []
    for rel in rel_paths:
        suffix = Path(rel).suffix.lower()
        if suffix in IMAGE_EXTENSIONS:
            images.append(rel)
        elif suffix in VIDEO_EXTENSIONS:
            videos.append(rel)
        else:
            unsupported.append(rel)
    return images, videos, unsupported


def _video_extension_priority(video: str) -> int:
    suffix = Path(video).suffix.lower()
    if suffix == ".mp4":
        return 0
    if suffix == ".mov":
        return 1
    return 2


def match_by_filename(
    images: list[str], videos: list[str]
) -> tuple[list[tuple[str, str]], list[str], list[str]]:
    by_stem: dict[str, deque[tuple[int, str]]] = {}
    for idx, video in enumerate(videos):
        key = Path(video).with_suffix("").as_posix()
        by_stem.setdefault(key, deque()).append((idx, video))
    for key, candidates in by_stem.items():
        by_stem[key] = deque(
            sorted(
                candidates,
                key=lambda item: (
                    _video_extension_priority(item[1]),
                    item[1],
                    item[0],
                ),
            )
        )

    pairs: list[tuple[str, str]] = []
    unmatched: list[str] = []
    used_indices: set[int] = set()
    for image in images:
        key = Path(image).with_suffix("").as_posix()
        candidates = by_stem.get(key)
        if candidates:
            idx, video = candidates.popleft()
            pairs.append((image, video))
            used_indices.add(idx)
        else:
            unmatched.append(image)
    remaining = [
        video for idx, video in enumerate(videos) if idx not in used_indices
    ]
    return pairs, unmatched, remaining


def match_by_exif(
    images: list[str],
    videos: list[str],
    image_ids: dict[str, Optional[str]],
    video_ids: dict[str, Optional[str]],
) -> tuple[list[tuple[str, str]], list[str], list[str]]:
    by_id: dict[str, deque[int]] = {}
    for idx, video in enumerate(videos):
        content_id = (video_ids.get(video) or "").strip()
        if content_id:
            by_id.setdefault(content_id, deque()).append(idx)
    pairs: list[tuple[str, str]] = []
    unmatched: list[str] = []
    used_indices: set[int] = set()
    for image in images:
        content_id = (image_ids.get(image) or "").strip()
        candidates = by_id.get(content_id) if content_id else None
        if candidates:
            image_parent = Path(image).parent.as_posix()
            image_stem = Path(image).stem
            chosen_idx = candidates[0]
            chosen_key: tuple[int, int, int] | None = None
            for idx in candidates:
                video = videos[idx]
                same_parent = Path(video).parent.as_posix() == image_parent
                same_stem = Path(video).stem == image_stem
                key = (
                    0 if same_parent else 1,
                    0 if same_stem else 1,
                    idx,
                )
                if chosen_key is None or key < chosen_key:
                    chosen_key = key
                    chosen_idx = idx
            candidates.remove(chosen_idx)
            pairs.append((image, videos[chosen_idx]))
            used_indices.add(chosen_idx)
        else:
            unmatched.append(image)
    remaining = [
        video for idx, video in enumerate(videos) if idx not in used_indices
    ]
    return pairs, unmatched, remaining


def _id_map(
    base: Path,
    rel_paths: list[str],
    et: exiftool.ExifToolHelper,
    metadata_key: str,
) -> dict[str, Optional[str]]:
    if not rel_paths:
        return {}
    requested = [str(base / rel) for rel in rel_paths]
    metadatas = et.get_metadata(requested)
    if len(metadatas) != len(requested):
        raise ValueError(
            f"ExifTool returned {len(metadatas)} metadata records "
            f"for {len(requested)} requested files"
        )

    by_source: dict[str, dict] = {}
    for meta in metadatas:
        source = meta.get("SourceFile")
        if not source:
            raise ValueError(
                "ExifTool metadata record is missing SourceFile"
            )
        normalized = Path(source).resolve().as_posix()
        if normalized in by_source:
            raise ValueError(
                f"ExifTool returned duplicate metadata "
                f"for SourceFile: {source}"
            )
        by_source[normalized] = meta

    bare_key = metadata_key.rsplit(":", 1)[-1]
    result: dict[str, Optional[str]] = {}
    for rel in rel_paths:
        normalized = Path(base / rel).resolve().as_posix()
        meta = by_source.get(normalized)
        if meta is None:
            raise ValueError(
                f"ExifTool metadata missing for requested file: {base / rel}"
            )
        value = meta.get(metadata_key)
        if value is None:
            value = meta.get(bare_key)
        result[rel] = None if value is None else str(value)
    return result


def scan_directory(
    input_dir: str,
    *,
    recursive: bool = False,
    exif_match: bool = False,
    et: Optional[exiftool.ExifToolHelper] = None,
) -> ScanResult:
    """Scan a directory and pair images with matching videos.

    When ``et`` is supplied, already-motion detection probes each image
    with up to two ExifTool ``execute`` calls. This cost is kept for
    upstream parity (Task 3 will keep this visible in tests).
    """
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
