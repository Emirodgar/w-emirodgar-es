#!/usr/bin/env python3
"""Brújula: prepara los datos del panel a partir de las fuentes ya mantenidas en el repositorio.

  - macrodata-espana/data.json  (INE, BCE, Eurostat...; lo actualiza la skill actualizar-macrodata-espana)
  - ibex35/data.json            (cierre diario vía Yahoo Finance; lo actualiza el workflow ibex35.yml)

Salida: brujula/data/macro.json, brujula/data/ibex.json y brujula/data/manifest.json.
Cada archivo lleva su fuente y su fecha de dato para que cualquier cifra sea trazable.
Uso (raíz del repo): python3 scripts/brujula/build_datos.py [--solo ibex]   (--solo ibex no toca los datos macro)
"""
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
OUT = RAIZ / "brujula/data"
OUT.mkdir(parents=True, exist_ok=True)


def J(p):
    return json.loads((RAIZ / p).read_text(encoding="utf8"))


def guardar(nombre, datos):
    (OUT / nombre).write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf8")


ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")

SLUG_IND = {"ipc": "inflacion-ipc", "prima": "prima-de-riesgo", "bce": "tipos-bce", "euribor": "euribor",
            "fed": "tipos-fed", "pib": "pib", "paro": "paro-epa"}


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-")


# ---- Macro ----
m = J("macrodata-espana/data.json")
inds = [{**i, "slug": SLUG_IND[i["id"]]} for i in m["indicators"]]
macro = {
    "actualizado": m["lastUpdated"],
    "resumen": m["resumenEjecutivo"],
    "indicadores": inds,
    "comparativa": m["comparativaZonaEuro"],
    "historico": m["historicalData"],
    "fuentes": m["sources"],
    "riesgoRecesion": m["sources"].get("riesgoRecesion"),
    "origen": "macrodata-espana/data.json",
}
SOLO_IBEX = sys.argv[1:] == ["--solo", "ibex"]
if not SOLO_IBEX:
    guardar("macro.json", macro)

# ---- IBEX 35 ----
b = J("ibex35/data.json")
empresas = []
for e in b["empresas"]:
    e = {k: v for k, v in e.items() if k not in ("dias", "semanas")}
    e["slug"] = slug(e["nombre"])
    empresas.append(e)
ibex = {
    "fechaDatos": b["fechaDatos"],
    "generado": b["generado"],
    "indice": b["indice"],
    "resumen": b["resumen"],
    "empresas": empresas,
    "fuente": "Yahoo Finance (cierre diario), indicadores calculados por Brújula",
    "origen": "ibex35/data.json",
}
guardar("ibex.json", ibex)

previo = J("brujula/data/manifest.json") if SOLO_IBEX else {}
guardar("manifest.json", {
    "macro": previo.get("macro") or {"fecha_dato": m["lastUpdated"], "generado": ahora},
    "ibex": {"fecha_dato": b["fechaDatos"], "generado": ahora},
})
print(f"macro: {len(macro['indicadores'])} indicadores · ibex: {len(empresas)} empresas · fecha IBEX {b['fechaDatos']}")
