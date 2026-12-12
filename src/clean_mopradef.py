"""Armoniza los microdatos de MOPRADEF 2013–2025 en un solo esquema por persona.

Entrada : data/raw/mopradef_<año>_csv.zip  (ver src/download.py)
Salida  : data/processed/mopradef_armonizado.csv

Decisiones metodológicas (documentadas también en el README):
* 2014 se levantó trimestralmente; para la serie anual se usa noviembre, igual que el resto de años.
* 2013–2023 se levantó en noviembre como módulo de la ENCO; 2024 en oct–nov con muestra propia;
  2025 en junio, con población de 12+ años y cobertura nacional (muestra urbana + complemento).
  La serie comparable es: agregado urbano de 32 ciudades, población de 18+ años.
* 2025: los microdatos públicos reproducen los totales de población de los tabulados, pero no el % de
  población activa (51.5% vs 44.5% oficial en el agregado urbano 18+). Por ello el tablero usa los tabulados
  oficiales para 2025 (src/official_2025.py) y la serie con microdatos llega a 2024.
* Nivel suficiente (criterio OMS que usa INEGI): actividad ≥3 días la semana pasada y
  ≥150 min/semana de intensidad moderada o ≥75 min/semana vigorosa. Para 2013–2024 se usa la variable
  oficial ACTFIS; para 2025 (que no la incluye) se calcula con la misma regla, que reproduce ACTFIS
  en el 100% de los casos 2013–2024 (ver tests/test_pipeline.py).
"""
from __future__ import annotations

import io
import pathlib
import zipfile

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed" / "mopradef_armonizado.csv"

# --- Catálogos armonizados -------------------------------------------------
RAZON_PRE = {1: "Falta de instalaciones u horarios", 2: "Cansancio por trabajo/estudio/hogar",
             3: "Problemas de salud o edad", 4: "Inseguridad en la colonia", 5: "Falta de tiempo",
             6: "Falta de dinero", 7: "Pereza o desgano", 8: "Otro", 9: "No sabe"}
RAZON_2025 = {1: RAZON_PRE[1], 2: RAZON_PRE[2], 3: RAZON_PRE[2], 4: RAZON_PRE[3], 5: RAZON_PRE[4],
              6: RAZON_PRE[5], 7: RAZON_PRE[5], 8: RAZON_PRE[6], 9: RAZON_PRE[7], 10: "Otro", 99: "No sabe"}
LUGAR_PRE = {1: "Lugares públicos (parque, calle, campo)", 2: "Instalaciones privadas (club, gimnasio)",
             3: "Donde estudia", 4: "Donde trabaja", 5: "En casa", 6: "Casa de amigos o familiares", 8: "Otro"}
LUGAR_2025 = {**{k: v for k, v in LUGAR_PRE.items() if k != 8}, 7: "Otro"}
MOTIVO_PRE = {1: "Diversión", 2: "Verse mejor", 3: "Relajarse / estrés", 4: "Salud", 8: "Otro"}
MOTIVO_2025 = {1: "Diversión", 2: "Verse mejor", 3: "Relajarse / estrés", 4: "Salud", 5: "Otro"}
INFLUENCIA = {1: "Padres", 2: "Otros familiares", 3: "Amistades", 4: "Maestros / instructores",
              5: "Figuras públicas", 6: "Personal médico", 7: "Nadie (iniciativa propia)", 8: "Otro"}
CONDICION_INST = {1: "Buenas", 2: "Regulares", 3: "Malas", 9: "No sabe"}
INSTALACIONES = {1: "Sí", 2: "No", 9: "No sabe"}
NECESITA_PRE = {1: "Tiempo libre", 2: "Condición física", 3: "Instalaciones cercanas", 4: "Gusto por el deporte",
                8: "Otro", 9: "No sabe"}
NECESITA_2025 = {1: "Tiempo libre", 2: "Condición física", 3: "Instalaciones cercanas", 4: "Gusto por el deporte",
                 5: "Otro", 9: "No sabe"}
SUF = {11: "Suficiente", 12: "Insuficiente", 13: "No declarado"}


