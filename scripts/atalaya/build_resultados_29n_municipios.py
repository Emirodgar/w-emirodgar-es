#!/usr/bin/env python3
"""Atalaya: resultados PROVISIONALES del 29N por municipio, desde el mapa de El Mundo (CARTO).

El gráfico municipal de El Mundo (elmundo.es/elmundo/2026/graficos/nov/29n/municipios/) carga un mapa público de CARTO cuya capa
«29N_MunicipiosDistritos_NocheElectoral_9923» trae, por municipio y distrito, los cuatro partidos más votados con su porcentaje
(sin votos absolutos). Es la noche electoral al 99,23 % escrutado. Este script lee esa capa en teselas GeoJSON y escribe
atalaya/data/resultados/congreso-2026-11/mun/{provincia}.json con el ganador y los cuatro primeros por código INE.

- Madrid, Barcelona, Valencia y Sevilla solo vienen por distritos (sin porcentaje del municipio entero): se omiten.
- Las filas «Sin datos» se omiten.
Cuando se importen los datos de Interior, build_interior.py debe sustituir estos ficheros.
Uso (raíz del repo): python3 scripts/atalaya/build_resultados_29n_municipios.py [carpeta_cache]
"""
import json, re, subprocess, sys, time, urllib.parse
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "atalaya/data/resultados/congreso-2026-11/mun"
API = "https://gcp-europe-west1.api.carto.com/v3"
MAPA = "b263a63f-cbf0-4c27-9c0e-0866bb17899e"
CAPA = "29N_MunicipiosDistritos_NocheElectoral_9923"
ESCRUTADO = 99.23
COLS = "code,mun_n,pro_n,par1_n,par1_i,par2_i,par3_i,par4_i"
TESELAS = [(6, x, y) for x in range(28, 33) for y in range(23, 28)]   # península, Baleares, Canarias, Ceuta y Melilla
# Siglas de El Mundo -> las mismas claves que circunscripciones.json (el panel las pasa por sg())
SIGLAS = {"FA": "SUMAR", "EH BILDU": "EH Bildu", "JUNTS": "JxCAT - JUNTS", "AA": "ADELANTE ANDALUCÍA", "PNV": "EAJ-PNV", "BNG": "B.N.G.",
          "CC": "CCa", "T EXISTE": "EXISTE", "COMPROMÍS": "COMPROMÍS"}


def get(url, dest=None):
    args = ["curl", "-s", "-m", "60", "-A", "Mozilla/5.0", "-w", "%{http_code}"] + (["-o", str(dest)] if dest else []) + [url]
    r = subprocess.run(args, capture_output=True)
    out = r.stdout.decode("utf8", "ignore")
    return (out[-3:], None if dest else out[:-3])


def descargar(cache):
    cache.mkdir(parents=True, exist_ok=True)
    cfg = cache / "mapa.json"
    if not cfg.exists():
        code, _ = get(f"{API}/maps/public/{MAPA}", cfg)
        if code != "200": sys.exit(f"No se pudo leer el mapa público ({code})")
    m = json.loads(cfg.read_text(encoding="utf8"))
    src = next(d["source"] for d in m["datasets"] if d["label"] == CAPA)
    q = urllib.parse.urlencode({"name": src, "columns": COLS, "spatialDataColumn": "geom", "spatialDataType": "geo",
                                "format": "tilejson", "tileResolution": "0.5", "access_token": m["token"]})
    code, body = get(f"{API}/maps/carto_dw/table?{q}")
    if code != "200": sys.exit(f"tilejson {code}: {body[:200]}")
    plantilla = json.loads(body)["tiles"][0].replace("formatTiles=binary", "formatTiles=geojson")
    for z, x, y in TESELAS:
        f = cache / f"{z}_{x}_{y}.json"
        if f.exists(): continue
        code, _ = get(plantilla.replace("{z}/{x}/{y}", f"{z}/{x}/{y}"), f)
        if code != "200": f.unlink(missing_ok=True)   # 204 = tesela vacía (mar)
        time.sleep(0.3)
    filas = {}
    for f in cache.glob("6_*.json"):
        for ft in json.loads(f.read_text(encoding="utf8")).get("features", []):
            filas[ft["properties"]["code"]] = ft["properties"]
    return filas


def pct(s):
    m = re.match(r"^\s*([\d.,]+)%\s+(.+?)\s*$", s or "")
    if not m: return None
    return [SIGLAS.get(m.group(2).upper(), m.group(2)), float(m.group(1).replace(",", "."))]


def main():
    cache = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "data-private/elmundo-29n-municipios"
    filas = descargar(cache)
    por_prov = defaultdict(dict)
    omitidos = {"sin_datos": 0, "distritos": 0}
    for code, p in filas.items():
        mm = re.match(r"^p(\d{2})m(\d{3})d(\d{2})$", code)
        if not mm: continue
        if mm.group(3) != "99": omitidos["distritos"] += 1; continue
        top = [t for t in (pct(p.get(f"par{i}_i")) for i in range(1, 5)) if t]
        if not top: omitidos["sin_datos"] += 1; continue
        top.sort(key=lambda t: -t[1])
        por_prov[mm.group(1)][mm.group(1) + mm.group(2)] = {"n": p["mun_n"], "top": top,
                                                            "margin": round(top[0][1] - (top[1][1] if len(top) > 1 else 0), 2)}
    SALIDA.mkdir(parents=True, exist_ok=True)
    for pc, mun in sorted(por_prov.items()):
        (SALIDA / f"{pc}.json").write_text(json.dumps({
            "eleccion": "congreso-2026-11", "provisional": True, "escrutado": ESCRUTADO,
            "aviso": "Provisional: mapa municipal de El Mundo (noche electoral, 99,23 % escrutado). Solo los cuatro partidos más votados, en porcentaje; sin votos absolutos. No es el dato oficial de Interior.",
            "fuente": "https://www.elmundo.es/elmundo/2026/graficos/nov/29n/municipios/index.html",
            "capturado": time.strftime("%Y-%m-%d"), "mun": dict(sorted(mun.items()))}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print("Municipios:", sum(len(v) for v in por_prov.values()), "| provincias:", len(por_prov), "| omitidos:", omitidos)


if __name__ == "__main__":
    main()
