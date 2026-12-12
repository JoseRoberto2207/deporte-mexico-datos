"""Une los indicadores (microdatos 2013–2024 + tabulados oficiales 2025) y los exporta para el tablero.

Salida: docs/data/indicadores.json (lo lee el tablero) y docs/data/indicadores.csv (descarga pública).
"""
from __future__ import annotations

import datetime as dt
import json
import pathlib

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
PROC = ROOT / "data" / "processed"
DOCS = ROOT / "docs" / "data"
COLS = ["anio", "universo", "indicador", "desagregacion", "grupo", "categoria", "valor", "li90", "ls90", "cv",
        "n", "personas", "universo_personas", "se_metodo", "fuente", "url_fuente"]


def main() -> None:
    micro = pd.read_csv(PROC / "indicadores.csv")
    ofi = pd.read_csv(PROC / "oficial_2025.csv")
    df = pd.concat([micro, ofi], ignore_index=True).reindex(columns=COLS)
    df = df.sort_values(["universo", "indicador", "desagregacion", "grupo", "anio", "categoria"])
    DOCS.mkdir(parents=True, exist_ok=True)
    df.round(2).to_csv(DOCS / "indicadores.csv", index=False)
    manifest = json.loads((ROOT / "data" / "raw" / "manifest.json").read_text())
    payload = {
        "generado": dt.date.today().isoformat(),
        "fuentes": [{"archivo": k, **v} for k, v in manifest.items()],
        "columnas": COLS[:14],
        "filas": df[COLS[:14]].round(2).astype(object).where(df[COLS[:14]].notna(), None).values.tolist(),
    }
    (DOCS / "indicadores.json").write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    print(f"{len(df)} filas → {DOCS}")


if __name__ == "__main__":
    main()
