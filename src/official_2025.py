"""Extrae cifras oficiales de los tabulados MOPRADEF 2025 de INEGI (xlsx) a formato largo.

¿Por qué? En 2025 INEGI cambió cuestionario, población objetivo (12+ años), cobertura (nacional)
y mes de levantamiento (junio). Con los microdatos públicos 2025 los totales de población coinciden
con los tabulados, pero el porcentaje de población activa no (ver README, "Limitaciones").
Para no difundir cifras distintas a las oficiales, 2025 se toma directamente de los tabulados.
"""
from __future__ import annotations

import io
import pathlib
import zipfile

import openpyxl
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
ZIP = ROOT / "data" / "raw" / "tabulados_mopradef_2025_xlsx.zip"
OUT = ROOT / "data" / "processed" / "oficial_2025.csv"
FUENTE = "INEGI, MOPRADEF 2025, tabulados básicos"
URL = "https://www.inegi.org.mx/programas/mopradef/"
NAC = "Nacional, 12+"
URB = "Urbano 32 ciudades, 18+"
SECTIONS = {"Sexo", "Grupos de edad", "Nivel de escolaridad", "Condición de habla indígena",
            "Condición de actividad económica"}
SECTION_NAME = {"Sexo": "Sexo", "Grupos de edad": "Grupo de edad", "Nivel de escolaridad": "Escolaridad"}


def _book(member_suffix: str) -> openpyxl.Workbook:
    with zipfile.ZipFile(ZIP) as z:
        name = next(n for n in z.namelist() if n.endswith(member_suffix))
        return openpyxl.load_workbook(io.BytesIO(z.read(name)), data_only=True)


def _clean(label) -> str:
    s = str(label).strip().replace("\n", " ")
    while s and s[-1].isdigit():  # quita llamadas de nota: "Educación superior6"
        s = s[:-1]
    return " ".join(s.split())


def _num(v):
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace("*", ""))
    except ValueError:
        return None


def data_rows(ws, start=12):
    """Devuelve (sección, etiqueta, valores) de filas con datos; maneja encabezados de sección."""
    section = "Total"
    for r in ws.iter_rows(min_row=start, values_only=True):
        vals = [x for x in r if x is not None]
        if not vals:
            continue
        label = _clean(vals[0])
        if label.startswith(("1 ", "2 ", "Nota", "Fuente", "*", "No aplica")):
            break
        if len(vals) == 1:
            if label in SECTIONS:
                section = label
            continue
        if label in ("Estados Unidos Mexicanos",) or label.startswith("Agregado urbano"):
            section = "Total"
        yield section, label, vals[1:]


def rows_from(ws, indicador, universo, cats: dict[str, int], sections=("Total", "Sexo", "Grupos de edad",
                                                                         "Nivel de escolaridad"),
              sex_blocks=False):
    """cats: nombre de categoría -> índice (dentro de vals) del valor relativo."""
    out = []
    block = "Total"
    for section, label, vals in data_rows(ws):
        if sex_blocks:  # tablas con bloques Total / Mujeres / Hombres y edades dentro
            if label in ("Estados Unidos Mexicanos", "Mujeres", "Hombres") or label.startswith("Agregado"):
                block = "Total" if label not in ("Mujeres", "Hombres") else label
                desag, grupo = ("Total", "Total") if block == "Total" else ("Sexo", block)
            elif block == "Total":
                desag, grupo = "Grupo de edad", label
            else:
                desag, grupo = f"Grupo de edad · {block}", label
        else:
            if label in ("Mujeres", "Hombres") and section == "Total":
                section = "Sexo"  # cuadros sin encabezado de sección
            if section not in sections or label == "No especificado":
                continue
            desag = "Total" if section == "Total" else SECTION_NAME.get(section, section)
            grupo = "Total" if section == "Total" else label
        if label == "No especificado":
            continue
        for cat, idx in cats.items():
            v = _num(vals[idx]) if idx < len(vals) else None
            if v is None:
                continue
            out.append({"anio": 2025, "universo": universo, "indicador": indicador, "desagregacion": desag,
                        "grupo": grupo, "categoria": cat, "valor": v, "personas": _num(vals[idx - 1]),
                        "universo_personas": _num(vals[0])})
    return out


