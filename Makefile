COMPOSE := docker compose

.PHONY: up down logs rebuild rebuild-api clean help

## Build and start PostGIS, load the UK extract, and start the API
up:
	$(COMPOSE) up --build -d

## Stop and remove the API, setup, and database containers (preserves data)
down:
	$(COMPOSE) down

## Follow logs from the complete stack
logs:
	$(COMPOSE) logs -f

## Rerun setup to rebuild the classified layers and start the API
rebuild:
	$(COMPOSE) up --build -d --force-recreate setup api

## Rebuild and restart the API service
rebuild-api:
	$(COMPOSE) up --build -d api

## Stop the stack and delete its persistent database and extract volumes
clean:
	$(COMPOSE) down --volumes

## Show available targets
help:
	@grep -E '^##' Makefile | sed 's/## //'