def escolaridad_pre(nivel: pd.Series) -> pd.Series:
    """Catálogo 2013–2024: 0 ninguno … 3 secundaria, 4 prepa, 5 normal, 6 técnica, 7 profesional, 8–9 posgrado."""
    return pd.cut(nivel, [-1, 3, 6, 9], labels=["Básica o menos", "Media superior", "Superior"]).astype(object)


def escolaridad_2025(niv: pd.Series) -> pd.Series:
    """Catálogo 2025: 0–3 hasta secundaria, 4–7 normal/técnica/prepa, 8–11 licenciatura y posgrado."""
    return pd.cut(niv, [-1, 3, 7, 11], labels=["Básica o menos", "Media superior", "Superior"]).astype(object)


def grupo_edad(edad: pd.Series) -> pd.Series:
    return pd.cut(edad, [11, 17, 29, 44, 59, 200],
                  labels=["12 a 17", "18 a 29", "30 a 44", "45 a 59", "60 y más"]).astype(object)


def suficiencia_regla(dias: pd.Series, minutos_sem: pd.Series, intensidad: pd.Series,
                      edad: pd.Series | None = None) -> pd.Series:
    """Regla OMS/INEGI. intensidad: 1 moderada, 2 vigorosa. Devuelve 11 (suficiente) / 12 (insuficiente).

    18+: ≥3 días y ≥150 min moderada o ≥75 min vigorosa. 12–17 (solo 2025): ≥180 / ≥90 min.
    """
    umbral = np.where(intensidad == 2, 75, 150)
    if edad is not None:
        umbral = np.where(edad < 18, umbral * 1.2, umbral)
    ok = (dias >= 3) & (minutos_sem >= umbral)
    return pd.Series(np.where(ok, 11, 12), index=dias.index)


def _read_zip_csv(zpath: pathlib.Path, match: str) -> pd.DataFrame:
    with zipfile.ZipFile(zpath) as z:
        name = next(n for n in z.namelist() if match in n and n.endswith(".csv") and "conjunto_de_datos/" in n)
        raw = z.read(name)
    for enc in ("utf-8", "latin1"):
        try:
            df = pd.read_csv(io.BytesIO(raw), dtype=str, encoding=enc, low_memory=False)
            break
        except UnicodeDecodeError:
            continue
    df.columns = df.columns.str.strip().str.lower()
    return df


def _num(df: pd.DataFrame, cols) -> pd.DataFrame:
    for c in cols:
        if c in df:
            df[c] = pd.to_numeric(df[c].astype(str).str.strip(), errors="coerce")
    return df


def load_pre2025(year: int) -> pd.DataFrame:
    match = f"mopradef_{year}_11" if year in (2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023) \
        else f"mopradef_{year}"
    df = _read_zip_csv(RAW / f"mopradef_{year}_csv.zip", match)
    df = df.rename(columns={"fac_mod": "factor", "cond_act": "cond_activ"})
    df = _num(df, ["sexo", "edad", "nivel", "p1", "p2", "p3", "p4", "p6", "p8", "p9", "p10", "p11", "p13",
                   "p14", "p16", "p17", "actfis", "tipracsem", "factor", "upm_dis", "est_dis", "cd"])
    dias = (8 - df["p8"]).where(df["p8"].between(1, 8))
    out = pd.DataFrame({
        "anio": year,
        "mes_levantamiento": "Oct–Nov" if year == 2024 else "Noviembre",
        "urbano32": True,
        "ciudad": df["cd"],
        "sexo": df["sexo"].map({1: "Hombre", 2: "Mujer"}),
        "edad": df["edad"],
        "escolaridad": escolaridad_pre(df["nivel"].where(df["nivel"] <= 9)),
        "activo": df["p1"] == 1,
        "practico_antes": df["p2"].map({1: True, 2: False}),
        "razon_abandono": df["p3"].map(RAZON_PRE),
        "razon_nunca": df["p4"].map(RAZON_PRE),
        "necesita": df["p6"].map(NECESITA_PRE),
        "dias_semana": dias,
        "minutos_semana": df["tipracsem"],
        "intensidad": df["p10"].map({1: "Moderada", 2: "Vigorosa"}),
        "lugar": df["p11"].map(LUGAR_PRE),
        "motivo": df["p13"].map(MOTIVO_PRE),
        "influencia": df["p14"].map(INFLUENCIA),
        "instalaciones_colonia": df["p16"].map(INSTALACIONES),
        "condicion_instalaciones": df["p17"].map(CONDICION_INST),
        "suficiencia": df["actfis"].map(SUF),
        "suficiencia_regla": None,
        "factor": df["factor"],
        "upm": df.get("upm_dis"),
        "estrato": df.get("est_dis"),
    })
    # Regla OMS recalculada (para validar que reproduce la variable oficial)
    act = out["activo"] & (df["p8"] < 8)
    regla = suficiencia_regla(dias, df["tipracsem"], df["p10"]).map(SUF)
    out["suficiencia_regla"] = np.where(act, regla, np.where(out["activo"], "No declarado", None))
    return out


