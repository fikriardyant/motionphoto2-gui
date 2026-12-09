# MotionPhoto2 GUI Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a clean Tkinter GUI that uses vendored MotionPhoto2 code as its core engine, with folder pickers, preview scan, progress, cancel, remembered settings, a safe preset, and an open-output button, then publish it to GitHub.

**Architecture:** The vendored MotionPhoto2 engine keeps all muxing logic. A new engine layer exposes pairing, scanning, and conversion functions with explicit options. A Tkinter app collects settings, validates them, and runs the engine on a worker thread. Settings, preset, and validation logic stay in pure modules so tests run headless.

**Tech Stack:** Python 3.10+, Tkinter (standard library), pyexiftool, lxml, ExifTool binary, pytest.

## Global Constraints

- The GUI layer must use only the Python standard library.
- The vendored engine keeps its upstream dependencies: `pyexiftool` and `lxml`.
- List both engine dependencies in `requirements.txt`.
- MotionPhoto2 needs Python 3 and ExifTool in PATH.
- Keep the upstream LICENSE file.
- Keep a NOTICE or README credit naming PetrVys/MotionPhoto2 as the core engine.
- Match by EXIF: on.
- Overwrite: off.
- Delete Video: off.
- Conversion stays fully offline.
- Tkinter folder dialogs must work on Windows, macOS, and Linux.
- Vendor upstream commit `ff46699215f1071ada579140d73994a4be29a399`.
- Record that hash in NOTICE.
- Test fixtures are generated synthetic pairs. Never commit personal photos.

## File Structure

- Create: `motionphoto2_gui/engine/Muxer.py` — upstream muxer, adapted imports and `MuxError`.
- Create: `motionphoto2_gui/engine/utils.py` — upstream helpers, adapted imports.
- Create: `motionphoto2_gui/engine/constants.py` — upstream constants, unchanged.
- Create: `motionphoto2_gui/engine/SamsungTags.py` — upstream Samsung tags, adapted imports.
- Create: `motionphoto2_gui/engine/directory.py` — listing, pairing, scan, convert functions.
- Create: `motionphoto2_gui/engine/__init__.py` — package marker.
- Create: `motionphoto2_gui/settings.py` — `GuiSettings`, load/save, safe preset.
- Create: `motionphoto2_gui/validation.py` — combo validation and ExifTool check.
- Create: `motionphoto2_gui/app.py` — Tkinter window and worker-thread glue.
- Create: `motionphoto2_gui/__init__.py` — package marker.
- Create: `motionphoto2_gui/__main__.py` — `python -m motionphoto2_gui` entry point.
- Create: `run_gui.py` — double-click friendly entry point.
- Create: `tests/test_engine_imports.py` — vendored engine import and `MuxError` tests.
- Create: `tests/test_pairing.py` — pure pairing and scan tests.
- Create: `tests/test_directory_convert.py` — conversion loop tests with a fake muxer.
- Create: `tests/test_settings.py` — settings roundtrip, corrupt file, preset tests.
- Create: `tests/test_validation.py` — validation rule tests.
- Create: `tests/test_app_helpers.py` — open-folder command helper tests.
- Create: `tests/test_integration_synthetic.py` — real mux of a generated pair.
- Create: `README.md` — user docs naming MotionPhoto2 as the core engine.
- Create: `NOTICE` — upstream pin and credit.
- Create: `LICENSE` — upstream MIT license text.
- Create: `requirements.txt` — `pyexiftool`, `lxml`.
- Create: `pyproject.toml` — project metadata and pytest config.
- Create: `.gitignore` — venv, caches, config file, converted outputs.

---

### Task 1: Scaffold project and vendor the pinned engine

**Files:**
- Create: `motionphoto2_gui/engine/Muxer.py`
- Create: `motionphoto2_gui/engine/utils.py`
- Create: `motionphoto2_gui/engine/constants.py`
- Create: `motionphoto2_gui/engine/SamsungTags.py`
- Create: `motionphoto2_gui/engine/__init__.py`
- Create: `motionphoto2_gui/__init__.py`
- Create: `LICENSE`
- Create: `NOTICE`
- Create: `requirements.txt`
- Create: `pyproject.toml`
- Create: `.gitignore`
- Test: `tests/test_engine_imports.py`

**Interfaces:**
- Consumes: upstream repo `https://github.com/PetrVys/MotionPhoto2` at commit `ff46699215f1071ada579140d73994a4be29a399`.
- Produces: `from motionphoto2_gui.engine.Muxer import Muxer, MuxError`; `MuxError` is an `Exception` subclass raised instead of `sys.exit(1)`.

- [ ] **Step 1: Write the failing test**

Create `tests/test_engine_imports.py`:

```python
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
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_engine_imports.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'motionphoto2_gui'`.

- [ ] **Step 3: Create venv and base files**

Run:

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
```

Create `requirements.txt`:

```text
pyexiftool
lxml
```

Create `pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=61"]
build-backend = "setuptools.build_meta"

[project]
name = "motionphoto2-gui"
version = "0.1.0"
description = "Tkinter GUI using MotionPhoto2 as the core engine"
requires-python = ">=3.10"
dependencies = [
    "pyexiftool",
    "lxml",
]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

Create `.gitignore`:

```gitignore
.venv/
__pycache__/
*.pyc
motionphoto2_gui_config.json
*.LIVE.*
*.LIVE.XMP
```

Create empty `motionphoto2_gui/__init__.py` and `motionphoto2_gui/engine/__init__.py`:

```python
"""MotionPhoto2 GUI package."""
```

```python
"""Vendored MotionPhoto2 engine. See NOTICE."""
```

- [ ] **Step 4: Fetch the pinned upstream snapshot and copy engine files**

Run:

