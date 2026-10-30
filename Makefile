# AI Supply Chain Risk Prediction — capstone demo (synthetic data; decision support only)
# All targets run locally; no Docker. See docs/TSD.md §15.

BACKEND  := backend
FRONTEND := frontend
UV       := cd $(BACKEND) && uv run
NPM      := cd $(FRONTEND) && npm

.PHONY: help setup migrate seed reset train run dev openapi types lint format format-check \
        typecheck test test-backend test-frontend test-postgres e2e build scan verify clean-data

help:
	@grep -E '^[a-z-]+:' Makefile | sed 's/:.*//' | tr '\n' ' '; echo

setup:            ## install locked dependencies
	cd $(BACKEND) && uv sync --locked
	$(NPM) ci

migrate:          ## apply database migrations
	$(UV) alembic upgrade head

seed: migrate     ## load synthetic seed only (no training)
	$(UV) python -m scripts.reset_demo --no-train

reset: migrate    ## full deterministic reset: seed + train + score + alerts
	$(UV) python -m scripts.reset_demo

train:            ## retrain and re-score on current data
	$(UV) python -m scripts.train

openapi:          ## regenerate the checked API contract
	cd $(BACKEND) && APP_ENV=test uv run python -m scripts.export_openapi > ../docs/openapi.json

types:            ## regenerate frontend API types from docs/openapi.json
	$(NPM) run types

build:            ## production frontend build
	$(NPM) run build

run: build        ## single-port demo at http://localhost:8000
	cd $(BACKEND) && APP_ENV=demo uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

dev:              ## backend :8000 (reload) + Vite :5173
	(cd $(BACKEND) && uv run uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload) & \
	(cd $(FRONTEND) && npm run dev); wait

format:
	$(UV) ruff format app scripts tests migrations/env.py

format-check:
	$(UV) ruff format --check app scripts tests migrations/env.py

lint:
	$(UV) ruff check app scripts tests
	$(NPM) run lint

typecheck:
	$(UV) mypy app
	$(NPM) run typecheck

test-backend:
	$(UV) pytest --cov=app --cov-report=term-missing:skip-covered --cov-fail-under=80

test-frontend:
	$(NPM) test

test-postgres:    ## backend suite against a local PostgreSQL (TEST_DATABASE_URL, default scrisk_test)
	cd $(BACKEND) && TEST_DATABASE_URL=$${TEST_DATABASE_URL:-postgresql+psycopg://$$USER@localhost:5432/scrisk_test} uv run --group postgres pytest -p no:cacheprovider

test: test-backend test-frontend

e2e: build        ## Playwright critical paths (starts its own server on :8765)
	$(NPM) run e2e

scan:             ## secrets, dependency and SAST checks
	$(UV) python -m scripts.scan_secrets
	cd $(BACKEND) && REQS=$$(mktemp) && uv export --locked --no-hashes --no-dev --format requirements-txt > $$REQS && uvx pip-audit -r $$REQS --strict; STATUS=$$?; rm -f $$REQS; exit $$STATUS
	$(NPM) audit --omit=dev --audit-level=high
	$(UV) ruff check app --select S

verify: format-check lint typecheck test build e2e scan   ## full regression gate (TSD §14)
	@echo "verify: all gates passed"

clean-data:       ## remove the local demo database and model artifacts
	rm -f $(BACKEND)/data/app.db
	rm -rf $(BACKEND)/artifacts
