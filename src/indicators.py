"""Indicadores ponderados de MOPRADEF con errores estándar e intervalos de confianza al 90% (como INEGI).

Varianza: linealización de Taylor para un estimador de razón, con estratos y UPM (diseño muestral).
Los microdatos 2013–2019 no publican estrato ni UPM; para esos años el error estándar se aproxima
como el de muestreo con pesos (cada persona como UPM) multiplicado por el efecto de diseño (deff)
promedio observado en 2020–2024 para el mismo indicador. Esto se marca en la columna `se_metodo`.
"""
from __future__ import annotations

import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
Z90 = 1.6448536269514722

FUENTE = "INEGI, Módulo de Práctica Deportiva y Ejercicio Físico (MOPRADEF), microdatos"
URL = "https://www.inegi.org.mx/programas/mopradef/"


def ratio_se(y: np.ndarray, x: np.ndarray, w: np.ndarray, strata, psu) -> tuple[float, float]:
    """Estimación R = Σwy/Σwx y su error estándar por linealización (con reemplazo en UPM)."""
    X = np.sum(w * x)
    R = np.sum(w * y) / X
    z = w * (y - R * x) / X
    d = pd.DataFrame({"h": strata, "u": psu, "z": z}).groupby(["h", "u"], sort=False)["z"].sum().reset_index()
    var = 0.0
    for _, g in d.groupby("h", sort=False):
        n = len(g)
        if n > 1:
            var += n / (n - 1) * np.sum((g["z"] - g["z"].mean()) ** 2)
    return R, float(np.sqrt(var))


def estimate(df: pd.DataFrame, universe: pd.Series, success: pd.Series) -> dict:
    """Porcentaje de `success` dentro de `universe` (máscaras booleanas sobre df)."""
    sub = df[universe]
    n = len(sub)
    if n == 0:
        return {}
    y = success[universe].astype(float).to_numpy()
    w = sub["factor"].to_numpy(float)
    has_design = sub["upm"].notna().all()
    if has_design:
        R, se = ratio_se(y, np.ones(n), w, sub["estrato"].to_numpy(), sub["upm"].to_numpy())
        metodo = "diseño (estrato/UPM)"
    else:
        R, se = ratio_se(y, np.ones(n), w, np.zeros(n), np.arange(n))
        metodo = "aprox. (sin UPM)"
    _, se_srs = ratio_se(y, np.ones(n), w, np.zeros(n), np.arange(n))
    return {"valor": 100 * R, "se": 100 * se, "se_srs": 100 * se_srs, "n": n,
            "personas": float(np.sum(w * y)), "universo_personas": float(np.sum(w)), "se_metodo": metodo}


def _rows(df, base_mask, var, categories, indicador, universo, anio, desag="Total", desag_val="Total"):
    out = []
    for cat in categories:
        r = estimate(df, base_mask & df[var].notna(), df[var] == cat)
        if r:
            out.append({"anio": anio, "universo": universo, "indicador": indicador, "desagregacion": desag,
                        "grupo": desag_val, "categoria": str(cat), **r})
    return out