```bash
rm -rf /tmp/opencode/motionphoto2-upstream
git clone https://github.com/PetrVys/MotionPhoto2.git /tmp/opencode/motionphoto2-upstream
git -C /tmp/opencode/motionphoto2-upstream checkout ff46699215f1071ada579140d73994a4be29a399
cp /tmp/opencode/motionphoto2-upstream/Muxer.py motionphoto2_gui/engine/Muxer.py
cp /tmp/opencode/motionphoto2-upstream/utils.py motionphoto2_gui/engine/utils.py
cp /tmp/opencode/motionphoto2-upstream/constants.py motionphoto2_gui/engine/constants.py
cp /tmp/opencode/motionphoto2-upstream/SamsungTags.py motionphoto2_gui/engine/SamsungTags.py
cp /tmp/opencode/motionphoto2-upstream/LICENSE LICENSE
```

Expected: `git -C /tmp/opencode/motionphoto2-upstream rev-parse HEAD` prints `ff46699215f1071ada579140d73994a4be29a399`.

- [ ] **Step 5: Adapt imports in the vendored files**

In `motionphoto2_gui/engine/Muxer.py`, replace:

```python
from utils import (
```

with:

```python
from .utils import (
```

Replace:

```python
import constants as const
from SamsungTags import SamsungTags
```

with:

```python
from . import constants as const
from .SamsungTags import SamsungTags
```

In `motionphoto2_gui/engine/utils.py`, replace:

```python
import constants as const
```

with:

```python
from . import constants as const
```

In `motionphoto2_gui/engine/SamsungTags.py`, replace:

```python
import constants as const
```

with:

```python
from . import constants as const
```

- [ ] **Step 6: Replace upstream `sys.exit(1)` calls with `MuxError`**

In `motionphoto2_gui/engine/Muxer.py`, replace `class Muxer:` with:

```python
class MuxError(Exception):
    pass


class Muxer:
```

Replace each failing block with a raise:

```python
        if os.path.isfile(self.image_fpath) is False:
            self.logger.error("Image file doesn't exist")
            raise MuxError("Image file doesn't exist")
```

```python
        if os.path.isfile(self.video_fpath) is False:
            self.logger.error("Video file doesn't exist")
            raise MuxError("Video file doesn't exist")
```

```python
            if os.path.exists(self.output_directory) is False:
                self.logger.error("Output directory doesn't exist, please create")
                raise MuxError("Output directory doesn't exist, please create")
```

```python
        if self.overwrite is True and output_fpath is not None:
            self.logger.error("Output file cannot be use overwrite option")
            raise MuxError("Output file cannot be use overwrite option")
```

```python
        if output_fpath is not None and self.output_directory is not None:
            self.logger.error("Output file cannot be use with output directory")
            raise MuxError("Output file cannot be use with output directory")
```

Guard the temp-file cleanup against the `no_xmp` path. Replace:

```python
        if self.delete_temp is True:
            os.remove(xmp_updated)
```

with:

```python
        if self.delete_temp is True and self.no_xmp is False:
            os.remove(xmp_updated)
```

Verify no exit calls remain:

Run: `grep -n "sys.exit" motionphoto2_gui/engine/Muxer.py`
Expected: no output.

- [ ] **Step 7: Write NOTICE**

Create `NOTICE`:

```text
MotionPhoto2 GUI
================

This project is a graphical interface. MotionPhoto2 is its core engine.

Upstream project: https://github.com/PetrVys/MotionPhoto2
Upstream author: Petr Vysinky (PetrVys)
Vendored upstream commit: ff46699215f1071ada579140d73994a4be29a399

The files in motionphoto2_gui/engine/ are vendored from that upstream
commit with import and error-handling adaptations. The upstream MIT
license text is kept in the LICENSE file at the repository root.
```

- [ ] **Step 8: Install dependencies and run the test**

Run:

```bash
.venv/bin/pip install -r requirements.txt pytest
.venv/bin/python -m pytest tests/test_engine_imports.py -v
```

Expected: PASS, `1 passed`.

- [ ] **Step 9: Commit**

```bash
git add .gitignore LICENSE NOTICE pyproject.toml requirements.txt motionphoto2_gui tests/test_engine_imports.py
git commit -m "feat: vendor pinned MotionPhoto2 engine"
```

---

### Task 2: Pairing and scan logic

**Files:**
- Create: `motionphoto2_gui/engine/directory.py`
- Test: `tests/test_pairing.py`

**Interfaces:**
- Consumes: `motionphoto2_gui.engine.utils.is_motion_photo(fpath, et)`.
- Produces:
  - `list_files(input_dir: str, recursive: bool) -> tuple[list[str], list[str], list[str]]`
  - `match_by_filename(images, videos) -> tuple[list[tuple[str, str]], list[str], list[str]]`
  - `match_by_exif(images, videos, image_ids, video_ids) -> tuple[list[tuple[str, str]], list[str], list[str]]`
  - `scan_directory(input_dir, *, recursive=False, exif_match=False, et=None) -> ScanResult`
  - `ScanResult(pairs, unpaired_images, unpaired_videos, unsupported, already_motion)`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_pairing.py`:

```python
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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_pairing.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'motionphoto2_gui.engine.directory'`.

- [ ] **Step 3: Write `directory.py` listing, matching, and scan code**

Create `motionphoto2_gui/engine/directory.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_pairing.py -v`
Expected: PASS, `4 passed`.

- [ ] **Step 5: Commit**

```bash
git add motionphoto2_gui/engine/directory.py tests/test_pairing.py
git commit -m "feat: add pairing and scan logic"
```

---

### Task 3: Conversion loop with summary, copy-unmuxed, and cancel

**Files:**
- Modify: `motionphoto2_gui/engine/directory.py`
- Test: `tests/test_directory_convert.py`

**Interfaces:**
- Consumes: `scan_directory` from Task 2, `Muxer` and `MuxError` from Task 1.
- Produces:
  - `ConvertOptions(output_directory=None, exif_match=False, recursive=False, copy_unmuxed=False, incremental_mode=False, delete_video=False, overwrite=False, keep_temp=False, verbose=False)`
  - `RunSummary(converted=0, skipped=0, failed=0, cancelled=False, failures=[])`
  - `convert_pair(image_fpath, video_fpath, output_fpath=None, *, et, delete_video=False, overwrite=False, keep_temp=False, verbose=False) -> None`
  - `convert_directory(input_dir, options, *, et, log=print, progress=None, cancel_event=None) -> RunSummary`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_directory_convert.py`:

