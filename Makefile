.PHONY: install install-all lint fmt test corpus bench clean

CONFIG ?= configs/default.yaml

install:
	uv sync --group dev

install-all:
	uv sync --group dev --all-extras

lint:
	uv run ruff check src tests dags
	uv run ruff format --check src tests dags

fmt:
	uv run ruff format src tests dags
	uv run ruff check --fix src tests dags

test:
	uv run pytest

corpus:
	uv run gedbench corpus --config $(CONFIG)

bench:
	uv run gedbench bench --config $(CONFIG)

clean:
	rm -rf data/bronze data/silver data/gold data/quarantine
