"""Descarga reproducible de los datos abiertos de INEGI MOPRADEF.

Fuente oficial: https://www.inegi.org.mx/programas/mopradef/
Guarda cada archivo en data/raw/ y registra URL, fecha y SHA-256 en data/raw/manifest.json
para que cualquier persona pueda verificar que usa exactamente los mismos insumos.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
BASE = "https://www.inegi.org.mx/contenidos/programas/mopradef"
YEARS = range(2013, 2026)

SOURCES = {f"mopradef_{y}_csv.zip": f"{BASE}/datosabiertos/conjunto_de_datos_mopradef_{y}_csv.zip" for y in YEARS}
# Tabulados oficiales: se usan en tests/ para validar que nuestras estimaciones coinciden con INEGI
SOURCES["tabulados_mopradef_2025_xlsx.zip"] = f"{BASE}/tabulados/tabulados_mopradef_2025_xlsx.zip"
SOURCES["tabulados_mopradef_2024_xlsx.zip"] = f"{BASE}/tabulados/tabulados_mopradef_2024_xlsx.zip"
SOURCES["tabulados_mopradef_nov_2019.xlsx"] = f"{BASE}/tabulados/tabulados_mopradef_nov_2019.xlsx"
SOURCES["tabulados_mopradef_nov_2016.xlsx"] = f"{BASE}/tabulados/tabulados_mopradef_nov_2016.xlsx"


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    manifest_path = RAW / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    for name, url in SOURCES.items():
        dest = RAW / name
        if not dest.exists():
            print(f"Descargando {url}")
            req = urllib.request.Request(url, headers={"User-Agent": "deporte-mexico-datos/1.0"})
            with urllib.request.urlopen(req, timeout=120) as r, dest.open("wb") as f:
                f.write(r.read())
            manifest[name] = {"url": url, "descargado": dt.date.today().isoformat()}
        manifest.setdefault(name, {"url": url})["sha256"] = sha256(dest)
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))
    print(f"OK: {len(manifest)} archivos en {RAW}")


if __name__ == "__main__":
    main()