def load_2025() -> pd.DataFrame:
    df = _read_zip_csv(RAW / "mopradef_2025_csv.zip", "tmopradef_mopradef_2025")
    df = _num(df, ["sexo", "edad", "niv", "p1", "p2", "p3", "p4", "p6", "p7", "p8", "p9", "p10", "p11", "p13",
                   "p18", "p19", "fac_ele", "upm_dis", "est_dis", "id_area", "p14", "p15", "p16", "p17"])
    dias = (8 - df["p7"]).where(df["p7"].between(1, 8))
    minutos = dias * df["p8"].fillna(0)
    activo = df["p1"] == 1
    suf = suficiencia_regla(dias, minutos, df["p9"], df["edad"]).map(SUF)
    suf = pd.Series(np.where(activo & (dias > 0), suf, np.where(activo, "No declarado", None)), index=df.index)
    # Actividad física en tiempo comprometido (trabajo, escuela, hogar): nuevo en 2025
    dias_c = (8 - df["p15"]).where(df["p15"].between(1, 8))
    out = pd.DataFrame({
        "anio": 2025,
        "mes_levantamiento": "Junio",
        "urbano32": df["id_area"] == 1,
        "ciudad": np.nan,
        "sexo": df["sexo"].map({1: "Hombre", 2: "Mujer"}),
        "edad": df["edad"].where(df["edad"] <= 97),
        "escolaridad": escolaridad_2025(df["niv"].where(df["niv"] <= 11)),
        "activo": activo,
        "practico_antes": df["p2"].map({1: True, 2: False}),
        "razon_abandono": df["p3"].map(RAZON_2025),
        "razon_nunca": df["p4"].map(RAZON_2025),
        "necesita": df["p6"].map(NECESITA_2025),
        "dias_semana": dias,
        "minutos_semana": minutos.where(activo),
        "intensidad": df["p9"].map({1: "Moderada", 2: "Vigorosa"}),
        "lugar": df["p11"].map(LUGAR_2025),
        "motivo": df["p13"].map(MOTIVO_2025),
        "influencia": df["p10"].map(INFLUENCIA),
        "instalaciones_colonia": df["p18"].map(INSTALACIONES),
        "condicion_instalaciones": df["p19"].map(CONDICION_INST),
        "suficiencia": suf,
        "suficiencia_regla": suf,
        "activo_comprometido": df["p14"] == 1,
        "dias_comprometido": dias_c,
        "factor": df["fac_ele"],
        "upm": df["upm_dis"],
        "estrato": df["est_dis"],
    })
    return out


def build() -> pd.DataFrame:
    frames = [load_pre2025(y) for y in range(2013, 2025)] + [load_2025()]
    df = pd.concat(frames, ignore_index=True)
    df["grupo_edad"] = grupo_edad(df["edad"])
    df["inactivo_tipo"] = np.where(df["activo"], None,
                                   np.where(df["practico_antes"] == True, "Alguna vez practicó", "Nunca ha practicado"))  # noqa: E712
    return df


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df = build()
    df.to_csv(OUT, index=False)
    print(df.groupby("anio").agg(n=("factor", "size"), poblacion=("factor", "sum")).to_string())
    print(f"OK → {OUT}")


if __name__ == "__main__":
    main()
