"""
Download and cache the OpenStreetMap PBF extract.
"""

from pathlib import Path

import requests
from tqdm import tqdm

from osmforge.utils.paths import get_pbf_path

PBF_URL = "https://download.geofabrik.de/europe/united-kingdom-latest.osm.pbf"

CHUNK_SIZE = 1024 * 1024


def download(
    force: bool = False,
    data_dir: str | Path | None = None,
) -> Path:
    """
    Download the UK OpenStreetMap PBF extract.

    Args:
        force (bool):
            Replace the existing local extract if True.
        data_dir (str | Path):
            Override the default osmforge data directory.

    Returns:
        Path: Path to the locally stored PBF file.
    """
    dest = get_pbf_path(data_dir)
    dest.parent.mkdir(parents=True, exist_ok=True)

    if dest.exists() and not force:
        return dest

    tmp = dest.with_suffix(".pbf.part")

    try:
        with requests.get(PBF_URL, stream=True, timeout=60) as response:
            response.raise_for_status()

            total = int(response.headers.get("content-length", 0))

            with (
                tmp.open("wb") as file,
                tqdm(
                    total=total or None,
                    unit="B",
                    unit_scale=True,
                    unit_divisor=1024,
                    desc="Downloading OSM",
                ) as progress,
            ):
                for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                    file.write(chunk)
                    progress.update(len(chunk))

            if total and tmp.stat().st_size != total:
                raise IOError("Incomplete PBF download.")

        tmp.replace(dest)

    finally:
        tmp.unlink(missing_ok=True)

    return dest