```python
import threading

from motionphoto2_gui.engine import directory
from motionphoto2_gui.engine.directory import ConvertOptions, convert_directory


class FakeExifTool:
    def execute(self, *args, **kwargs):
        return b""

    def get_metadata(self, paths):
        return [{} for _ in paths]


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
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_directory_convert.py -v`
Expected: FAIL with `ImportError: cannot import name 'ConvertOptions'`.

- [ ] **Step 3: Add conversion code to `directory.py`**

Replace the import block at the top of `motionphoto2_gui/engine/directory.py`:

```python
from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from . import utils
from .Muxer import Muxer
from .utils import input_output_binary_compare
```

Append this code to the end of `directory.py`:

```python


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
    base = Path(input_dir).resolve()
    output_base = None
    if options.output_directory:
        output_base = Path(options.output_directory).resolve()
        output_base.mkdir(parents=True, exist_ok=True)
    if options.copy_unmuxed and output_base is None:
        raise ValueError("copy_unmuxed needs an output directory")

    scan = scan_directory(
        str(base),
        recursive=options.recursive,
        exif_match=options.exif_match,
        et=et,
    )
    summary = RunSummary()
    total = len(scan.pairs)
    if progress is not None:
        progress(0, total)

    for index, (image, video) in enumerate(scan.pairs, start=1):
        if cancel_event is not None and cancel_event.is_set():
            summary.cancelled = True
            log("Conversion cancelled by user.")
            break
        if progress is not None:
            progress(index, total)

        output_subdir = None
        if output_base is not None:
            output_subdir = output_base / Path(image).parent
            output_subdir.mkdir(parents=True, exist_ok=True)
            if options.incremental_mode:
                existing = output_base / Path(image)
                if existing.exists() and input_output_binary_compare(
                    str(base / video), str(existing)
                ):
                    summary.skipped += 1
                    log(f"Skipping {image}: already converted")
                    continue

        try:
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

    if options.copy_unmuxed and not summary.cancelled and output_base is not None:
        sources = (
            list(scan.unpaired_images)
            + list(scan.already_motion)
            + list(scan.unpaired_videos)
            + list(scan.unsupported)
        )
        for rel in sources:
            destination_dir = output_base / Path(rel).parent
            destination_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(base / rel, destination_dir)
            log(f"Copied unpaired {rel}")

    if progress is not None and not summary.cancelled:
        progress(total, total)
    return summary
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_directory_convert.py tests/test_pairing.py -v`
Expected: PASS, `8 passed`.

- [ ] **Step 5: Commit**

```bash
git add motionphoto2_gui/engine/directory.py tests/test_directory_convert.py
git commit -m "feat: add conversion loop with summary and cancel"
```

---

### Task 4: Settings and safe preset

**Files:**
- Create: `motionphoto2_gui/settings.py`
- Test: `tests/test_settings.py`

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces:
  - `GuiSettings` dataclass with fields `mode`, `input_directory`, `output_directory`, `input_image`, `input_video`, `output_file`, `exif_match`, `recursive`, `copy_unmuxed`, `incremental_mode`, `keep_temp`, `overwrite`, `delete_video`, `verbose`.
  - `default_config_path() -> Path`
  - `load_settings(path: Path) -> GuiSettings`
  - `save_settings(path: Path, settings: GuiSettings) -> None`
  - `apply_safe_preset(settings: GuiSettings) -> GuiSettings`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_settings.py`:

```python
from motionphoto2_gui.settings import (
    GuiSettings,
    apply_safe_preset,
    load_settings,
    save_settings,
)


def test_settings_roundtrip(tmp_path):
    path = tmp_path / "config.json"
    original = GuiSettings(
        input_directory="/photos",
        output_directory="/out",
        exif_match=True,
        recursive=True,
    )
    save_settings(path, original)

    loaded = load_settings(path)

    assert loaded == original


def test_corrupt_config_returns_defaults(tmp_path):
    path = tmp_path / "config.json"
    path.write_text("not json", encoding="utf-8")

    loaded = load_settings(path)

    assert loaded == GuiSettings()


def test_safe_preset_sets_safe_flags(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path / "photos"),
        recursive=True,
        incremental_mode=True,
        keep_temp=True,
        verbose=True,
        overwrite=True,
        delete_video=True,
    )

    preset = apply_safe_preset(settings)

    assert preset.exif_match is True
    assert preset.copy_unmuxed is True
    assert preset.recursive is False
    assert preset.incremental_mode is False
    assert preset.keep_temp is False
    assert preset.verbose is False
    assert preset.overwrite is False
    assert preset.delete_video is False
    assert preset.output_directory == str(tmp_path / "photos_motion_photos")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_settings.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'motionphoto2_gui.settings'`.

- [ ] **Step 3: Write `settings.py`**

Create `motionphoto2_gui/settings.py`:

```python
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path

CONFIG_FILENAME = "motionphoto2_gui_config.json"


@dataclass
class GuiSettings:
    mode: str = "folder"
    input_directory: str = ""
    output_directory: str = ""
    input_image: str = ""
    input_video: str = ""
    output_file: str = ""
    exif_match: bool = True
    recursive: bool = False
    copy_unmuxed: bool = False
    incremental_mode: bool = False
    keep_temp: bool = False
    overwrite: bool = False
    delete_video: bool = False
    verbose: bool = False


def default_config_path() -> Path:
    return Path(__file__).resolve().parent.parent / CONFIG_FILENAME


def load_settings(path: Path) -> GuiSettings:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return GuiSettings()
    if not isinstance(data, dict):
        return GuiSettings()
    known = {field.name for field in fields(GuiSettings)}
    values = {key: value for key, value in data.items() if key in known}
    return GuiSettings(**values)


