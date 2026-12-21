"""Download an OSM extract, import it into PostGIS, and build query layers."""

import os
import subprocess
from pathlib import Path

from osmforge.download import download

PACKAGE_DIR = Path(__file__).resolve().parent
LUA_STYLE = PACKAGE_DIR / "osm2pgsql" / "osm.lua"
LAYERS_SQL = PACKAGE_DIR / "db" / "layers.sql"
RAW_TABLES = ("osm.osm_points", "osm.osm_lines", "osm.osm_polygons")


def _postgres_environment() -> dict[str, str]:
    environment = os.environ.copy()
    environment.setdefault("PGHOST", "localhost")
    environment.setdefault("PGPORT", "5432")
    environment.setdefault("PGDATABASE", "osm")
    environment.setdefault("PGUSER", "osm")
    environment.setdefault("PGPASSWORD", "osm")
    return environment


def _run(*command: str, environment: dict[str, str]) -> None:
    subprocess.run(command, check=True, env=environment)


def _raw_table_count(environment: dict[str, str]) -> int:
    tables = ", ".join(f"'{table}'" for table in RAW_TABLES)
    result = subprocess.run(
        [
            "psql",
            "--no-psqlrc",
            "--tuples-only",
            "--no-align",
            "--command",
            f"SELECT COUNT(*) FROM unnest(ARRAY[{tables}]) AS raw_tables(table_name) "
            "WHERE to_regclass(raw_tables.table_name) IS NOT NULL",
        ],
        check=True,
        env=environment,
        text=True,
        capture_output=True,
    )
    return int(result.stdout.strip())


def ingest() -> None:
    environment = _postgres_environment()
    raw_table_count = _raw_table_count(environment)

    if raw_table_count == 0:
        pbf_path = download()
        _run(
            "osm2pgsql",
            "--create",
            "--slim",
            "--output=flex",
            f"--style={LUA_STYLE}",
            "--schema=osm",
            "--database",
            environment["PGDATABASE"],
            str(pbf_path),
            environment=environment,
        )
    elif raw_table_count != len(RAW_TABLES):
        raise RuntimeError(
            f"Found {raw_table_count} of {len(RAW_TABLES)} raw OSM tables. "
            "The database import is incomplete; remove the database volume and try again."
        )

    _run(
        "psql",
        "--no-psqlrc",
        "--set",
        "ON_ERROR_STOP=1",
        "--file",
        str(LAYERS_SQL),
        environment=environment,
    )


if __name__ == "__main__":
    ingest()
