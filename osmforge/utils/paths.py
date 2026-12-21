"""Resolve local osmforge storage paths."""

import os
from pathlib import Path

from platformdirs import user_data_path

PBF_FILENAME = "united-kingdom-latest.osm.pbf"


def get_data_dir(data_dir: str | Path | None = None) -> Path:
    """
    Resolve the osmforge data directory.
    """

    if data_dir is not None:
        return Path(data_dir).expanduser()

    if env := os.getenv("OSMFORGE_DATA_DIR"):
        return Path(env).expanduser()

    return user_data_path("osmforge", appauthor=False)


def get_raw_dir(data_dir: str | Path | None = None) -> Path:
    """
    Resolve the raw data directory.
    """

    return get_data_dir(data_dir) / "raw"


def get_pbf_path(data_dir: str | Path | None = None) -> Path:
    """
    Resolve the local PBF file path.
    """

    return get_raw_dir(data_dir) / PBF_FILENAME