def save_settings(path: Path, settings: GuiSettings) -> None:
    path.write_text(
        json.dumps(asdict(settings), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def apply_safe_preset(settings: GuiSettings) -> GuiSettings:
    preset = replace(
        settings,
        exif_match=True,
        copy_unmuxed=True,
        recursive=False,
        incremental_mode=False,
        keep_temp=False,
        verbose=False,
        overwrite=False,
        delete_video=False,
    )
    if not preset.output_directory and preset.input_directory:
        input_path = Path(preset.input_directory.rstrip("/\\"))
        if input_path.name:
            preset.output_directory = str(
                input_path.parent / f"{input_path.name}_motion_photos"
            )
    return preset
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_settings.py -v`
Expected: PASS, `3 passed`.

- [ ] **Step 5: Commit**

```bash
git add motionphoto2_gui/settings.py tests/test_settings.py
git commit -m "feat: add GUI settings and safe preset"
```

---

### Task 5: Validation rules

**Files:**
- Create: `motionphoto2_gui/validation.py`
- Test: `tests/test_validation.py`

**Interfaces:**
- Consumes: `GuiSettings` from Task 4.
- Produces:
  - `validate_settings(settings: GuiSettings) -> list[str]`
  - `exiftool_missing(which=shutil.which) -> bool`

- [ ] **Step 1: Write the failing tests**

Create `tests/test_validation.py`:

```python
from motionphoto2_gui.settings import GuiSettings
from motionphoto2_gui.validation import exiftool_missing, validate_settings


def test_folder_mode_needs_existing_input(tmp_path):
    settings = GuiSettings(input_directory=str(tmp_path))
    assert validate_settings(settings) == []

    settings.input_directory = str(tmp_path / "missing")
    assert validate_settings(settings) == ["Input folder does not exist."]


def test_copy_unmuxed_needs_output(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path), copy_unmuxed=True
    )
    assert "Copy Unmuxed needs an output folder." in validate_settings(settings)


def test_output_plus_overwrite_rejected(tmp_path):
    out_dir = tmp_path / "out"
    settings = GuiSettings(
        input_directory=str(tmp_path),
        output_directory=str(out_dir),
        overwrite=True,
    )
    errors = validate_settings(settings)
    assert "Output folder cannot combine with Overwrite." in errors


def test_same_input_output_rejected_with_copy_unmuxed(tmp_path):
    settings = GuiSettings(
        input_directory=str(tmp_path),
        output_directory=str(tmp_path),
        copy_unmuxed=True,
    )
    assert "Output folder must differ from input folder." in validate_settings(
        settings
    )


def test_single_mode_needs_both_files(tmp_path):
    settings = GuiSettings(mode="single")
    errors = validate_settings(settings)
    assert "Pick an input image file." in errors
    assert "Pick an input video file." in errors


def test_exiftool_missing_check():
    assert exiftool_missing(which=lambda name: None) is True
    assert exiftool_missing(which=lambda name: "/usr/bin/exiftool") is False
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `.venv/bin/python -m pytest tests/test_validation.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'motionphoto2_gui.validation'`.

- [ ] **Step 3: Write `validation.py`**

Create `motionphoto2_gui/validation.py`:

```python
from __future__ import annotations

import shutil
from pathlib import Path

from .settings import GuiSettings


def exiftool_missing(which=shutil.which) -> bool:
    return which("exiftool") is None


def validate_settings(settings: GuiSettings) -> list[str]:
    errors: list[str] = []

    if settings.mode == "single":
        if not settings.input_image or not Path(settings.input_image).is_file():
            errors.append("Pick an input image file.")
        if not settings.input_video or not Path(settings.input_video).is_file():
            errors.append("Pick an input video file.")
    else:
        if not settings.input_directory:
            errors.append("Pick an input folder.")
        elif not Path(settings.input_directory).is_dir():
            errors.append("Input folder does not exist.")

    if settings.copy_unmuxed and not settings.output_directory:
        errors.append("Copy Unmuxed needs an output folder.")
    if settings.incremental_mode and not settings.output_directory:
        errors.append("Incremental Mode needs an output folder.")
    if settings.output_directory and settings.overwrite:
        errors.append("Output folder cannot combine with Overwrite.")
    if settings.copy_unmuxed and settings.overwrite:
        errors.append("Copy Unmuxed cannot combine with Overwrite.")
    if settings.copy_unmuxed and settings.delete_video:
        errors.append("Copy Unmuxed cannot combine with Delete Video.")
    if (
        settings.copy_unmuxed
        and settings.input_directory
        and settings.output_directory
        and Path(settings.input_directory).resolve()
        == Path(settings.output_directory).resolve()
    ):
        errors.append("Output folder must differ from input folder.")

    return errors
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_validation.py -v`
Expected: PASS, `6 passed`.

- [ ] **Step 5: Commit**

```bash
git add motionphoto2_gui/validation.py tests/test_validation.py
git commit -m "feat: add GUI validation rules"
```

---

### Task 6: Tkinter GUI application

**Files:**
- Create: `motionphoto2_gui/app.py`
- Create: `motionphoto2_gui/__main__.py`
- Create: `run_gui.py`
- Test: `tests/test_app_helpers.py`

**Interfaces:**
- Consumes: `ConvertOptions`, `convert_directory`, `convert_pair`, `scan_directory` from Task 3; `GuiSettings`, `load_settings`, `save_settings`, `apply_safe_preset`, `default_config_path` from Task 4; `validate_settings`, `exiftool_missing` from Task 5.
- Produces:
  - `MotionPhoto2App(config_path=None)` Tk root class with `mainloop()`.
  - `open_folder_command(path, system_name=None) -> list[str] | None` (`None` means Windows `os.startfile`).
  - `open_folder(path) -> None`.
  - `python -m motionphoto2_gui` and `python run_gui.py` both launch the GUI.

- [ ] **Step 1: Write the failing test**

Create `tests/test_app_helpers.py`:

```python
from motionphoto2_gui.app import open_folder_command


def test_open_folder_command_linux():
    assert open_folder_command("/tmp/out", "Linux") == ["xdg-open", "/tmp/out"]


def test_open_folder_command_macos():
    assert open_folder_command("/tmp/out", "Darwin") == ["open", "/tmp/out"]


def test_open_folder_command_windows_uses_startfile():
    assert open_folder_command("C:\\out", "Windows") is None
```

- [ ] **Step 2: Run test to verify it fails**

Run: `.venv/bin/python -m pytest tests/test_app_helpers.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'motionphoto2_gui.app'`.

- [ ] **Step 3: Write `app.py`**

Create `motionphoto2_gui/app.py`:

```python
from __future__ import annotations

import os
import platform
import queue
import subprocess
import threading
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

import exiftool

from .engine.directory import (
    ConvertOptions,
    convert_directory,
    convert_pair,
    scan_directory,
)
from .settings import (
    GuiSettings,
    apply_safe_preset,
    default_config_path,
    load_settings,
    save_settings,
)
from .validation import exiftool_missing, validate_settings


def open_folder_command(path, system_name=None):
    system_name = system_name or platform.system()
    if system_name == "Windows":
        return None
    if system_name == "Darwin":
        return ["open", str(path)]
    return ["xdg-open", str(path)]


def open_folder(path) -> None:
    command = open_folder_command(path)
    if command is None:
        os.startfile(str(path))
    else:
        subprocess.Popen(command)


class MotionPhoto2App(tk.Tk):
    def __init__(self, config_path=None):
        super().__init__()
        self.title("MotionPhoto2 GUI")
        self.geometry("780x680")
        self.minsize(640, 520)
        self._config_path = (
            Path(config_path) if config_path else default_config_path()
        )
        self._queue: queue.Queue = queue.Queue()
        self._cancel = threading.Event()
        self._worker: threading.Thread | None = None
        self._build_vars()
        self._build_ui()
        self._apply_settings(load_settings(self._config_path))
        self._poll_queue()
        if exiftool_missing():
            self._log("ExifTool not found in PATH. Install ExifTool first.")
            self.after(
                300,
                lambda: messagebox.showwarning(
                    "ExifTool missing",
                    "Install ExifTool, then restart this app.",
                ),
            )

    def _build_vars(self) -> None:
        defaults = GuiSettings()
        self._mode = tk.StringVar(value=defaults.mode)
        self._input_directory = tk.StringVar(value=defaults.input_directory)
        self._output_directory = tk.StringVar(value=defaults.output_directory)
        self._input_image = tk.StringVar(value=defaults.input_image)
        self._input_video = tk.StringVar(value=defaults.input_video)
        self._output_file = tk.StringVar(value=defaults.output_file)
        self._exif_match = tk.BooleanVar(value=defaults.exif_match)
        self._recursive = tk.BooleanVar(value=defaults.recursive)
        self._copy_unmuxed = tk.BooleanVar(value=defaults.copy_unmuxed)
        self._incremental = tk.BooleanVar(value=defaults.incremental_mode)
        self._keep_temp = tk.BooleanVar(value=defaults.keep_temp)
        self._overwrite = tk.BooleanVar(value=defaults.overwrite)
        self._delete_video = tk.BooleanVar(value=defaults.delete_video)
        self._verbose = tk.BooleanVar(value=defaults.verbose)

    def _build_ui(self) -> None:
        frame = ttk.Frame(self, padding=10)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)

        ttk.Radiobutton(
            frame, text="Folder mode", variable=self._mode,
            value="folder", command=self._set_mode,
        ).grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(
            frame, text="Single pair mode", variable=self._mode,
            value="single", command=self._set_mode,
        ).grid(row=0, column=1, sticky="w")

        self._folder_frame = ttk.Frame(frame)
        self._folder_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        self._folder_frame.columnconfigure(1, weight=1)
        self._folder_frame.columnconfigure(2, weight=1)
        ttk.Label(self._folder_frame, text="Input folder").grid(row=0, column=0, sticky="w")
        ttk.Entry(self._folder_frame, textvariable=self._input_directory).grid(
            row=0, column=1, sticky="ew"
        )
        ttk.Button(
            self._folder_frame, text="Browse...",
            command=lambda: self._pick_directory(self._input_directory),
        ).grid(row=0, column=2)
        ttk.Label(self._folder_frame, text="Output folder").grid(row=1, column=0, sticky="w")
        ttk.Entry(self._folder_frame, textvariable=self._output_directory).grid(
            row=1, column=1, sticky="ew"
        )
        ttk.Button(
            self._folder_frame, text="Browse...",
            command=lambda: self._pick_directory(self._output_directory),
        ).grid(row=1, column=2)

        self._single_frame = ttk.Frame(frame)
        self._single_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        self._single_frame.columnconfigure(1, weight=1)
        self._single_frame.columnconfigure(2, weight=1)
        image_types = [("Images", "*.heic *.heif *.avif *.jpg *.jpeg"), ("All files", "*.*")]
        video_types = [("Videos", "*.mov *.mp4"), ("All files", "*.*")]
        ttk.Label(self._single_frame, text="Image file").grid(row=0, column=0, sticky="w")
        ttk.Entry(self._single_frame, textvariable=self._input_image).grid(
            row=0, column=1, sticky="ew"
        )
        ttk.Button(
            self._single_frame, text="Browse...",
            command=lambda: self._pick_file(self._input_image, image_types),
        ).grid(row=0, column=2)
        ttk.Label(self._single_frame, text="Video file").grid(row=1, column=0, sticky="w")
        ttk.Entry(self._single_frame, textvariable=self._input_video).grid(
            row=1, column=1, sticky="ew"
        )
        ttk.Button(
            self._single_frame, text="Browse...",
            command=lambda: self._pick_file(self._input_video, video_types),
        ).grid(row=1, column=2)
        ttk.Label(self._single_frame, text="Output file").grid(row=2, column=0, sticky="w")
        ttk.Entry(self._single_frame, textvariable=self._output_file).grid(
            row=2, column=1, sticky="ew"
        )
        ttk.Button(
            self._single_frame, text="Browse...",
            command=self._pick_output_file,
        ).grid(row=2, column=2)

        checks = ttk.Frame(frame)
        checks.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 0))
        options = [
            ("Match by EXIF", self._exif_match),
            ("Recursive", self._recursive),
            ("Copy Unmuxed", self._copy_unmuxed),
            ("Incremental Mode", self._incremental),
            ("Keep Temp", self._keep_temp),
            ("Overwrite", self._overwrite),
            ("Delete Video", self._delete_video),
            ("Verbose", self._verbose),
        ]
        for index, (label, variable) in enumerate(options):
            ttk.Checkbutton(checks, text=label, variable=variable).grid(
                row=index // 3, column=index % 3, sticky="w", padx=(0, 12)
            )

        buttons = ttk.Frame(frame)
        buttons.grid(row=3, column=0, columnspan=3, sticky="w", pady=(8, 0))
        self._preset_button = ttk.Button(
            buttons, text="Safe Google Photos Preset", command=self._apply_preset
        )
        self._preset_button.pack(side="left")
        self._preview_button = ttk.Button(
            buttons, text="Preview Scan", command=self._preview
        )
        self._preview_button.pack(side="left", padx=(6, 0))
        self._run_button = ttk.Button(buttons, text="Run", command=self._run)
        self._run_button.pack(side="left", padx=(6, 0))
        self._cancel_button = ttk.Button(
            buttons, text="Cancel", command=self._cancel_run, state="disabled"
        )
        self._cancel_button.pack(side="left", padx=(6, 0))
        self._open_button = ttk.Button(
            buttons, text="Open Output Folder...",
            command=self._open_output, state="disabled",
        )
        self._open_button.pack(side="left", padx=(6, 0))

        self._progress = ttk.Progressbar(frame, mode="determinate", maximum=100)
        self._progress.grid(row=4, column=0, columnspan=3, sticky="ew", pady=(8, 0))

        self._log_text = scrolledtext.ScrolledText(frame, height=16, wrap="word")
        self._log_text.grid(row=5, column=0, columnspan=3, sticky="nsew", pady=(8, 0))
        frame.rowconfigure(5, weight=1)

    def _set_mode(self) -> None:
        if self._mode.get() == "single":
            self._folder_frame.grid_forget()
            self._single_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(6, 0))
        else:
            self._single_frame.grid_forget()
            self._folder_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=(6, 0))

    def _log(self, message) -> None:
        self._log_text.insert("end", f"{message}\n")
        self._log_text.see("end")

    def _queue_log(self, message) -> None:
        self._queue.put(("log", str(message)))

    def _queue_progress(self, current: int, total: int) -> None:
        self._queue.put(("progress", (current, total)))

    def _collect_settings(self) -> GuiSettings:
        return GuiSettings(
            mode=self._mode.get(),
            input_directory=self._input_directory.get(),
            output_directory=self._output_directory.get(),
            input_image=self._input_image.get(),
            input_video=self._input_video.get(),
            output_file=self._output_file.get(),
            exif_match=self._exif_match.get(),
            recursive=self._recursive.get(),
            copy_unmuxed=self._copy_unmuxed.get(),
            incremental_mode=self._incremental.get(),
            keep_temp=self._keep_temp.get(),
            overwrite=self._overwrite.get(),
            delete_video=self._delete_video.get(),
            verbose=self._verbose.get(),
        )

    def _apply_settings(self, settings: GuiSettings) -> None:
        self._mode.set(settings.mode)
        self._input_directory.set(settings.input_directory)
        self._output_directory.set(settings.output_directory)
        self._input_image.set(settings.input_image)
        self._input_video.set(settings.input_video)
        self._output_file.set(settings.output_file)
        self._exif_match.set(settings.exif_match)
        self._recursive.set(settings.recursive)
        self._copy_unmuxed.set(settings.copy_unmuxed)
        self._incremental.set(settings.incremental_mode)
        self._keep_temp.set(settings.keep_temp)
        self._overwrite.set(settings.overwrite)
        self._delete_video.set(settings.delete_video)
        self._verbose.set(settings.verbose)
        self._set_mode()

    def _save_settings(self) -> GuiSettings:
        settings = self._collect_settings()
        save_settings(self._config_path, settings)
        return settings

    def _apply_preset(self) -> None:
        self._apply_settings(apply_safe_preset(self._collect_settings()))
        self._log("Safe Google Photos preset applied.")

    def _pick_directory(self, variable: tk.StringVar) -> None:
        picked = filedialog.askdirectory(initialdir=variable.get() or None)
        if picked:
            variable.set(picked.replace("/", os.sep))

    def _pick_file(self, variable: tk.StringVar, file_types) -> None:
        picked = filedialog.askopenfilename(
            filetypes=file_types, initialdir=variable.get() or None
        )
        if picked:
            variable.set(picked.replace("/", os.sep))

    def _pick_output_file(self) -> None:
        image = self._input_image.get()
        initial_dir = str(Path(image).parent) if image else None
        initial_file = ""
        suffix = ".jpg"
        if image:
            source = Path(image)
            suffix = source.suffix or ".jpg"
            initial_file = f"{source.stem}.LIVE{suffix}"
        picked = filedialog.asksaveasfilename(
            initialdir=initial_dir,
            initialfile=initial_file,
            defaultextension=suffix,
        )
        if picked:
            self._output_file.set(picked.replace("/", os.sep))

    def _validated_settings(self):
        settings = self._save_settings()
        errors = validate_settings(settings)
        if errors:
            messagebox.showerror("Check settings", "\n".join(errors))
            return None
        if exiftool_missing():
            messagebox.showerror(
                "ExifTool missing",
                "Install ExifTool and add it to PATH first.",
            )
            return None
        return settings

    def _start_worker(self, target) -> None:
        if self._worker is not None and self._worker.is_alive():
            return
        self._cancel.clear()
        self._progress["maximum"] = 100
        self._progress["value"] = 0
        self._preview_button.configure(state="disabled")
        self._run_button.configure(state="disabled")
        self._cancel_button.configure(state="normal")

        def runner():
            try:
                result = target()
                self._queue.put(("done", result))
            except Exception as exc:
                self._queue.put(("error", f"{type(exc).__name__}: {exc}"))

        self._worker = threading.Thread(target=runner, daemon=True)
        self._worker.start()

    def _preview(self) -> None:
        settings = self._validated_settings()
        if settings is None:
            return
        if settings.mode == "single":
            def job():
                with exiftool.ExifToolHelper() as et:
                    if not settings.exif_match:
                        return ("pair_check", "Pair ready. EXIF matching is off.")
                    image_meta, video_meta = et.get_metadata(
                        [settings.input_image, settings.input_video]
                    )
                    image_id = (
                        image_meta.get("MakerNotes:ContentIdentifier") or ""
                    ).strip()
                    video_id = (
                        video_meta.get("QuickTime:ContentIdentifier") or ""
                    ).strip()
                    if image_id and image_id == video_id:
                        return ("pair_check", "Files match by ContentIdentifier.")
                    return (
                        "pair_check",
                        "Files do not match by ContentIdentifier.",
                    )

            self._start_worker(job)
            return

        def job():
            with exiftool.ExifToolHelper() as et:
                result = scan_directory(
                    settings.input_directory,
                    recursive=settings.recursive,
                    exif_match=settings.exif_match,
                    et=et,
                )
            return ("scan", result)

        self._start_worker(job)

    def _run(self) -> None:
        settings = self._validated_settings()
        if settings is None:
            return
        if settings.mode == "single":
            def job():
                with exiftool.ExifToolHelper() as et:
                    convert_pair(
                        settings.input_image,
                        settings.input_video,
                        settings.output_file or None,
                        et=et,
                        delete_video=settings.delete_video,
                        overwrite=settings.overwrite,
                        keep_temp=settings.keep_temp,
                        verbose=settings.verbose,
                    )
                return ("pair_done", None)

            self._start_worker(job)
            return

        def job():
            options = ConvertOptions(
                output_directory=settings.output_directory or None,
                exif_match=settings.exif_match,
                recursive=settings.recursive,
                copy_unmuxed=settings.copy_unmuxed,
                incremental_mode=settings.incremental_mode,
                delete_video=settings.delete_video,
                overwrite=settings.overwrite,
                keep_temp=settings.keep_temp,
                verbose=settings.verbose,
            )
            with exiftool.ExifToolHelper() as et:
                summary = convert_directory(
                    settings.input_directory,
                    options,
                    et=et,
                    log=self._queue_log,
                    progress=self._queue_progress,
                    cancel_event=self._cancel,
                )
            return ("convert", summary)

        self._start_worker(job)

    def _cancel_run(self) -> None:
        self._cancel.set()
        self._log("Cancel requested. Stopping after the current file.")

    def _open_output(self) -> None:
        settings = self._collect_settings()
        if settings.mode == "single":
            target = settings.output_file or settings.input_image
            path = str(Path(target).parent) if target else ""
        else:
            path = settings.output_directory or settings.input_directory
        if not path or not Path(path).exists():
            messagebox.showerror("Open output", "Output folder does not exist yet.")
            return
        try:
            open_folder(path)
        except OSError as exc:
            messagebox.showerror("Open output", str(exc))

    def _poll_queue(self) -> None:
        try:
            while True:
                kind, payload = self._queue.get_nowait()
                if kind == "log":
                    self._log(payload)
                elif kind == "progress":
                    current, total = payload
                    if total > 0:
                        self._progress["maximum"] = total
                        self._progress["value"] = current
                elif kind == "done":
                    self._on_done(payload)
                elif kind == "error":
                    self._finish_worker()
                    self._log(f"ERROR: {payload}")
                    messagebox.showerror("Error", payload)
        except queue.Empty:
            pass
        self.after(100, self._poll_queue)

    def _finish_worker(self) -> None:
        self._worker = None
        self._preview_button.configure(state="normal")
        self._run_button.configure(state="normal")
        self._cancel_button.configure(state="disabled")

    def _on_done(self, payload) -> None:
        self._finish_worker()
        kind, data = payload
        if kind == "scan":
            self._log(f"Matched pairs: {len(data.pairs)}")
            for image, video in data.pairs:
                self._log(f"PAIR  {image}  +  {video}")
            for label, items in (
                ("Already Motion Photos", data.already_motion),
                ("Unpaired images", data.unpaired_images),
                ("Unpaired videos", data.unpaired_videos),
                ("Unsupported files", data.unsupported),
            ):
                self._log(f"{label}: {len(items)}")
                for item in items:
                    self._log(f"  {item}")
            messagebox.showinfo("Preview Scan", "Scan finished. See the log pane.")
        elif kind == "pair_check":
            self._log(f"Preview: {data}")
            messagebox.showinfo("Preview Scan", data)
        elif kind == "pair_done":
            self._log("Conversion finished.")
            self._open_button.configure(state="normal")
            messagebox.showinfo("Done", "Conversion finished.")
        elif kind == "convert":
            summary = data
            self._log(
                f"Done. Converted: {summary.converted}, "
                f"Skipped: {summary.skipped}, Failed: {summary.failed}"
            )
            if summary.cancelled:
                self._log("Run stopped early by Cancel.")
            self._open_button.configure(state="normal")
            messagebox.showinfo(
                "Done",
                f"Converted: {summary.converted}\n"
                f"Skipped: {summary.skipped}\n"
                f"Failed: {summary.failed}",
            )


def main() -> None:
    MotionPhoto2App().mainloop()


if __name__ == "__main__":
    main()
```

Create `motionphoto2_gui/__main__.py`:

```python
from .app import main

if __name__ == "__main__":
    main()
```

Create `run_gui.py`:

```python
#!/usr/bin/env python3
from motionphoto2_gui.app import main

if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `.venv/bin/python -m pytest tests/test_app_helpers.py -v`
Expected: PASS, `3 passed`. The Tk window itself needs a display, so no widget test runs headless.

- [ ] **Step 5: Commit**

```bash
git add motionphoto2_gui/app.py motionphoto2_gui/__main__.py run_gui.py tests/test_app_helpers.py
git commit -m "feat: add Tkinter GUI with folder pickers"
```

---

### Task 7: Synthetic integration test, README, and manual smoke test

**Files:**
- Create: `tests/test_integration_synthetic.py`
- Create: `README.md`

**Interfaces:**
- Consumes: `convert_directory` and `ConvertOptions` from Task 3.
- Produces: end-to-end proof that a generated JPG plus MOV pair becomes one Motion Photo file; user documentation.

- [ ] **Step 1: Write the integration test**

Create `tests/test_integration_synthetic.py`:

```python
import shutil
import subprocess

import pytest

from motionphoto2_gui.engine.directory import ConvertOptions, convert_directory


def _ffmpeg_pair(folder):
    jpg = folder / "IMG_0001.jpg"
    mov = folder / "IMG_0001.mov"
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "color=c=blue:s=64x64:d=1:r=10",
            str(jpg),
        ],
        check=True, capture_output=True,
    )
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", "testsrc=s=64x64:d=1:r=10",
            str(mov),
        ],
        check=True, capture_output=True,
    )
    return jpg, mov


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg missing")
@pytest.mark.skipif(shutil.which("exiftool") is None, reason="ExifTool missing")
def test_generated_pair_becomes_motion_photo(tmp_path):
    import exiftool

    jpg, _mov = _ffmpeg_pair(tmp_path)
    source_size = jpg.stat().st_size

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
    assert output.stat().st_size > source_size
