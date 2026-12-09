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
- Tkinter: included with most Python installs; Debian/Ubuntu also need `sudo apt install python3-tk python3-venv`.
- ExifTool in PATH: https://exiftool.org/

Install ExifTool per platform:

- Windows: download the zip from https://exiftool.org/, unzip it, rename `exiftool(-k).exe` to `exiftool.exe`, keep `exiftool_files` beside it, and add the folder to PATH.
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

Windows (Command Prompt), instead:

```bat
py -m venv .venv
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
pip install -e ".[dev]"
python -m pytest -v
```

The integration test generates a synthetic JPG and MOV pair.
It skips itself when ffmpeg or ExifTool is missing.

## License

MIT. See LICENSE.
