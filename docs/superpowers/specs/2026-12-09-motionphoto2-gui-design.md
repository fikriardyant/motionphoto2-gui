# MotionPhoto2 GUI — Design

Date: 2026-12-09
Status: Approved 2026-12-09, plus five added features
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
- Optional single-pair mode with image, video, and output file pickers.
- Checkboxes for the main MotionPhoto2 directory options:
  Match by EXIF, Recursive, Copy Unmuxed, Incremental Mode,
  Keep Temp, Overwrite, Delete Video.
- Safe defaults: Match by EXIF on, Overwrite off, Delete Video off.
- Live log output while conversion runs.
- Run button disabled during conversion.
- Clear startup error if ExifTool is missing.
- Conversion work runs off the UI thread.
- Preview Scan button shows matched pairs before conversion.
- Progress bar and Cancel button control long runs.
- Settings and folders persist between sessions.
- Open Output Folder button opens the result folder.
- Safe Google Photos Preset button applies safe defaults.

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
- The GUI layer must use only the Python standard library.
- The vendored engine keeps its upstream dependencies: `pyexiftool` and `lxml`.
- List both engine dependencies in `requirements.txt`.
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

Vendor upstream commit `ff46699215f1071ada579140d73994a4be29a399`.
Record that hash in NOTICE. Convert upstream `sys.exit` calls in
`Muxer` into raised exceptions, so one bad pair cannot kill a batch.

Keep the engine free of Tkinter imports. Tests must run headless.

### GUI layer

One Tkinter window with these controls:

- Input Directory entry plus Browse button.
- Output Directory entry plus Browse button.
- Mode choice: Folder mode (default) or Single pair mode.
- Single pair mode swaps folder fields for Image file and Video file pickers.
- Output Directory stays optional in folder mode.
- Blank output writes `<stem>.LIVE.<ext>` beside the source image.
- Single pair mode shows an Output File picker instead.
- The picker defaults to `<stem>.LIVE.<ext>` beside the image.
- Folder-only checkboxes disable themselves in single pair mode.
- Checkboxes for the options listed under Goals.
- Verbose checkbox.
- Run button.
- Log text pane.
- Preview Scan button beside Run.
- Progress bar under the controls.
- Cancel button beside Run, enabled only during a run.
- Open Output Folder button, enabled after a run.
- Safe Google Photos Preset button.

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
- Reject Output Directory plus Overwrite together.
- Reject Copy Unmuxed plus Overwrite together.
- Reject Copy Unmuxed plus Delete Video together.
- Reject Copy Unmuxed without Output Directory.
- Reject Incremental Mode without Output Directory.
- Overwrite replaces the original image only when output stays blank.
- Show one clear popup per problem.

### Settings persistence

- Save folders, mode, and checkbox states to `motionphoto2_gui_config.json`.
- The file sits beside `run_gui.py` for source runs.
- Load the file at startup when it exists.
- Ignore a corrupt file and log one line.
- Save settings when the user clicks Run or Preview Scan.
- Add the config file to `.gitignore`.

### Safe Google Photos Preset

- Match by EXIF on and Copy Unmuxed on.
- Recursive, Incremental Mode, Keep Temp, and Verbose off.
- Overwrite and Delete Video off.
- Blank output becomes a sibling `<input folder>_motion_photos` path.
- User can change every value after applying the preset.

### Run flow

1. User picks folders with Browse buttons.
2. User ticks options or applies the preset.
3. User clicks Preview Scan or Run.
4. Preview Scan lists matched pairs and unpaired files. It writes nothing.
5. Run starts the engine in a worker thread.
6. Engine prints progress lines and updates the progress bar.
7. Cancel stops the loop after the current pair finishes.
8. One failing pair logs an error and the run continues.
9. GUI re-enables Run and shows a summary popup.
10. The summary counts converted, skipped, and failed files.
11. Open Output Folder button becomes enabled after the run.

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
- Integration test generates a synthetic JPG and MOV pair at test time.
- Never commit personal photos or real Live Photo pairs as fixtures.
- The pair carries matching ContentIdentifier values for EXIF match tests.
- Skip the integration test automatically when ExifTool is absent.
- Manual smoke test: open the GUI, pick a mixed folder, run conversion,
  confirm the log and the output files.
- Unit test Preview Scan counts for a mixed temp folder.
- Unit test Preview Scan writes no files.
- Unit test config save and load roundtrip.
- Unit test preset applies the expected flag set.
- Unit test Cancel stops the loop between pairs.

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
- Builder check settled: engine dependencies stay pyexiftool plus lxml.
- Builder check settled: output directory stays optional, upstream rules apply.
- Builder check settled: single pair mode gets an output file picker.
- Builder check settled: batch runs continue past one failing pair.
- Builder check settled: upstream snapshot pinned by commit hash.
- Builder check settled: test fixtures are generated synthetic pairs.
- Added 2026-12-09: preview scan, progress bar, and Cancel button.
- Added 2026-12-09: remembered settings and open output button.
- Added 2026-12-09: safe Google Photos preset button.
- Added features picked by Fikri from builder proposals.