```

- [ ] **Step 2: Run the integration test or see the skip reason**

Run: `.venv/bin/python -m pytest tests/test_integration_synthetic.py -v`
Expected: PASS with real ExifTool and ffmpeg, or SKIP with `ExifTool missing`. On the dev machine, install ExifTool first (Task 8 Step 1), then rerun for PASS.

- [ ] **Step 3: Run the full test suite**

Run: `.venv/bin/python -m pytest -v`
Expected: every test passes or skips with a clear missing-tool reason.

- [ ] **Step 4: Write the README**

Create `README.md`:

````markdown
# MotionPhoto2 GUI

MotionPhoto2 is the core engine of this GUI.
This app gives that engine a clean window with folder pickers.

## The problem

An iPhone Live Photo is two files: a still image and a MOV video.
Android treats those two files as separate items.

An Android Motion Photo is one file with a video part inside it.
Google Photos plays that file as one moving photo on any device.

## What this app does

- Picks a mixed folder with a Browse button.
- Converts each matched Live Photo pair into one Motion Photo file.
- Skips regular photos and standalone videos by default.
- Copies unpaired files only when Copy Unmuxed is on.
- Shows a Preview Scan before it writes anything.

## Requirements

- Python 3.10 or newer.
- ExifTool in PATH: https://exiftool.org/

Install ExifTool per platform:

- Windows: use the installer at https://exiftool.org/ and accept the defaults.
- macOS: `brew install exiftool`
- Debian and Ubuntu: `sudo apt install libimage-exiftool-perl`
- Arch Linux: `sudo pacman -S perl-image-exiftool`
- Fedora: `sudo dnf install perl-Image-ExifTool`

## Run from source

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run_gui.py
```

