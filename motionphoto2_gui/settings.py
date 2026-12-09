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
