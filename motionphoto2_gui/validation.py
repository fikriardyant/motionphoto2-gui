from __future__ import annotations

import shutil
from pathlib import Path

from .settings import GuiSettings


def exiftool_missing(which=None) -> bool:
    return (which or shutil.which)("exiftool") is None


def validate_settings(settings: GuiSettings) -> list[str]:
    errors: list[str] = []

    if settings.mode == "single":
        if not settings.input_image or not Path(settings.input_image).is_file():
            errors.append("Pick an input image file.")
        if not settings.input_video or not Path(settings.input_video).is_file():
            errors.append("Pick an input video file.")
        if (
            settings.input_image
            and settings.input_video
            and Path(settings.input_image).is_file()
            and Path(settings.input_video).is_file()
            and Path(settings.input_image).resolve()
            == Path(settings.input_video).resolve()
        ):
            errors.append("Image and video files must differ.")
        if settings.output_file and settings.overwrite:
            errors.append("Output file cannot combine with Overwrite.")
        if settings.output_file and not Path(settings.output_file).parent.is_dir():
            errors.append("Output file folder does not exist.")
    elif settings.mode == "folder":
        if not settings.input_directory:
            errors.append("Pick an input folder.")
        elif not Path(settings.input_directory).is_dir():
            errors.append("Input folder does not exist.")
        if (
            settings.output_directory
            and Path(settings.output_directory).exists()
            and not Path(settings.output_directory).is_dir()
        ):
            errors.append("Output folder is not a folder.")
        if settings.copy_unmuxed and not settings.output_directory:
            errors.append("Copy Unmuxed needs an output folder.")
        if settings.incremental_mode and not settings.output_directory:
            errors.append("Incremental Mode needs an output folder.")
        if settings.output_directory and settings.overwrite:
            errors.append("Output folder cannot combine with Overwrite.")
        if (
            settings.copy_unmuxed
            and settings.overwrite
            and not settings.output_directory
        ):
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
    else:
        errors.append("Select a mode.")

    return errors