Windows activation instead:

```bat
.venv\Scripts\activate
pip install -r requirements.txt
python run_gui.py
```

## First run checklist

1. Pick your input folder.
2. Tick Match by EXIF.
3. Click Safe Google Photos Preset for safe defaults.
4. Click Preview Scan and read the pair list.
5. Click Run.
6. Upload the output files to Google Photos from any device.

Leave Overwrite and Delete Video off until you trust the output.
Keep the original pair files until you check the converted files.

## Core engine credit

MotionPhoto2 is the core engine of this GUI.
Upstream: https://github.com/PetrVys/MotionPhoto2
Vendored upstream commit: `ff46699215f1071ada579140d73994a4be29a399`

See the NOTICE file for details. Upstream license text is in LICENSE.

## Tests

```bash
python -m pytest -v
```

The integration test generates a synthetic JPG and MOV pair.
It skips itself when ffmpeg or ExifTool is missing.

## License

MIT. See LICENSE.
````

- [ ] **Step 5: Manual smoke test**

Run: `.venv/bin/python run_gui.py`
Expected: the GUI window opens. Then check each item by hand:

- Input folder Browse dialog opens and fills the field.
- Preview Scan lists pairs from a test folder with one pair and one regular photo.
- Run converts the pair and the summary popup counts match.
- Open Output Folder opens the output location.
- Close and reopen the app. Folder fields keep the last values.
- Safe Google Photos Preset resets dangerous checkboxes to off.

