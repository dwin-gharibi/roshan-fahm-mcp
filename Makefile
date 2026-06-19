.PHONY: install dev lint fmt test smoke inspect diagrams build run run-http docker-build docker-run clean

VENV ?= .venv
PY := $(VENV)/bin/python
PIP := $(VENV)/bin/pip
IMAGE ?= roshan-fahm-mcp:latest

$(VENV):
	python3 -m venv $(VENV)

install: $(VENV)
	$(PIP) install -e .

dev: $(VENV)
	$(PIP) install -e ".[dev]"
	$(PIP) install diagrams cairosvg build

lint:
	$(VENV)/bin/ruff check src tests

fmt:
	$(VENV)/bin/ruff check --fix src tests
	$(VENV)/bin/ruff format src tests

test:
	$(PY) -m pytest -q

smoke:
	$(PY) scripts/smoke_test.py

inspect:
	$(PY) examples/inspect_server.py

build: $(VENV)
	$(PIP) install --quiet build
	$(PY) -m build

run:
	$(PY) -m roshan_fahm_mcp

run-http:
	$(PY) -m roshan_fahm_mcp --transport streamable-http --host 0.0.0.0 --port 8000

docker-build:
	docker build -t $(IMAGE) .

docker-run:
	docker run --rm -p 8000:8000 \
		-e ROSHAN_FAHM_USERNAME=$$FAHM_USERNAME \
		-e ROSHAN_FAHM_PASSWORD=$$FAHM_PASSWORD \
		$(IMAGE)
