#!/usr/bin/env python3
"""Atalaya: precisión de las encuestas frente al resultado del 29N y desviación del CIS.

Lee atalaya/data/resultados-29n.json (resultado), atalaya/data/encuestas.json (archivo de encuestas) y atalaya/data/cis.json,
y escribe atalaya/data/precision_29n.json. No modifica ninguna encuesta: solo calcula. Vuelve a ejecutarlo cuando el resultado
pase de provisional a oficial (el JSON de resultado es lo único que cambia).
Criterio: error medio absoluto (puntos de voto) en PP, PSOE, Vox, Sumar y Podemos; compiten las encuestas que traen los cinco.
Uso (raíz del repo): python3 scripts/atalaya/precision_29n.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
D = RAIZ / "atalaya/data"
BASE = ["PP", "PSOE", "VOX", "SUMAR", "PODEMOS"]
# nombre de la candidatura en el barómetro del CIS -> clave del resultado
CIS_MAPA = [("psoe", "PSOE"), ("pp", "PP"), ("vox", "VOX"), ("frente amplio", "SUMAR"), ("sumar", "SUMAR"), ("eh-bildu", "BILDU"), ("eh bildu", "BILDU"),
            ("compromis", "COMPROMIS"), ("acab", "SALF"), ("adelante", "ADELANTE"), ("bng", "BNG"), ("junts", "JUNTS"), ("podemos", "PODEMOS"),
            ("eaj", "PNV"), ("erc", "ERC")]


def clave_cis(nombre):
    n = nombre.lower().replace("í", "i").replace("é", "e")
    if n.startswith("erc-podemos"): return None   # candidatura mixta del CIS: no comparable con una sola fila del resultado
    if n.startswith("aram") or n.startswith("upc") or n.startswith("cc-") or n.startswith("democracia") or n.startswith("otros"): return None
    for k, v in CIS_MAPA:
        if k in n: return v
    return None


def main():
    res = json.loads((D / "resultados-29n.json").read_text(encoding="utf8"))
    pct = {k: v["pct"] for k, v in res["congreso"].items()}
    enc = json.loads((D / "encuestas.json").read_text(encoding="utf8"))["encuestas"]
    filas = []
    for e in enc:
        if e.get("archivada"): continue
        v = e["voto"]
        k = [p for p in BASE if v.get(p) is not None]
        if not k: continue
        dev = {p: round(v[p] - pct[p], 2) for p in k}
        filas.append({"empresa": e["empresa"], "fecha": e["fecha"], "tipo": e["tipo"], "muestra": e["muestra"], "partidos": len(k),
                      "completa": len(k) == len(BASE), "error_medio": round(sum(abs(x) for x in dev.values()) / len(k), 2),
                      "error_max": round(max(abs(x) for x in dev.values()), 2), "desviacion": dev})
    comp = [f for f in filas if f["completa"]]
    mejor = min(comp, key=lambda f: (f["error_medio"], f["fecha"]))
    # última encuesta de cada empresa (por fecha) y su error
    ult = {}
    for f in sorted(filas, key=lambda f: f["fecha"]):
        ult[f["empresa"]] = f
    por_empresa = sorted(ult.values(), key=lambda f: (not f["completa"], f["error_medio"]))
    # CIS: cada encuesta del archivo y el barómetro de noviembre con todos los partidos
    cis_enc = sorted([f for f in filas if f["empresa"].strip().lower().startswith("cis")], key=lambda f: f["fecha"], reverse=True)
    cis = json.loads((D / "cis.json").read_text(encoding="utf8"))["barometros"]
    ultimo = [b for b in cis if b.get("estimacion")][-1]
    detalle = []
    for e in ultimo["estimacion"]:
        c = clave_cis(e["partido"])
        if c and c in pct:
            detalle.append({"partido": e["partido"], "clave": c, "cis": e["estimacion"], "resultado": pct[c], "desviacion": round(e["estimacion"] - pct[c], 2)})
    out = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), "resultado_estado": res["estado"], "escrutado_pct": res["escrutado_pct"],
           "criterio": "error medio absoluto en PP, PSOE, Vox, Sumar y Podemos (puntos de voto); desviación = encuesta − resultado",
           "resultado_pct": {p: pct[p] for p in BASE},
           "mejor": mejor, "ranking_ultima_por_empresa": por_empresa, "ranking_todas": sorted(comp, key=lambda f: f["error_medio"])[:15],
           "cis": {"encuestas": cis_enc, "barometro": ultimo["mes"], "detalle_barometro": detalle,
                   "nota": "Frente Amplio se compara con Sumar/Frente Amplio. La fila «ERC-Podemos» del CIS se omite: es una candidatura mixta no comparable con una sola fila del resultado."}}
    (D / "precision_29n.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
    print("Mejor encuesta:", mejor["empresa"], mejor["fecha"], mejor["error_medio"])
    print("CIS (última):", cis_enc[0]["fecha"], cis_enc[0]["error_medio"], cis_enc[0]["desviacion"])


if __name__ == "__main__":
    main()
