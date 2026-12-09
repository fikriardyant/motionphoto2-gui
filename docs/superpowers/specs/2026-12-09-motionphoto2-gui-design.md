# MotionPhoto2 GUI — Design

Date: 2026-12-09
Status: Draft for approval
Project folder: `~/Documents/Motionphoto2 gui`
Proposed GitHub repo: `motionphoto2-gui` under `fikriardyant`

## Intent and why

An iPhone Live Photo is two files. Android and Google Photos on Android
treat those two files as separate items. Android Motion Photos solve this
with one file that contains a still image plus a video part.

MotionPhoto2 already converts Apple Live Photo pairs into Google and
Samsung Motion Photos. Its built-in Gooey screen is basic, and its main
workflow expects command-line flags or typed paths.

Fikri wants a clean dedicated GUI for everyday use. The GUI must offer
folder pickers instead of typed paths. MotionPhoto2 stays the core engine.
The new project must say so in its README and give credit upstream.

## Goals

- One window for folder conversion.
- Input Directory picker button.
- Output Directory picker button.
- Optional single-pair mode with image and video file pickers.
- Checkboxes for the main MotionPhoto2 directory options:
  Match by EXIF, Recursive, Copy Unmuxed, Incremental Mode,
  Keep Temp, Overwrite, Delete Video.
- Safe defaults: Match by EXIF on, Overwrite off, Delete Video off.
- Live log output while conversion runs.
- Run button disabled during conversion.
- Clear startup error if ExifTool is missing.
- Conversion work runs off the UI thread.

## Non-goals

- No rewrite of the MotionPhoto2 muxing logic.
- No Android or iPhone app in v1.
- No upload to Google Photos or any network service.
- No fix for HDR metadata limits in Google Photos.
- No editing of individual photos inside the GUI.

## Anti-goals

- The GUI must never delete or overwrite originals by surprise.
- The GUI must never hide which files it converted or skipped.
- The project must never present upstream MotionPhoto2 work as new work.

## Constraints

- Upstream code is MIT licensed. Keep the upstream LICENSE file.
- Keep a NOTICE or README credit naming PetrVys/MotionPhoto2 as the core engine.
- MotionPhoto2 needs Python 3 and ExifTool in PATH.
- The GUI itself must use only the Python standard library.
- Tkinter folder dialogs must work on Windows, macOS, and Linux.
- Conversion stays fully offline.

## Approaches considered

### A. Python + Tkinter wrapping MotionPhoto2 code — chosen

The GUI imports MotionPhoto2 engine functions directly.

- Fastest path because the engine already uses Python.
- No extra GUI dependency.
- Native folder dialogs come from Tkinter.
- Weakness: Tkinter looks plain, and packaging still must handle ExifTool.

### B. Rust + egui launching bundled Python code

- Rust gives a small and fast native binary.
- The GUI must still launch bundled MotionPhoto2 Python code.
- Packaging becomes much more complex.

### C. Go + Fyne launching bundled Python code

- Go gives a small native binary too.
- Fyne needs CGO for desktop windows.
- Windows builds from Linux become difficult.

Fikri picked approach A on 2026-12-09.

## Design

### Engine layer

Vendor the MotionPhoto2 Python files into an `engine/` folder:

- `Muxer.py`
- `utils.py`
- `constants.py`
- `SamsungTags.py`

Adapt the directory-mode logic from `motionphoto2.py` into a plain
function that accepts paths and option flags. Drop the Gooey CLI wrapper.
Keep the filename matching and EXIF ContentIdentifier matching behavior.

Keep the engine free of Tkinter imports. Tests must run headless.

### GUI layer

One Tkinter window with these controls:

- Input Directory entry plus Browse button.
- Output Directory entry plus Browse button.
- Mode choice: Folder mode (default) or Single pair mode.
- Single pair mode swaps folder fields for Image file and Video file pickers.
- Checkboxes for the options listed under Goals.
- Verbose checkbox.
- Run button.
- Log text pane.

GUI defaults:

- Match by EXIF: on.
- Recursive: off.
- Copy Unmuxed: off.
- Incremental Mode: off.
- Keep Temp: off.
- Overwrite: off.
- Delete Video: off.
- Verbose: off.

GUI validation before a run:

- Input path must exist.
- Output path differs from input path when Copy Unmuxed is on.
- Single pair mode needs both files picked.
- Show one clear popup per problem.

### Run flow

1. User picks folders with Browse buttons.
2. User ticks options.
3. User clicks Run.
4. GUI starts the engine in a worker thread.
5. Engine prints progress lines into the log pane.
6. GUI re-enables Run at the end and shows a done popup.

### ExifTool handling

- Check for `exiftool` at startup.
- If missing, show a popup with install guidance per platform.
- Do not start a conversion without ExifTool.

### Packaging

- V1 success means: source GUI runs from a fresh clone.
- README documents Python and ExifTool setup per platform.
- A Windows executable is a follow-up after v1 verification.
- PyInstaller is the expected packaging path. A GitHub Actions Windows
  build is the builder's call.

### Repository layout

```text
motionphoto2-gui/
  README.md
  LICENSE
  NOTICE
  requirements.txt
  pyproject.toml
  run_gui.py
  motionphoto2_gui/
    __init__.py
    __main__.py
    app.py
    engine/
      __init__.py
      Muxer.py
      utils.py
      constants.py
      SamsungTags.py
      directory.py
  tests/
    test_pairing.py
    test_directory_mode.py
```

### README duties

- State that MotionPhoto2 is the core engine of this GUI.
- Link the upstream repo: https://github.com/PetrVys/MotionPhoto2
- Explain the Live Photo split problem in two short paragraphs.
- Give run instructions for Windows, macOS, and Linux.
- State the ExifTool requirement up front.

## Testing

- Unit tests for filename pairing.
- Unit tests for EXIF ContentIdentifier pairing.
- Unit tests for unpaired images and videos.
- Unit tests for Copy Unmuxed behavior.
- Unit tests for matched-pair-only output by default.
- Integration test with a small JPG and MOV sample pair, skipped
  automatically when ExifTool is absent.
- Manual smoke test: open the GUI, pick a mixed folder, run conversion,
  confirm the log and the output files.

## Publish step

1. Initialize the git repo in the project folder.
2. Commit the design doc first, then the implementation commits.
3. Create `motionphoto2-gui` on GitHub under `fikriardyant`.
4. Push `main`.
5. Verify the README renders and names MotionPhoto2 as the core engine.

Visibility assumption: public, matching the credit statement purpose.
Fikri confirms or corrects this at approval time.

## Left to the builder

- Exact module split inside the GUI layer.
- Log streaming mechanism between worker thread and Tk widgets.
- Whether packaging uses GitHub Actions, local PyInstaller, or both.
- Sample fixture format for tests, JPG plus MOV preferred.
- Icon and window title text.
- Whether single-pair mode ships in v1 or right after folder mode.

## Calls made by the builder side

- Approach A picked by Fikri.
- Repo name `motionphoto2-gui` proposed from the folder name.
- Public visibility assumed. Fikri can correct it.
- Vendoring upstream files with attribution, instead of a git submodule.
- Gooey dependency dropped. Tkinter replaces it.
