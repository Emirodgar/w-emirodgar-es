#!/usr/bin/env python3
"""Brújula · Empleo público: resume los microdatos del Registro Central de Personal (RCP).

Lee los ZIP de «Microdatos/Agrupaciones» de la Estadística del Personal al Servicio de las AAPP
(enero de cada año, 2020-2026) y escribe scripts/brujula/funcionarios/rcp_microdatos.json con los
efectivos por administración y área, por tipo de personal y por subárea.

  - 2020-2022: la tabla dinámica «Ejemplo 1» del Excel (el TXT plano de esos años viene incompleto).
  - 2023 en adelante: el Excel plano (TIPO_ADMINISTRACION, SUBTIPO_ADMINISTRACION, AREA, ...).

Los ZIP se descargan de https://digital.gob.es/funcion-publica/dgfp/registro-central-personal/boletin
Uso: python scripts/brujula/funcionarios/extraer_microdatos.py <carpeta con 2020.zip ... 2026.zip>
"""
import collections
import io
import json
import sys
import zipfile
from pathlib import Path

import openpyxl

AQUI = Path(__file__).resolve().parent


def excel(z):
    nombre = [n for n in z.namelist() if n.lower().endswith(".xlsx") and "otal" in n][0]
    return openpyxl.load_workbook(io.BytesIO(z.read(nombre)), read_only=True)


def pivote(wb):
    """Tabla dinámica 'Ejemplo 1': filas «administración» seguidas de sus áreas, con el total en la última columna."""
    areas, tipo, cur = collections.Counter(), {}, None
    for r in wb["Ejemplo 1"].iter_rows(values_only=True):
        r = [v for v in r if v is not None]
        if len(r) < 2 or not isinstance(r[-1], (int, float)) or not isinstance(r[0], str):
            continue
        k = r[0].strip().upper()
        if k.startswith("SECTOR PUBLICO"):
            cur = k
        elif k != "TOTAL GENERAL":
            areas[(cur, "", k)] += int(r[-1])
    return areas, tipo, {}


def plano(wb):
    it = wb.worksheets[0].iter_rows(values_only=True)
    h = list(next(it))
    areas, tipo, sub = collections.Counter(), collections.Counter(), collections.Counter()
    for r in it:
        d = dict(zip(h, r))
        if not d.get("TIPO_ADMINISTRACION") or not isinstance(d.get("Suma de Num_NIF"), (int, float)):
            continue
        n = int(d["Suma de Num_NIF"])
        k = (d["TIPO_ADMINISTRACION"].upper(), d["SUBTIPO_ADMINISTRACION"].upper(), d["AREA"].upper())
        areas[k] += n
        tipo[d["SUBTIPO_PERSONAL"]] += n
        sub[k[2] + " | " + d["SUBAREA"]] += n
    return areas, dict(tipo), dict(sub)


def main(carpeta):
    out = {}
    for anio in range(2020, 2100):
        f = Path(carpeta) / f"{anio}.zip"
        if not f.exists():
            continue
        wb = excel(zipfile.ZipFile(f))
        areas, tipo, sub = pivote(wb) if anio <= 2022 else plano(wb)
        out[str(anio)] = {"areas": [[*k, v] for k, v in sorted(areas.items())], "tipo_personal": tipo, "subareas": sub,
                          "total": sum(areas.values())}
        print(anio, out[str(anio)]["total"])
    (AQUI / "rcp_microdatos.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")


if __name__ == "__main__":
    main(sys.argv[1])
