# Download and import

The Compose stack downloads the UK extract from Geofabrik during first startup
and stores it in the `osm_data` Docker volume. It then imports the extract
with `osm2pgsql` and builds the classified tables in PostGIS before starting
the API.

```bash
docker compose up --build -d
```

The downloaded extract and database are retained when the stack is stopped:

```bash
docker compose down
```

To delete both volumes and trigger a fresh download and import next time:

```bash
docker compose down --volumes
```

The downloader can also be called from Python. It skips an existing extract
unless `force=True`:

```python
from osmforge.download import download

pbf_path = download()
print(pbf_path)
```
