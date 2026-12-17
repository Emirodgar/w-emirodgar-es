#!/usr/bin/env python3
"""Atlas España: superficie por municipio y capas del mapa nacional (límites del IGN vía Opendatasoft georef-spain).

Salida:
  atlas/data/superficie.json   {"fuente", "actualizado", "mun": {"37274": 39.34, ...}}   km², calculada sobre el límite SIN simplificar
  atlas/data/geo.json          trazados SVG ya proyectados de comunidades, provincias y municipios (mapa nacional)
  atlas/data/geo-prov/NN.json  trazados SVG de los municipios de una provincia, con más detalle (fichas)

La superficie se calcula con el área esférica (radio medio terrestre) del polígono oficial. Difiere en décimas de
punto de la cifra registral del IGN, que es elipsoidal; para la densidad es suficiente y se indica en la metodología.
Canarias se dibuja en un recuadro abajo a la izquierda, como es habitual.

Uso (raíz del repo): python3 scripts/atlas/build_geo_atlas.py      (anual, o si cambia el mapa municipal)
"""
import json, math, time, urllib.parse, urllib.request
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
OUT = RAIZ / "atlas/data"
API = "https://public.opendatasoft.com/api/explore/v2.1/catalog/datasets/%s/exports/geojson?"
R = 6371008.8
PROVS = ["%02d" % i for i in range(1, 53)]
CANARIAS = {"35", "38"}

# Proyección: equirectangular con corrección por coseno a 40º N. Península y Baleares en su sitio;
# Canarias desplazada a un recuadro bajo Andalucía occidental.
K = math.cos(math.radians(40))
W, H = 1000, 700
LON0, LAT0, ESC = -13.6, 44.0, 1000 / ((4.6 + 13.6) * K)  # de -13,6º a 4,6º de longitud ocupan el ancho
C_DX, C_DY = 5.0, 7.2                                       # desplazamiento de Canarias (grados)
NAC = 10                                                    # el mapa nacional se guarda en décimas de píxel

def proy(lon, lat, can):
    if can: lon, lat = lon + C_DX, lat + C_DY
    return ((lon - LON0) * K * ESC, (LAT0 - lat) * ESC)

def fetch(ds, where, select):
    q = urllib.parse.urlencode({"where": where, "select": select, "limit": -1})
    for i in range(5):
        try:
            req = urllib.request.Request(API % ds + q, headers={"User-Agent": "EmirodgarBot/1.0"})
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)["features"]
        except Exception as e:
            print("reintento", ds, where, e); time.sleep(4 * (i + 1))
    raise SystemExit("fallo " + ds + " " + where)

def s1(v): return v[0] if isinstance(v, list) else v

def polys(g):
    if not g: return []
    return g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]] if g["type"] == "Polygon" else []

def ring_area(r):
    # Área esférica de un anillo (lon, lat en grados), m²
    s = 0.0
    for i in range(len(r) - 1):
        l1, p1 = map(math.radians, r[i][:2]); l2, p2 = map(math.radians, r[i + 1][:2])
        s += (l2 - l1) * (2 + math.sin(p1) + math.sin(p2))
    return abs(s) * R * R / 2

def area_km2(g):
    t = 0.0
    for p in polys(g):
        if not p: continue
        t += ring_area(p[0]) - sum(ring_area(h) for h in p[1:])
    return t / 1e6

def dp(pts, eps):
    # Douglas-Peucker iterativo (los anillos sin simplificar pueden ser muy largos)
    n = len(pts)
    if n < 3: return pts
    keep = [False] * n; keep[0] = keep[-1] = True
    st = [(0, n - 1)]
    while st:
        a, b = st.pop()
        ax, ay = pts[a]; bx, by = pts[b]; dx, dy = bx - ax, by - ay; L = math.hypot(dx, dy)
        m, idx = 0.0, -1
        for k in range(a + 1, b):
            px, py = pts[k]
            d = abs(dy * px - dx * py + bx * ay - by * ax) / L if L > 1e-12 else math.hypot(px - ax, py - ay)
            if d > m: m, idx = d, k
        if idx >= 0 and m > eps:
            keep[idx] = True; st.append((a, idx)); st.append((idx, b))
    return [p for p, k in zip(pts, keep) if k]

