# OSMForge

A self-hosted OpenStreetMap stack that downloads regional OSM extracts, ingests
them into a local PostGIS database, and serves a GeoJSON API optimised for
spatial analysis — particularly **radio-frequency propagation modelling**.

Public OSM APIs (Overpass, Nominatim) have strict rate limits and aren't suited
to bulk or repeated spatial queries. OSMForge gives you unlimited local access
to the same data.

---

## Contents

- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Quick start](#quick-start)
- [Makefile reference](#makefile-reference)
- [API reference](#api-reference)
- [Python client](#python-client)
- [Data layers](#data-layers)

---

## Architecture

```
Geofabrik → setup job (download → osm2pgsql → SQL layers)
                       │
               PostGIS :5432
                       │
                 FastAPI :8000
                       │
                 osmforge.client
```

The `osm` schema holds raw data exactly as loaded by osm2pgsql.
The `app` schema holds pre-classified, indexed tables ready for querying.

---

## Prerequisites

Docker Compose v2 is the only prerequisite. The application image includes
`osm2pgsql` and the Python dependencies.

---

## Quick start

### Start the complete stack

```bash
docker compose up --build -d
```

On first startup Compose downloads the UK PBF extract from Geofabrik, imports
it into PostGIS, builds the classified query layers, and then starts FastAPI.
The first import can take a while. The database and downloaded extract are
preserved in Docker volumes when the stack is stopped.

### Query the API

```bash
curl "http://localhost:8000/propagation/bbox?min_lon=-1.35&min_lat=50.65&max_lon=-1.1&max_lat=50.78"
```

Stop the API and database containers with:

```bash
docker compose down
```

Remove the database and extract volumes as well (this deletes the downloaded
data and imported database):

```bash
docker compose down --volumes
```

---

## Makefile reference

| Command | Description |
|---|---|
| `make up` | Build and start the complete stack |
| `make down` | Stop containers (data volumes preserved) |
| `make logs` | Follow logs from the stack |
| `make rebuild` | Re-run setup and rebuild classified layers |
| `make rebuild-api` | Rebuild and restart the API |
| `make clean` | Stop containers and delete data volumes |
| `make help` | List all targets |

---

## API reference

The API runs at `http://localhost:8000`. Interactive docs at
`http://localhost:8000/docs`.

---

### `GET /health`

```
200 {"status": "ok"}
```

---

### `GET /propagation/bbox`

Return classified OSM features within a bounding box.

**Query parameters**

| Parameter | Type | Required | Description |
|---|---|---|---|
| `min_lon` | float | ✓ | West edge (WGS-84) |
| `min_lat` | float | ✓ | South edge |
| `max_lon` | float | ✓ | East edge |
| `max_lat` | float | ✓ | North edge |
| `layers` | string (repeat) | | Subset of layers (default: all) |
| `limit` | int | | Max features returned |

**Example**

```
GET /propagation/bbox?min_lon=-1.35&min_lat=50.65&max_lon=-1.1&max_lat=50.78&layers=buildings&layers=terrain
```

**Response** — GeoJSON FeatureCollection. Each feature's `properties`:

```json
{
  "osm_id": 123456,
  "name": "St Mary's Church",
  "layer": "buildings",
  "feature_class": "church",
  "height_m": 18.0,
  "levels": "3",
  "material": "stone"
}
```

---

### `POST /propagation/geometry`

Return classified OSM features intersecting an arbitrary polygon or
multipolygon. Useful when you already have a coverage or study-area polygon.

**Request body**

```json
{
  "geometry": {
    "type": "Polygon",
    "coordinates": [[[<lon>, <lat>], ...]]
  },
  "layers": ["buildings", "vegetation", "terrain"],
  "limit": 5000
}
```

| Field | Type | Required | Description |
|---|---|---|---|
| `geometry` | GeoJSON geometry | ✓ | Polygon or MultiPolygon, WGS-84 |
| `layers` | array of strings | | Subset of layers (default: all) |
| `limit` | int | | Max features returned |

---

### `GET /features/bbox`

Return **raw** OSM features (all tags) within a bounding box. Useful for
exploration; use `/propagation/bbox` for modelling workflows.

**Query parameters** — same bbox params as above, plus optional `limit`.

---

## Python client

Install the package then import the client:

```python
from osmforge.client import OSMClient

client = OSMClient()  # default: http://localhost:8000
# or: OSMClient("http://my-server:8000")
```

All methods return a `geopandas.GeoDataFrame` (CRS EPSG:4326).

---

### `client.propagation_bbox`

```python
gdf = client.propagation_bbox(
    min_lon=-1.35,
    min_lat=50.65,
    max_lon=-1.1,
    max_lat=50.78,
)
```

Filter to specific layers:

```python
gdf = client.propagation_bbox(
    min_lon=-1.35, min_lat=50.65,
    max_lon=-1.1,  max_lat=50.78,
    layers=["buildings", "terrain"],
    limit=10000,
)
```

---

### `client.propagation_geometry`

Accepts a GeoJSON dict **or** a Shapely geometry:

```python
from shapely.geometry import Polygon

area = Polygon([
    (-1.35, 50.65), (-1.1, 50.65),
    (-1.1, 50.78),  (-1.35, 50.78),
    (-1.35, 50.65),
])

gdf = client.propagation_geometry(area)

# with options
gdf = client.propagation_geometry(
    area,
    layers=["buildings", "vegetation", "terrain"],
    limit=50000,
)
```

---

### `client.features_bbox`

```python
gdf = client.features_bbox(
    min_lon=-1.35,
    min_lat=50.65,
    max_lon=-1.1,
    max_lat=50.78,
)
# gdf.columns → geometry, osm_id, name, source_layer, tags
```

---

## Data layers

| Layer | Source OSM tags | Key properties |
|---|---|---|
| `buildings` | `building=*` | `building_type`, `height_m`, `levels`, `material` |
| `roads` | `highway=*`, `railway=*` | `transport_class` (major / secondary / local / rail / …) |
| `water` | `natural=water`, `waterway=*`, `landuse=reservoir` | `water_class` |
| `vegetation` | `landuse=forest`, `natural=wood/scrub/heath/grassland`, `leisure=park` | `vegetation_class` |
| `landuse` | `landuse=*` | `landuse_class` (residential / industrial / agricultural / …) |
| `structures` | `man_made=mast/tower`, `power=tower/line`, bridges, embankments | `structure_class` |
| `terrain` | `natural=cliff/ridge/coastline/peak/saddle`, barriers, chimneys | `terrain_class`, `height_m` |

### Height estimation

`height_m` on buildings is derived from OSM tags in order of preference:

1. `height=*` (metres, if numeric)
2. `building:levels=*` × 3 m per floor
3. `NULL` if neither is tagged

### Terrain classes

| `terrain_class` | Geometry | Propagation relevance |
|---|---|---|
| `cliff` | line | Hard diffraction edge |
| `ridge` | line | Diffraction / shadowing |
| `coastline` | line | Land/sea boundary — sea has near-zero attenuation |
| `barrier_wall` | line | Urban canyon obstruction |
| `embankment` / `cutting` | line | Signal blocking |
| `peak` / `saddle` | point | Elevation proxy |
| `chimney` / `storage_tank` | point | Tall point obstacles |
| `communications_tower` | point | Co-channel interference sources |
