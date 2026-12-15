"""¿A dónde van mis impuestos?: extrae del Observatorio del gasto público el reparto que usa la calculadora.

Lee gasto-publico-espana/data.json (lo genera build_gasto.py) y escribe a-donde-van-mis-impuestos/data.json
con el último año COFOG del gasto consolidado de todas las administraciones (S13): funciones, subfunciones,
gasto e ingresos totales, déficit y población. Así la calculadora no descarga los 200 KB del panel completo.

Uso (desde la raíz del repo, después de build_gasto.py):
  python scripts/gasto_publico/impuestos.py
"""
import json
import os
import sys

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ENTRADA = os.path.join(RAIZ, "gasto-publico-espana", "data.json")
SALIDA = os.path.join(RAIZ, "a-donde-van-mis-impuestos", "data.json")


def main():
    with open(ENTRADA, encoding="utf-8") as f:
        d = json.load(f)
    s13 = d["cofog"]["S13"]
    nombres = d["nombres"]
    anio = max(s13["TOTAL"], key=int)
    total = s13["TOTAL"][anio]

    funciones = []
    for cod, nombre in nombres["funciones"].items():
        subs = []
        for scod, snombre in nombres["subfunciones"].items():
            # GF0108 (transferencias entre administraciones) es 0 en el consolidado: no aporta nada
            if scod.startswith(cod) and scod in s13 and scod != "GF0108":
                v = s13[scod].get(anio) or 0
                if v > 0:
                    subs.append({"id": scod, "nombre": snombre, "mio": v})
        subs.sort(key=lambda x: -x["mio"])
        funciones.append({"id": cod, "nombre": nombre, "mio": s13[cod][anio], "sub": subs})
    funciones.sort(key=lambda x: -x["mio"])

    suma = sum(f["mio"] for f in funciones)
    assert abs(suma - total) / total < 0.01, f"funciones {suma} != total {total}"

    ag = d["agregados"]["S13"]
    salida = {
        "generado": d["generado"],
        "anio": int(anio),
        "total_mio": total,
        "ingresos_mio": ag["TR"].get(anio),
        "gasto_mio": ag["TE"].get(anio),
        "deficit_mio": ag["B9"].get(anio),
        "poblacion_miles": d["macro"]["poblacion_miles"].get(anio),
        "funciones": funciones,
        "fuentes": [f for f in d["fuentes"] if f["id"] in ("gov_10a_exp", "gov_10a_main", "nama_10")],
    }
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    if os.path.exists(SALIDA):
        with open(SALIDA, encoding="utf-8") as f:
            viejo = json.load(f)
        if {k: v for k, v in viejo.items() if k != "generado"} == {k: v for k, v in salida.items() if k != "generado"}:
            print(f"Sin cambios · año {anio}")
            return 0
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, separators=(",", ":"))
    print(f"OK {SALIDA} · año {anio} · {os.path.getsize(SALIDA) // 1024} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