- [ ] **Step 6: Commit**

```bash
git add README.md tests/test_integration_synthetic.py
git commit -m "docs: add README and synthetic integration test"
```

---

### Task 8: Install ExifTool locally and publish to GitHub

**Files:**
- No code files. GitHub repository operations only.

**Interfaces:**
- Consumes: clean working tree from Task 7, GitHub login `fikriardyant`.
- Produces: public repo `fikriardyant/motionphoto2-gui` with README naming MotionPhoto2 as the core engine.

- [ ] **Step 1: Verify ExifTool exists on the dev machine**

Run: `command -v exiftool`
Expected: prints a path. If empty, install it, for example on Arch Linux:

```bash
sudo pacman -S perl-image-exiftool
```

Then rerun Step 2 of Task 7 until the integration test passes.

- [ ] **Step 2: Verify a clean tree and full suite**

Run:

```bash
git status --short
.venv/bin/python -m pytest -v
```

Expected: no status output, all tests pass or skip with clear reasons.

- [ ] **Step 3: Create the GitHub repo and push**

Run:

```bash
gh repo create motionphoto2-gui --public --source=. --remote=origin --push
```

Expected: repo `https://github.com/fikriardyant/motionphoto2-gui` exists with `main` pushed.

- [ ] **Step 4: Verify the published repo**

Run: `gh repo view fikriardyant/motionphoto2-gui --json name,url,visibility`
Expected: name `motionphoto2-gui`, visibility `PUBLIC`, URL `https://github.com/fikriardyant/motionphoto2-gui`.

- [ ] **Step 5: Final commit check**

Run: `git log --oneline`
Expected: design commits first, then one commit per task in order.
