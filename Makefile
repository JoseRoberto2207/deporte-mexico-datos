PY ?= python3

.PHONY: all data dashboard test notebook serve

all: data dashboard test

## Descarga insumos de INEGI, armoniza microdatos y calcula indicadores
data:
	$(PY) src/download.py
	$(PY) src/clean_mopradef.py
	$(PY) src/indicators.py
	$(PY) src/official_2025.py

## Exporta los datos del tablero (docs/data)
dashboard:
	$(PY) src/export_dashboard.py

## Valida contra los tabulados oficiales de INEGI
test:
	$(PY) -m pytest -q tests

## Ejecuta el notebook y lo publica como HTML en docs/
notebook:
	jupyter nbconvert --to notebook --execute --inplace notebooks/analisis_mopradef.ipynb
	jupyter nbconvert --to html notebooks/analisis_mopradef.ipynb --output-dir docs --output analisis

## Sirve el tablero en http://localhost:8000
serve:
	cd docs && $(PY) -m http.server 8000
