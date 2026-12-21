from pathlib import Path
from unittest.mock import patch

import pytest

from osmforge import ingest


@patch("osmforge.ingest._run")
@patch("osmforge.ingest._raw_table_count", return_value=0)
@patch("osmforge.ingest.download", return_value=Path("/data/raw/extract.osm.pbf"))
def test_ingest_imports_pbf_and_builds_layers(download, table_count, run):
    ingest.ingest()

    assert run.call_count == 2
    assert run.call_args_list[0].args[0] == "osm2pgsql"
    assert run.call_args_list[0].args[-1] == "/data/raw/extract.osm.pbf"
    assert run.call_args_list[1].args[0] == "psql"
    assert run.call_args_list[1].args[-1] == str(ingest.LAYERS_SQL)


@patch("osmforge.ingest._run")
@patch("osmforge.ingest._raw_table_count", return_value=3)
@patch("osmforge.ingest.download", return_value=Path("/data/raw/extract.osm.pbf"))
def test_ingest_reuses_existing_raw_tables(download, table_count, run):
    ingest.ingest()

    run.assert_called_once()
    assert run.call_args.args[0] == "psql"
    download.assert_not_called()


@patch("osmforge.ingest._run")
@patch("osmforge.ingest._raw_table_count", return_value=1)
@patch("osmforge.ingest.download", return_value=Path("/data/raw/extract.osm.pbf"))
def test_ingest_rejects_partial_raw_import(download, table_count, run):
    with pytest.raises(RuntimeError, match="database import is incomplete"):
        ingest.ingest()

    run.assert_not_called()
