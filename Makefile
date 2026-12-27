instalar_dependencias:
	@echo "Instalando dependencias con uv (lee pyproject.toml y uv.lock)..."
	uv sync

run_test:
	@echo "Ejecutando test..."
	uv run pytest -v --cov=src --cov-report=html

run_linter_ruf:
	uv run ruff check .
	uv run ruff format --check .
	uv run actionlint

corregir_linter:
	uv run ruff check --fix . && uv run ruff format .
	uv run ruff check .

pre_commit:
	uvx pre-commit run --all-files

# Version de Python de la imagen Docker. Uso: make docker_test PYTHON_VERSION=3.13
PYTHON_VERSION ?= 3.12

docker_test:
	docker build -f Dockerfile.test --build-arg PYTHON_VERSION=$(PYTHON_VERSION) -t app-estadisticas-tests .
	docker run --rm app-estadisticas-tests

static_check:
	uv run mypy src/ --strict --explicit-package-bases

# Borrador del CHANGELOG.md: los commits desde la ultima version, en pantalla (el archivo se escribe a mano).
# Uso, en la rama release/vX.Y.Z: make changelog VERSION=X.Y.Z
changelog:
	uvx git-cliff@2.14.2 --unreleased --tag v$(VERSION)

# API local sola, con la documentacion en /docs (US-236). Usa la base real de ~/.statspro/.
api:
	cd src && uv run python -m infraestructura.api.servidor

# Front (US-237): los mismos chequeos que el job "web" del CI. La primera vez: cd web && npm ci
web_check:
	cd web && npm run lint && npm run tipos && npm test && npm run build

# Tests E2E (US-238): un navegador contra la API real y el front compilado, con una base temporal
web_e2e:
	cd web && npm run build && npm run e2e

# API y front juntos, con recarga al guardar. Usa la base real de ~/.statspro/.
web:
	cd src && uv run python -m infraestructura.api.desarrollo

# Despues de tocar un endpoint o un DTO: el contrato de la API (web/openapi.json) y los tipos del front
tipos_api:
	cd src && uv run python -m infraestructura.api.exportar_esquema
	cd web && npm run tipos:api

# "web" tambien es una carpeta: sin esto, make cree que ya esta hecho
.PHONY: web
