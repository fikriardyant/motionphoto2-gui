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