def path(g, can, eps, minarea, esc=1.0, ox=0.0, oy=0.0):
    """Trazado SVG con coordenadas enteras (décimas de píxel si esc>1) y comandos relativos."""
    out = []
    for p in polys(g):
        for j, r in enumerate(p):
            pts = [proy(x, y, can) for x, y in (q[:2] for q in r)]
            pts = [((x - ox) * esc, (y - oy) * esc) for x, y in pts]
            s = dp(pts, eps)
            if len(s) < 4: s = dp(pts, eps / 6)
            # descarta islotes y huecos minúsculos
            if len(s) < 4: continue
            a = abs(sum(s[i][0] * s[i + 1][1] - s[i + 1][0] * s[i][1] for i in range(len(s) - 1))) / 2
            if a < minarea and not (j == 0 and not out): continue
            ip = [(round(x), round(y)) for x, y in s]
            seg = ["M%d %d" % ip[0]]; px, py = ip[0]; rel = []
            for x, y in ip[1:-1]:
                if (x, y) == (px, py): continue
                rel.append("%d %d" % (x - px, y - py)); px, py = x, y
            if len(rel) < 2: continue
            out.append(seg[0] + "l" + " ".join(rel) + "z")
    return "".join(out).replace(" -", "-")

def main():
    OUT.mkdir(parents=True, exist_ok=True); (OUT / "geo-prov").mkdir(exist_ok=True)
    sup, mun_d, mun_meta = {}, {}, {}
    for pc in PROVS:
        can = pc in CANARIAS
        feats = fetch("georef-spain-municipio", 'prov_code="%s"' % pc, "mun_code,mun_name,acom_code,geo_shape")
        # Escala local para la ficha provincial: el municipio más grande de la provincia cabe en 600 px de ancho
        xy = [proy(x, y, can) for f in feats for p in polys(f["geometry"]) for x, y in (q[:2] for q in p[0])]
        x0, x1 = min(a for a, _ in xy), max(a for a, _ in xy); y0, y1 = min(b for _, b in xy), max(b for _, b in xy)
        e = 600 / max(x1 - x0, (y1 - y0) * 600 / 640)
        loc = {}
        for f in feats:
            c = str(s1(f["properties"]["mun_code"])); g = f["geometry"]
            sup[c] = round(area_km2(g), 2)
            mun_d[c] = path(g, can, 4, 30, NAC)
            loc[c] = path(g, can, 0.6, 0.6, e, x0, y0)
            mun_meta[c] = str(s1(f["properties"]["acom_code"]))
        vb = "0 0 %d %d" % (math.ceil((x1 - x0) * e), math.ceil((y1 - y0) * e))
        (OUT / "geo-prov" / (pc + ".json")).write_text(json.dumps({"viewBox": vb, "mun": loc}, separators=(",", ":")), encoding="utf8")
        print(pc, len(feats), "municipios", flush=True)
    provs = {str(s1(f["properties"]["prov_code"])): path(f["geometry"], str(s1(f["properties"]["prov_code"])) in CANARIAS, 3, 60, NAC)
             for f in fetch("georef-spain-provincia", "prov_code is not null", "prov_code,geo_shape")}
    ccaa = {}
    for f in fetch("georef-spain-comunidad-autonoma", "acom_code is not null", "acom_code,geo_shape"):
        c = str(s1(f["properties"]["acom_code"]))
        ccaa[c] = path(f["geometry"], c == "05", 3, 60, NAC)
    # Marco del recuadro de Canarias
    xa, ya = proy(-18.3, 29.5, True); xb, yb = proy(-13.3, 27.5, True)
    geo = {"viewBox": "0 0 %d %d" % (W * NAC, H * NAC),
           "canarias": [round(v * NAC) for v in (xa - 8, ya - 8, xb - xa + 16, yb - ya + 16)],
           "ccaa": ccaa, "prov": provs, "mun": mun_d, "mun_ccaa": mun_meta}
    (OUT / "geo.json").write_text(json.dumps(geo, separators=(",", ":")), encoding="utf8")
    (OUT / "superficie.json").write_text(json.dumps({
        "fuente": "IGN, límites municipales (georef-spain, Opendatasoft, CC BY 4.0). Superficie esférica calculada por Atlas España",
        "actualizado": date.today().isoformat(), "mun": sup}, separators=(",", ":"), ensure_ascii=False), encoding="utf8")
    print(len(sup), "municipios ·", round((OUT / "geo.json").stat().st_size / 1e6, 2), "MB geo.json")

main()
