"""Valida que las estimaciones propias reproducen las cifras publicadas por INEGI.

Valores de referencia: tabulados básicos MOPRADEF (cuadro 3, agregado urbano de 32 ciudades, 18+ años),
descargados por src/download.py. Ejecutar `make data` antes de `pytest`.
"""
import pathlib

import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
IND = pd.read_csv(ROOT / "data" / "processed" / "indicadores.csv")
MICRO = pd.read_csv(ROOT / "data" / "processed" / "mopradef_armonizado.csv", low_memory=False)
OFI = pd.read_csv(ROOT / "data" / "processed" / "oficial_2025.csv")
URB = "Urbano 32 ciudades, 18+"

# (año, población 18+, % activos, % suficiente entre activos, % inactivos que alguna vez practicaron)
OFICIALES = [
    (2016, 36629312, 41.8498633, 46.06927367, 75.8622056),
    (2019, 38787660, 42.12945818, 54.84471573, 72.13166841),
    (2024, 42658682, 41.06486225, 64.16200410, 67.83034438),
]


def _get(anio, indicador, categoria="Sí", desag="Total"):
    r = IND[(IND.anio == anio) & (IND.universo == URB) & (IND.indicador == indicador)
            & (IND.desagregacion == desag) & (IND.categoria == categoria)]
    assert len(r) == 1, (anio, indicador, categoria)
    return r.iloc[0]


@pytest.mark.parametrize("anio,pob,act,suf,alguna", OFICIALES)
def test_reproduce_tabulados_inegi(anio, pob, act, suf, alguna):
    r = _get(anio, "Activos físicamente")
    assert r.universo_personas == pytest.approx(pob, abs=1)
    assert r.valor == pytest.approx(act, abs=0.01)
    assert _get(anio, "Nivel de suficiencia (activos)", "Suficiente").valor == pytest.approx(suf, abs=0.01)
    assert _get(anio, "Antecedente de práctica (inactivos)", "Alguna vez practicó").valor == \
        pytest.approx(alguna, abs=0.01)


def test_regla_oms_reproduce_variable_oficial():
    """La regla (≥3 días y ≥150 min moderada / ≥75 vigorosa) coincide con ACTFIS de INEGI 2013–2024."""
    pre = MICRO[MICRO.anio < 2025]
    assert (pre.suficiencia.fillna("-") == pre.suficiencia_regla.fillna("-")).all()


def test_error_estandar_razonable_2019():
    """SE oficial 2019 de % activos = 1.42 pp; nuestra aproximación debe estar dentro de ±25%."""
    assert _get(2019, "Activos físicamente").se == pytest.approx(1.42096, rel=0.25)


def test_serie_completa():
    anios = set(IND[IND.indicador == "Activos físicamente"].anio)
    assert anios == set(range(2013, 2025))


def test_oficial_2025():
    def v(universo, indicador, grupo="Total", cat="Sí"):
        r = OFI[(OFI.universo == universo) & (OFI.indicador == indicador) & (OFI.grupo == grupo)
                & (OFI.categoria == cat)]
        return r.iloc[0].valor
    assert v(URB, "Activos físicamente") == pytest.approx(44.4988896551)
    assert v("Nacional, 12+", "Activos físicamente") == pytest.approx(41.7020499502)
    assert v("Nacional, 12+", "Activos físicamente", "Mujeres") == pytest.approx(37.3925567372)
    assert v("Nacional, 12+", "Nivel de suficiencia (activos)", cat="Suficiente") == pytest.approx(57.916110456)
    assert v("Nacional, 12+", "Activos en tiempo libre o comprometido") == pytest.approx(59.2387046622)


def test_porcentajes_suman_100():
    binarios = {"Activos físicamente", "Activos con nivel suficiente (% de la población)",
                "Nivel suficiente (% de los activos)"}
    for (anio, ind, desag, grupo), g in IND.groupby(["anio", "indicador", "desagregacion", "grupo"]):
        if ind in binarios or ind.startswith("Minutos"):
            continue
        assert g.valor.sum() == pytest.approx(100, abs=0.1), (anio, ind, grupo)