def build() -> pd.DataFrame:
    nac = _book("Nacional/01EST_MOPRADEF_2025_NSE.xlsx")
    rows = []
    rows += rows_from(nac["Cuadro 2"], "Activos físicamente", NAC, {"Sí": 2}, sex_blocks=True)
    rows += rows_from(nac["Cuadro 1"], "Activos físicamente", NAC, {"Sí": 2}, sections=("Nivel de escolaridad",))
    suf = {"Suficiente": 2, "Insuficiente": 4, "No declarado": 6}
    rows += rows_from(nac["Cuadro 6"], "Nivel de suficiencia (activos)", NAC, suf)
    rows += rows_from(nac["Cuadro 9"], "Motivo principal (activos)", NAC,
                      {"Diversión": 2, "Verse mejor": 4, "Relajarse / estrés": 6, "Salud": 8, "Otro": 10},
                      sections=("Total", "Sexo"), sex_blocks=False)
    rows += rows_from(nac["Cuadro 11"], "Razón principal de inactividad (inactivos)", NAC,
                      {"Falta de instalaciones o inseguridad": 2, "Cansancio o falta de tiempo por trabajo/estudio": 4,
                       "Cansancio o falta de tiempo por labores domésticas o de cuidados": 6,
                       "Problemas de salud o edad": 8, "Otra razón (dinero, desgano, otro)": 10, "No sabe": 12})
    rows += rows_from(nac["Cuadro 17"], "Activos en tiempo libre o comprometido", NAC, {"Sí": 2})
    rows += rows_from(nac["Cuadro 19"], "Condición de las instalaciones públicas", NAC,
                      {"Buenas": 2, "Regulares": 4, "Malas": 6, "No sabe": 8}, sex_blocks=True)
    # Lugar de práctica (cuadro 7): solo absolutos por lugar → porcentaje sobre activos
    for section, label, vals in data_rows(nac["Cuadro 7"]):
        if label == "Estados Unidos Mexicanos":
            total = vals[0]
        elif label.startswith("En "):
            rows.append({"anio": 2025, "universo": NAC, "indicador": "Lugar de práctica (activos)",
                         "desagregacion": "Total", "grupo": "Total", "categoria": label,
                         "valor": 100 * vals[0] / total, "personas": vals[0], "universo_personas": total})
        elif label == "Mujeres":
            break
    # Comparación urbana histórica (18+, 32 ciudades): cuadro 3 de tabulados "HIS"
    his = _book("01EST_MOPRADEF_2025_HIS.xlsx")
    for section, label, vals in data_rows(his["Cuadro 3"]):
        grupo = {"Agregado urbano de 32 áreas de 100 mil y más habitantes": "Total"}.get(label, label)
        if grupo not in ("Total", "Mujeres", "Hombres"):
            continue
        desag = "Total" if grupo == "Total" else "Sexo"
        pop = vals[0]
        act = vals[1]
        for ind, val in [("Activos físicamente", act),
                         ("Nivel suficiente (% de los activos)", vals[2]),
                         ("Activos con nivel suficiente (% de la población)", act * vals[2] / 100)]:
            rows.append({"anio": 2025, "universo": URB, "indicador": ind, "desagregacion": desag, "grupo": grupo,
                         "categoria": "Sí", "valor": val, "universo_personas": pop})
    df = pd.DataFrame(rows)
    df["se_metodo"] = "tabulado oficial INEGI"
    df["fuente"] = FUENTE
    df["url_fuente"] = URL
    return df


def main() -> None:
    df = build()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    print(df.groupby(["universo", "indicador"]).size().to_string())
    print(f"{len(df)} filas → {OUT}")


if __name__ == "__main__":
    main()
