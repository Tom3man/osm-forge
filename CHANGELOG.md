# Changelog

All notable changes to this project will be documented in this file.

The format is based on Keep a Changelog, and this project follows Semantic Versioning.

## [2.0.0] - 2026-12-21

### Added

- Added a Docker Compose setup pipeline that downloads the UK PBF extract, imports it into PostGIS with osm2pgsql, builds classified layers, and starts the FastAPI service.
- Added persistent Docker volumes for the downloaded extract and database.

### Fixed

- Added Uvicorn to the runtime dependencies so the API container can start.
- Made the API health endpoint verify its database connection.
- Made setup skip an existing raw import and rebuild the classified layers on subsequent runs.

### Changed

- Updated Makefile targets and quick-start documentation for the Compose-based workflow.
- Updated MkDocs navigation to reference the available documentation pages.
- Replaced the sample private-network IP in the client documentation with a hostname.
