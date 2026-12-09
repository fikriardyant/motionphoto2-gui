from __future__ import annotations

import shutil
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

import exiftool

from . import utils
from .Muxer import Muxer
from .utils import input_output_binary_compare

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
        if Path(video).suffix.lower() not in VIDEO_EXTENSIONS:
            continue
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
        content_id = str(video_ids.get(video) or "").strip()
        if content_id:
            by_id.setdefault(content_id, deque()).append(idx)
    pairs: list[tuple[str, str]] = []
    unmatched: list[str] = []
    used_indices: set[int] = set()
    for image in images:
        content_id = str(image_ids.get(image) or "").strip()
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


@dataclass
class ConvertOptions:
    output_directory: Optional[str] = None
    exif_match: bool = False
    recursive: bool = False
    copy_unmuxed: bool = False
    incremental_mode: bool = False
    delete_video: bool = False
    overwrite: bool = False
    keep_temp: bool = False
    verbose: bool = False


@dataclass
class RunSummary:
    converted: int = 0
    skipped: int = 0
    copied: int = 0
    failed: int = 0
    cancelled: bool = False
    failures: list[str] = field(default_factory=list)


def convert_pair(
    image_fpath: str,
    video_fpath: str,
    output_fpath: Optional[str] = None,
    *,
    et,
    delete_video: bool = False,
    overwrite: bool = False,
    keep_temp: bool = False,
    verbose: bool = False,
) -> None:
    Muxer(
        image_fpath=image_fpath,
        video_fpath=video_fpath,
        exiftool=et,
        output_fpath=output_fpath,
        delete_video=delete_video,
        delete_temp=not keep_temp,
        overwrite=overwrite,
        verbose=verbose,
    ).mux()


def convert_directory(
    input_dir: str,
    options: ConvertOptions,
    *,
    et,
    log: Callable[[str], None] = print,
    progress: Optional[Callable[[int, int], None]] = None,
    cancel_event=None,
) -> RunSummary:
    """Convert all pairs found under ``input_dir``.

    ``log`` and ``progress`` are called synchronously on the calling
    thread. When called from a worker thread, they must be thread-safe
    and must not raise. ``cancel_event`` is any object with an
    ``is_set()`` method. ``progress(index, total)`` fires after each
    pair finishes.
    """
    base = Path(input_dir).resolve()
    output_base = None
    if options.output_directory:
        output_base = Path(options.output_directory).resolve()
    if options.copy_unmuxed and output_base is None:
        raise ValueError("copy_unmuxed needs an output directory")

    scan = scan_directory(
        str(base),
        recursive=options.recursive,
        exif_match=options.exif_match,
        et=et,
    )
    if output_base is not None:
        output_base.mkdir(parents=True, exist_ok=True)

    summary = RunSummary()
    total = len(scan.pairs)
    if progress is not None:
        progress(0, total)

    for index, (image, video) in enumerate(scan.pairs, start=1):
        if cancel_event is not None and cancel_event.is_set():
            summary.cancelled = True
            log("Conversion cancelled by user.")
            break
        output_subdir = None
        if output_base is not None:
            output_subdir = output_base / Path(image).parent
            if options.incremental_mode:
                existing = output_base / Path(image)
                if existing.exists() and input_output_binary_compare(
                    str(base / video), str(existing)
                ):
                    summary.skipped += 1
                    log(f"Skipping {image}: already converted")
                    if progress is not None:
                        progress(index, total)
                    continue

        try:
            if output_subdir is not None:
                output_subdir.mkdir(parents=True, exist_ok=True)
            Muxer(
                image_fpath=str(base / image),
                video_fpath=str(base / video),
                exiftool=et,
                output_directory=str(output_subdir) if output_subdir else None,
                delete_video=options.delete_video,
                delete_temp=not options.keep_temp,
                overwrite=options.overwrite,
                verbose=options.verbose,
            ).mux()
            summary.converted += 1
            log(f"Converted {image}")
        except Exception as exc:
            summary.failed += 1
            failure = f"{image}: {exc}"
            summary.failures.append(failure)
            log(f"FAILED {failure}")
        if progress is not None:
            progress(index, total)

    if cancel_event is not None and cancel_event.is_set():
        summary.cancelled = True

    if options.copy_unmuxed and not summary.cancelled and output_base is not None:
        sources = (
            list(scan.unpaired_images)
            + list(scan.already_motion)
            + list(scan.unpaired_videos)
            + list(scan.unsupported)
        )
        for rel in sources:
            if cancel_event is not None and cancel_event.is_set():
                summary.cancelled = True
                log("Conversion cancelled by user.")
                break
            try:
                destination_dir = output_base / Path(rel).parent
                destination_dir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(base / rel, destination_dir)
            except Exception as exc:
                summary.failed += 1
                summary.failures.append(f"{rel}: {exc}")
                log(f"FAILED {rel}: {exc}")
                continue
            summary.copied += 1
            log(f"Copied unpaired {rel}")

    return summary
