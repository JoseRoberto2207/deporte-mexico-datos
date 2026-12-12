# ¿Cuánto deporte se practica en México? — Observatorio MOPRADEF 2013–2025

Tablero y análisis reproducible sobre la práctica deportiva y el ejercicio físico en México, construido con **datos abiertos y verificables de INEGI** (Módulo de Práctica Deportiva y Ejercicio Físico, MOPRADEF).

**[Ver el tablero](https://joseroberto2207.github.io/deporte-mexico-datos/)** · **[Ver el análisis (notebook)](https://joseroberto2207.github.io/deporte-mexico-datos/analisis.html)** · **[Descargar indicadores (CSV)](docs/data/indicadores.csv)**

![Vista del tablero](docs/img/tablero.png)

## ¿Para quién es?

- **Asociaciones y federaciones deportivas, ligas, clubes y gobiernos locales** que necesitan una referencia confiable del nivel de actividad física para justificar programas, buscar financiamiento o definir a qué población dirigirse.
- **Cualquier persona** que quiera verificar las cifras: cada número enlaza a su fuente oficial y el código las recalcula desde cero.

## Hallazgos principales

| | |
|---|---|
| **Estancamiento** | ~4 de cada 10 adultos urbanos practican deporte o ejercicio en su tiempo libre; la cifra no ha cambiado de forma significativa en una década (43.8% en 2013 → 41.1% en 2024; 44.5% en 2025 con la nueva metodología). |
| **Mejor calidad entre quienes practican** | La proporción de activos con nivel suficiente (criterio OMS) subió de 49% (2013) a 64% (2024). Aun así, solo ~1 de cada 4 adultos urbanos es activo *y* alcanza el nivel suficiente. |
| **Brecha de género** | Hombres 46.0% vs. mujeres 36.8% (2024). En 2025, entre adolescentes de 12 a 19 años: 61.5% vs. 42.9%. |
| **Escolaridad** | Con educación superior, 49.3% es activo; con básica o menos, 34.2% (2024). En el modelo logístico es el factor más asociado (OR ≈ 2.3). |
| **Barreras** | La falta de tiempo explica la mitad de los abandonos (52.1%). En 2025, 25.5% de las mujeres inactivas cita labores domésticas o de cuidados (vs. 6.7% de los hombres). |
| **Espacio público** | ~61% de quienes practican lo hace en parques, calles, campos o plazas. |

## Fuentes

| Fuente | Uso | Enlace |
|---|---|---|
| INEGI, MOPRADEF 2013–2025, microdatos (datos abiertos) | Indicadores 2013–2024 | [inegi.org.mx/programas/mopradef](https://www.inegi.org.mx/programas/mopradef/) |
| INEGI, MOPRADEF, tabulados básicos 2016, 2019, 2024, 2025 | Validación y cifras 2025 | ídem |

Cada archivo descargado queda registrado con URL, fecha y huella SHA-256 en [`data/raw/manifest.json`](data/raw/manifest.json). Términos de uso de INEGI: [inegi.org.mx/inegi/terminos.html](https://www.inegi.org.mx/inegi/terminos.html).

## Metodología

1. **Descarga reproducible** (`src/download.py`): 13 conjuntos de microdatos y 4 tabulados oficiales.
2. **Armonización** (`src/clean_mopradef.py`): un esquema común por persona entre 2013 y 2025 (nombres de columnas, catálogos de razones, lugares y motivos, escolaridad en 3 niveles). Para 2014, que tuvo 4 levantamientos, se usa noviembre como el resto de los años.
3. **Indicadores con su precisión** (`src/indicators.py`): proporciones ponderadas con factores de expansión e intervalos de confianza al 90% (como INEGI) por linealización de Taylor con estratos y UPM. Los microdatos 2013–2019 no publican variables de diseño; su error se aproxima con el efecto de diseño promedio 2020–2024 (para 2019 da 1.35 pp vs. 1.42 pp oficial).
4. **Definición de suficiencia (OMS):** la semana pasada practicó ≥3 días y acumuló ≥150 min de intensidad moderada o ≥75 min vigorosa. La regla reproduce la variable oficial `ACTFIS` de INEGI en el **100%** de los registros 2013–2024.
5. **Validación automática** (`tests/`): las estimaciones propias coinciden con los tabulados de INEGI (2016, 2019, 2024) con diferencia < 0.01 pp y la población total coincide a la persona.
6. **Análisis** (`notebooks/analisis_mopradef.ipynb`): tendencias, contrastes de brechas con IC y un modelo logístico ponderado (2020–2024) con errores robustos por conglomerado.

### Limitaciones (léelas antes de citar)

- **Cobertura 2013–2024:** agregado urbano de 32 ciudades de 100 mil y más habitantes, población de 18 años y más. **No hay representatividad por estado** ni rural.
- **2025 cambió el diseño:** cuestionario renovado, cobertura nacional, población de 12 años y más y levantamiento en junio (antes, noviembre). INEGI publica un agregado urbano 18+ comparable, pero la comparación con años previos es indicativa.
- **2025 se presenta con cifras de los tabulados oficiales.** Con los microdatos públicos 2025 los totales de población coinciden con los tabulados, pero el porcentaje de población activa no (51.5% vs. 44.5% oficial en el agregado urbano 18+); no se encontró en la documentación pública la regla que explique la diferencia. Por transparencia, el tablero no usa estimaciones propias para 2025.
- Antes de 2025, las preguntas sobre instalaciones públicas solo se hicieron a la población activa.
- La práctica es autodeclarada.
- Las estimaciones con microdatos son propias y no constituyen cifras oficiales de INEGI.

## Reproducir

```bash
pip install -r requirements.txt
make data        # descarga de INEGI + armonización + indicadores
make dashboard   # exporta docs/data/
make test        # valida contra tabulados oficiales
make notebook    # ejecuta el análisis y genera docs/analisis.html
make serve       # tablero en http://localhost:8000
```

## Estructura

```
src/            descarga, limpieza, indicadores, cifras oficiales 2025, exportación
data/processed/ microdatos armonizados e indicadores (CSV)
docs/           tablero (GitHub Pages): index.html, app.js, styles.css, data/, analisis.html
notebooks/      análisis estadístico
tests/          validación contra INEGI
```

## Publicar el tablero

En GitHub: **Settings → Pages → Source: Deploy from a branch → `main`**, con carpeta `/docs` (recomendado) o `/ (root)`: ambas funcionan, porque `index.html` y `analisis.html` en la raíz redirigen a `docs/`. El tablero no tiene dependencias externas: funciona sin conexión a CDNs y puede proyectarse o imprimirse.

## Próximos pasos

- Contexto de salud con ENSANUT (INSP): actividad física en niñas, niños y adolescentes, sobrepeso y obesidad.
- Infraestructura deportiva por municipio con DENUE (INEGI).
- Comparativo internacional con indicadores de la OMS.

---
Proyecto de ciencia de datos de código abierto. Datos: INEGI.