def compute(df: pd.DataFrame) -> pd.DataFrame:
    rows: list[dict] = []
    adult = df["edad"] >= 18
    for anio, g in df.groupby("anio"):
        g = g.copy()
        g["suficiente"] = g["suficiencia"] == "Suficiente"
        g["suficiente_total"] = g["activo"] & g["suficiente"]
        universes = {"Urbano 32 ciudades, 18+": g["urbano32"] & adult[g.index]}
        if anio == 2025:
            universes["Nacional, 12+"] = pd.Series(True, index=g.index)
        for uni, base in universes.items():
            breakdowns = [("Total", None), ("Sexo", "sexo"), ("Grupo de edad", "grupo_edad"),
                          ("Escolaridad", "escolaridad")]
            for desag, col in breakdowns:
                groups = [("Total", base)] if col is None else \
                    [(v, base & (g[col] == v)) for v in sorted(g.loc[base, col].dropna().unique())]
                for gval, m in groups:
                    for ind, uni_mask, succ in [
                        ("Activos físicamente", m, g["activo"]),
                        ("Activos con nivel suficiente (% de la población)", m, g["suficiente_total"]),
                        ("Nivel suficiente (% de los activos)", m & g["activo"], g["suficiente"]),
                    ]:
                        r = estimate(g, uni_mask, succ)
                        if r:
                            rows.append({"anio": anio, "universo": uni, "indicador": ind, "desagregacion": desag,
                                         "grupo": gval, "categoria": "Sí", **r})
            act, inact = base & g["activo"], base & ~g["activo"]
            for var, ind, mask in [
                ("suficiencia", "Nivel de suficiencia (activos)", act),
                ("lugar", "Lugar de práctica (activos)", act),
                ("motivo", "Motivo principal (activos)", act),
                ("influencia", "Principal influencia (activos)", act),
                ("intensidad", "Intensidad (activos)", act),
                ("inactivo_tipo", "Antecedente de práctica (inactivos)", inact),
                ("razon_abandono", "Razón de abandono (inactivos que alguna vez practicaron)", inact),
                ("razon_nunca", "Razón de no practicar (inactivos que nunca practicaron)", inact),
                ("necesita", "Qué necesitaría para practicar (inactivos)", inact),
                # 2013–2024: estas dos preguntas solo se hicieron a la población activa
                ("instalaciones_colonia", "Hay instalaciones públicas en la colonia (activos)", act),
                ("condicion_instalaciones", "Condición de las instalaciones públicas (activos)", act),
            ]:
                cats = sorted(g.loc[mask, var].dropna().unique())
                rows += _rows(g, mask, var, cats, ind, uni, anio)
                if var in ("razon_abandono", "razon_nunca", "motivo", "lugar"):
                    for sx in ("Mujer", "Hombre"):
                        rows += _rows(g, mask & (g["sexo"] == sx), var, cats, ind, uni, anio, "Sexo", sx)
            # Minutos promedio semanales entre activos que declararon práctica la semana pasada
            m = act & (g["minutos_semana"] > 0)
            if m.any():
                w = g.loc[m, "factor"]
                rows.append({"anio": anio, "universo": uni, "indicador": "Minutos por semana (promedio, activos)",
                             "desagregacion": "Total", "grupo": "Total", "categoria": "Minutos",
                             "valor": float(np.average(g.loc[m, "minutos_semana"], weights=w)), "n": int(m.sum()),
                             "se_metodo": "punto"})
            if anio == 2025:
                for desag, col in [("Total", None), ("Sexo", "sexo"), ("Grupo de edad", "grupo_edad")]:
                    groups = [("Total", base)] if col is None else \
                        [(v, base & (g[col] == v)) for v in sorted(g.loc[base, col].dropna().unique())]
                    for gval, mm in groups:
                        for ind, succ in [("Activos en trabajo, escuela u hogar", g["activo_comprometido"] == True),  # noqa: E712
                                          ("Activos en tiempo libre o comprometido",
                                           g["activo"] | (g["activo_comprometido"] == True))]:  # noqa: E712
                            r = estimate(g, mm, succ)
                            rows.append({"anio": anio, "universo": uni, "indicador": ind, "desagregacion": desag,
                                         "grupo": gval, "categoria": "Sí", **r})
    res = pd.DataFrame(rows)
    # Efecto de diseño promedio (años con UPM) para aproximar el SE en 2013–2019
    des = res[res["se_metodo"] == "diseño (estrato/UPM)"].copy()
    des["deff"] = (des["se"] / des["se_srs"]) ** 2
    deff = des.groupby(["indicador", "desagregacion"])["deff"].median()
    approx = res["se_metodo"] == "aprox. (sin UPM)"
    k = res.loc[approx].set_index(["indicador", "desagregacion"]).index.map(lambda i: deff.get(i, deff.median()))
    res.loc[approx, "se"] = res.loc[approx, "se_srs"] * np.sqrt(np.asarray(k, float))
    res["li90"] = (res["valor"] - Z90 * res["se"]).clip(lower=0)
    res["ls90"] = (res["valor"] + Z90 * res["se"]).clip(upper=100)
    res["cv"] = 100 * res["se"] / res["valor"].replace(0, np.nan)
    res["fuente"] = FUENTE
    res["url_fuente"] = URL
    return res.drop(columns=["se_srs"])


def main() -> None:
    df = pd.read_csv(PROC / "mopradef_armonizado.csv", low_memory=False)
    # 2025 se toma de los tabulados oficiales (ver src/official_2025.py)
    res = compute(df[df["anio"] < 2025])
    res.round(4).to_csv(PROC / "indicadores.csv", index=False)
    tot = res[(res.indicador == "Activos físicamente") & (res.desagregacion == "Total")]
    print(tot[["anio", "universo", "valor", "li90", "ls90", "n", "se_metodo"]].round(2).to_string(index=False))
    print(f"{len(res)} filas → {PROC / 'indicadores.csv'}")


if __name__ == "__main__":
    main()
