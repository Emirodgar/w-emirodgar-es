#!/usr/bin/env python3
"""Atlas España: indicadores por comunidad, provincia y municipio, y fichas territoriales estáticas.

No descarga nada: transforma lo que ya generan otros scripts del repositorio.
  atalaya/data/padron.json        población por municipio (INE, padrón)          build_padron.py      (anual)
  atalaya/data/demografia.json    edad y renta por municipio (INE, Atlas renta)  build_demografia.py  (anual)
  atalaya/data/indice.json        nombres de municipios                          build_geo.py
  atalaya/data/resultados/        Congreso 2023 (Interior) y 29N (provisional)   build_resultados*.py
  atalaya/data/politicos_prov.json  quién gobierna                               build_politicos_prov.py (diaria)
  atlas/data/superficie.json      km² por municipio                              scripts/atlas/build_geo_atlas.py (anual)

Salida:
  atlas/data/atlas.json           datos del explorador, de las fichas y del comparador
  atlas/<slug>/index.html         62 fichas (10 comunidades con varias provincias + 52 provincias y ciudades autónomas)
  atlas/index.html                explorador (solo se rellenan los bloques entre marcadores <!-- atlas:... -->)
  atlas/sitemap.xml

Si falta un fichero de entrada, avisa y conserva los ficheros publicados.
Uso (raíz del repo): python3 scripts/atlas/build_atlas.py
"""
import json, re, sys
from datetime import date
from html import escape as E
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
AD = RAIZ / "atalaya/data"
OUT = RAIZ / "atlas"
BASE = "https://emirodgar.es"
HOY = date.today().isoformat()
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]

# ---------------------------------------------------------------- territorios (códigos INE)
PROV = {
    "01": ("Álava", "alava"), "02": ("Albacete", "albacete"), "03": ("Alicante", "alicante"), "04": ("Almería", "almeria"),
    "05": ("Ávila", "avila"), "06": ("Badajoz", "badajoz"), "07": ("Baleares", "baleares"), "08": ("Barcelona", "barcelona"),
    "09": ("Burgos", "burgos"), "10": ("Cáceres", "caceres"), "11": ("Cádiz", "cadiz"), "12": ("Castellón", "castellon"),
    "13": ("Ciudad Real", "ciudad-real"), "14": ("Córdoba", "cordoba"), "15": ("A Coruña", "a-coruna"), "16": ("Cuenca", "cuenca"),
    "17": ("Girona", "girona"), "18": ("Granada", "granada"), "19": ("Guadalajara", "guadalajara"), "20": ("Guipúzcoa", "guipuzcoa"),
    "21": ("Huelva", "huelva"), "22": ("Huesca", "huesca"), "23": ("Jaén", "jaen"), "24": ("León", "leon"), "25": ("Lleida", "lleida"),
    "26": ("La Rioja", "la-rioja"), "27": ("Lugo", "lugo"), "28": ("Madrid", "madrid"), "29": ("Málaga", "malaga"), "30": ("Murcia", "murcia"),
    "31": ("Navarra", "navarra"), "32": ("Ourense", "ourense"), "33": ("Asturias", "asturias"), "34": ("Palencia", "palencia"),
    "35": ("Las Palmas", "las-palmas"), "36": ("Pontevedra", "pontevedra"), "37": ("Salamanca", "salamanca"),
    "38": ("Santa Cruz de Tenerife", "santa-cruz-de-tenerife"), "39": ("Cantabria", "cantabria"), "40": ("Segovia", "segovia"),
    "41": ("Sevilla", "sevilla"), "42": ("Soria", "soria"), "43": ("Tarragona", "tarragona"), "44": ("Teruel", "teruel"),
    "45": ("Toledo", "toledo"), "46": ("Valencia", "valencia"), "47": ("Valladolid", "valladolid"), "48": ("Vizcaya", "vizcaya"),
    "49": ("Zamora", "zamora"), "50": ("Zaragoza", "zaragoza"), "51": ("Ceuta", "ceuta"), "52": ("Melilla", "melilla"),
}
# código INE: nombre, nombre largo, slug, provincias
CCAA = {
    "01": ("Andalucía", "Andalucía", "andalucia", ["04", "11", "14", "18", "21", "23", "29", "41"]),
    "02": ("Aragón", "Aragón", "aragon", ["22", "44", "50"]),
    "03": ("Asturias", "Principado de Asturias", "asturias", ["33"]),
    "04": ("Baleares", "Illes Balears", "baleares", ["07"]),
    "05": ("Canarias", "Canarias", "canarias", ["35", "38"]),
    "06": ("Cantabria", "Cantabria", "cantabria", ["39"]),
    "07": ("Castilla y León", "Castilla y León", "castilla-y-leon", ["05", "09", "24", "34", "37", "40", "42", "47", "49"]),
    "08": ("Castilla-La Mancha", "Castilla-La Mancha", "castilla-la-mancha", ["02", "13", "16", "19", "45"]),
    "09": ("Cataluña", "Cataluña", "cataluna", ["08", "17", "25", "43"]),
    "10": ("Comunitat Valenciana", "Comunitat Valenciana", "comunitat-valenciana", ["03", "12", "46"]),
    "11": ("Extremadura", "Extremadura", "extremadura", ["06", "10"]),
    "12": ("Galicia", "Galicia", "galicia", ["15", "27", "32", "36"]),
    "13": ("Madrid", "Comunidad de Madrid", "madrid", ["28"]),
    "14": ("Murcia", "Región de Murcia", "murcia", ["30"]),
    "15": ("Navarra", "Comunidad Foral de Navarra", "navarra", ["31"]),
    "16": ("País Vasco", "País Vasco", "pais-vasco", ["01", "20", "48"]),
    "17": ("La Rioja", "La Rioja", "la-rioja", ["26"]),
    "18": ("Ceuta", "Ciudad Autónoma de Ceuta", "ceuta", ["51"]),
    "19": ("Melilla", "Ciudad Autónoma de Melilla", "melilla", ["52"]),
}
P2C = {p: c for c, v in CCAA.items() for p in v[3]}
CIUDADES = {"18", "19"}

PCOL = {"PP": "#1d77c9", "PSOE": "#d6332b", "VOX": "#5aa02c", "SUMAR": "#a3367f", "PODEMOS": "#7b3fa0", "Podemos": "#7b3fa0",
        "ERC": "#f2a600", "JUNTS": "#20c0b5", "Junts": "#20c0b5", "JxCAT-JUNTS": "#20c0b5", "EH Bildu": "#0a9b8a", "EAJ-PNV": "#2a8a4a",
        "BNG": "#76b2e1", "COMPROMÍS": "#d95f1f", "CCa": "#e8c400", "CC": "#e8c400", "UPN": "#245ea8", "SALF": "#6b5a4e", "FA": "#c2185b", "CUP": "#e5c700"}
PNOM = {"SUMAR": "Sumar", "VOX": "Vox", "PODEMOS": "Podemos", "JUNTS": "Junts", "JxCAT-JUNTS": "Junts", "COMPROMÍS": "Compromís",
        "ESPAÑA VACIADA": "España Vaciada", "FO": "Frente Obrero", "CCa": "CC", "PACMA": "Pacma"}
# Siglas que llegan distintas según la fuente: se unifican antes de agregar
PFIX = {"JxCAT - JUNTS": "JUNTS", "JxCAT-JUNTS": "JUNTS", "Junts": "JUNTS", "U.P.N.": "UPN", "CUP-PR": "CUP", "B.N.G.": "BNG",
        "Sumar": "SUMAR", "Vox": "VOX", "Podemos": "PODEMOS"}
def pk(p): return PFIX.get(p, p)
def pn(p): return PNOM.get(p, p)

# ---------------------------------------------------------------- utilidades
def J(p): return json.loads(Path(p).read_text(encoding="utf8"))
def n0(x): return "—" if x is None else f"{round(x):,}".replace(",", ".")
def n1(x): return "—" if x is None else f"{x:,.1f}".replace(",", "X").replace(".", ",").replace("X", ".")
def pct(x, signo=True): return "—" if x is None else (("+" if signo and x > 0 else "") + n1(x).replace("-", "−") + " %")
def eur(x): return "—" if x is None else n0(x) + " €"
def fecha_es(iso): y, m, d = map(int, iso[:10].split("-")); return f"{d} de {MESES[m-1]} de {y}"
def ordinal(n): return f"{n}.ª"   # provincias y comunidades: femenino
def rel(a, b): return None if a is None or b in (None, 0) else (a / b - 1) * 100

CAMPOS = ["pob", "dens", "var15", "edad", "p65", "menor18", "renta", "gan29", "gan23"]

def faltan():
    req = [AD / "padron.json", AD / "demografia.json", AD / "indice.json", AD / "politicos_prov.json", OUT / "data/superficie.json",
           AD / "resultados/congreso-2026-11/circunscripciones.json"]
    return [str(p.relative_to(RAIZ)) for p in req if not p.exists()]

# ---------------------------------------------------------------- datos
def cargar():
    pad = J(AD / "padron.json"); dem = J(AD / "demografia.json"); idx = J(AD / "indice.json"); sup = J(OUT / "data/superficie.json")
    anios = pad["anios"]; i25, i15 = anios.index(max(anios)), anios.index(2015)
    nombres = {c: n for c, n in idx["mun"]}
    # resultados: 29N provisional por municipio (top 4 en %) y por provincia (votos); 2023 por municipio (votos)
    r26 = {}
    d26 = AD / "resultados/congreso-2026-11/mun"
    for f in sorted(d26.glob("*.json")):
        r26.update(J(f)["mun"])
    circ = J(AD / "resultados/congreso-2026-11/circunscripciones.json")
    r23 = {}
    for f in sorted((AD / "resultados/congreso-2023-07").glob("[0-9][0-9].json")):
        r23.update(J(f)["mun"])
    D = {"mun": {}, "prov": {}, "ccaa": {}, "esp": {}}
    agg = {}   # sumas para agregados

    def acc(key, pob, pob15, km2, dm, v23):
        a = agg.setdefault(key, {"pob": 0, "pob15": 0, "km2": 0.0, "w": [0.0, 0.0, 0.0, 0.0], "wp": [0, 0, 0, 0], "v23": {}, "serie": [0] * len(anios)})
        return a

    for c, serie in pad["mun"].items():
        p = c[:2]
        if p not in PROV: continue
        pob, pob15 = serie[i25], serie[i15]
        km2 = sup["mun"].get(c)
        dm = dem["mun"].get(c) or [None] * 4
        top = [[pk(a), b] for a, b in (r26.get(c) or {}).get("top") or []]
        v23 = {}
        for a, b in ((r23.get(c) or {}).get("v") or {}).items(): v23[pk(a)] = v23.get(pk(a), 0) + b
        g23 = max(v23, key=v23.get) if v23 else None
        D["mun"][c] = {
            "n": nombres.get(c) or (r23.get(c) or {}).get("n") or c, "pob": pob,
            "dens": round(pob / km2, 1) if pob and km2 else None,
            "var15": round(rel(pob, pob15), 2) if pob and pob15 else None,
            "edad": dm[0], "p65": dm[2], "menor18": dm[1], "renta": dm[3],
            "gan29": top[0][0] if top else None, "gan29p": top[0][1] if top else None,
            "gan23": g23, "km2": km2, "serie": serie,
        }
        for key in (("prov", p), ("ccaa", P2C[p]), ("esp", "esp")):
            a = acc(key, pob, pob15, km2, dm, v23)
            a["pob"] += pob or 0; a["pob15"] += pob15 or 0; a["km2"] += km2 or 0
            a["serie"] = [x + (y or 0) for x, y in zip(a["serie"], serie)]
            for k in range(4):
                if dm[k] is not None and pob:
                    a["w"][k] += dm[k] * pob; a["wp"][k] += pob
            for part, v in v23.items():
                a["v23"][part] = a["v23"].get(part, 0) + v

    # votos del 29N por provincia (provisional) y agregados
    v26 = {}
    for p, x in circ["prov"].items():
        for key in (("prov", p), ("ccaa", P2C[p]), ("esp", "esp")):
            t = v26.setdefault(key, {"v": {}, "validos": 0, "esc": {}})
            t["validos"] += x["validos"]
            for part, (votos, esc) in x["v"].items():
                part = pk(part)
                t["v"][part] = t["v"].get(part, 0) + votos; t["esc"][part] = t["esc"].get(part, 0) + esc

    for (niv, code), a in agg.items():
        w = [round(a["w"][k] / a["wp"][k], 1) if a["wp"][k] else None for k in range(4)]
        # Para provincias y España se usan las medias oficiales del fichero (ya ponderadas por población)
        if niv == "prov" and code in dem.get("prov", {}): w = dem["prov"][code]
        if niv == "esp" and dem.get("esp"): w = dem["esp"]
        t = v26.get((niv, code)) or {"v": {}, "validos": 0, "esc": {}}
        ord26 = sorted(((k, v) for k, v in t["v"].items() if k != "Otros"), key=lambda kv: -kv[1])
        tot23 = sum(v for v in a["v23"].values())
        ord23 = sorted(a["v23"].items(), key=lambda kv: -kv[1])
        reg = {
            "pob": a["pob"], "km2": round(a["km2"], 1), "dens": round(a["pob"] / a["km2"], 1) if a["km2"] else None,
            "var15": round(rel(a["pob"], a["pob15"]), 2), "edad": w[0], "menor18": w[1], "p65": w[2], "renta": w[3],
            "gan29": ord26[0][0] if ord26 else None, "gan23": ord23[0][0] if ord23 else None, "serie": a["serie"],
            "v29": [[k, round(v / t["validos"] * 100, 2), t["esc"].get(k, 0)] for k, v in ord26[:6]] if t["validos"] else [],
            "v23": [[k, round(v / tot23 * 100, 2)] for k, v in ord23[:6]] if tot23 else [],
        }
        if niv == "esp": D["esp"] = reg
        else: D[niv][code] = reg
    for c, r in D["prov"].items(): r.update({"n": PROV[c][0], "slug": PROV[c][1], "ccaa": P2C[c]})
    for c, r in D["ccaa"].items(): r.update({"n": CCAA[c][0], "nl": CCAA[c][1], "slug": CCAA[c][2], "provs": CCAA[c][3]})
    meta = {"anios": anios, "anio_pob": anios[i25], "anio_dem": dem["anio"], "fuente_pob": pad["fuente"], "fuente_dem": dem["fuente"],
            "fuente_sup": sup["fuente"], "act_pob": pad["actualizado"], "act_dem": dem["actualizado"],
            "aviso29": circ.get("aviso", ""), "fuente29_mun": "Mapa municipal de El Mundo (noche electoral, 99,23 % escrutado)",
            "fuente29_prov": "Capturas de The Objective por provincia", "fuente23": "Ministerio del Interior (infoelectoral)"}
    return D, meta

def rankings(D):
    """Puesto de cada territorio (1 = valor más alto) dentro de su nivel."""
    rk = {}
    for niv in ("prov", "ccaa"):
        for k in ("pob", "dens", "var15", "edad", "p65", "renta"):
            xs = sorted((c for c in D[niv] if D[niv][c].get(k) is not None), key=lambda c: -D[niv][c][k])
            for i, c in enumerate(xs): rk[(niv, c, k)] = (i + 1, len(xs))
    return rk

# ---------------------------------------------------------------- HTML común
def chrome():
    return ((RAIZ / "_includes/site-header.html").read_text(encoding="utf8").strip(),
            (RAIZ / "_includes/footer.html").read_text(encoding="utf8").strip())

def css_ver():
    import hashlib
    return {n: hashlib.md5((RAIZ / p).read_bytes()).hexdigest()[:8] for n, p in
            (("chrome", "assets/css/chrome.css"), ("atlas", "atlas/assets/atlas.css"), ("js", "atlas/assets/atlas.js"))}

def page(title, desc, url, ld, body, extra_head="", robots="index, follow, max-snippet:-1, max-image-preview:large"):
    head, foot = chrome(); v = css_ver()
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<meta name="robots" content="{robots}">
<link rel="canonical" href="{BASE}{url}">
<meta property="og:type" content="website"><meta property="og:locale" content="es_ES"><meta property="og:site_name" content="Emirodgar">
<meta property="og:title" content="{E(title)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{BASE}{url}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" href="/apple-touch-icon.png">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<script>try{{if(localStorage.getItem("theme")==="dark"){{document.documentElement.setAttribute("dark","");document.documentElement.classList.add("dark-mode")}}}}catch(e){{}}</script>
<link rel="stylesheet" href="/assets/css/chrome.css?v={v['chrome']}">
<link rel="stylesheet" href="/atlas/assets/atlas.css?v={v['atlas']}">
{''.join('<script type="application/ld+json">' + json.dumps(x, ensure_ascii=False) + '</script>' for x in ld)}
{extra_head}<script src="/atlas/assets/atlas.js?v={v['js']}" defer></script>
</head>
<body>

{head}

<main class="at" id="at">
{body}
</main>

{foot}
<script src="/assets/js/theme.js?v=20261028" defer></script>
</body>
</html>
"""

AUTOR = {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}

def crumbs(items):
    li = "".join(f'<a href="{u}">{E(t)}</a><span>/</span>' if u else f'<span aria-current="page">{E(t)}</span>' for t, u in items)
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": t, **({"item": BASE + u} if u else {})} for i, (t, u) in enumerate(items)]}
    return f'<nav class="at-crumbs" aria-label="Ruta">{li}</nav>', ld

def sparkline(serie, anios):
    """Evolución de la población: línea con puntos y etiqueta del primer y último año (SVG estático)."""
    xs = list(zip(anios, serie)); xs.sort()
    vals = [v for _, v in xs if v]
    if len(vals) < 2: return ""
    lo, hi = min(vals), max(vals); pad = (hi - lo) * .15 or hi * .02
    lo, hi = lo - pad, hi + pad
    W, H, L, R, T, B = 560, 170, 14, 14, 26, 28
    y0, y1 = xs[0][0], xs[-1][0]
    X = lambda a: L + (a - y0) / (y1 - y0) * (W - L - R)
    Y = lambda v: T + (hi - v) / (hi - lo) * (H - T - B)
    pts = " ".join(f"{X(a):.1f},{Y(v):.1f}" for a, v in xs if v)
    dots = "".join(f'<circle cx="{X(a):.1f}" cy="{Y(v):.1f}" r="4.5"><title>{a}: {n0(v)} habitantes</title></circle>' for a, v in xs if v)
    labs = "".join(f'<text x="{X(a):.1f}" y="{H - 8}" text-anchor="middle">{a}</text>' for a, _ in xs)
    ends = "".join(f'<text class="v" x="{X(a):.1f}" y="{Y(v) - 10:.1f}" text-anchor="{an}">{n0(v)}</text>'
                   for (a, v), an in ((xs[0], "start"), (xs[-1], "end")) if v)
    return (f'<svg class="at-spark" viewBox="0 0 {W} {H}" role="img" aria-label="Población de {y0} a {y1}">'
            f'<line class="base" x1="{L}" x2="{W - R}" y1="{H - B}" y2="{H - B}"/><polyline points="{pts}"/>{dots}{labs}{ends}</svg>')

def tabla(cab, filas, cls="", caption=""):
    th = "".join(f'<th scope="col"{" class=num" if i else ""}>{E(c)}</th>' for i, c in enumerate(cab))
    tr = "".join("<tr>" + "".join(f'<td{" class=num" if i else ""}>{c}</td>' for i, c in enumerate(f)) + "</tr>" for f in filas)
    cap = f"<caption>{E(caption)}</caption>" if caption else ""
    return f'<div class="at-table-wrap"><table class="at-table {cls}">{cap}<thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'

def votos_html(r, meta, enlace=None):
    if not r.get("v29") and not r.get("v23"): return ""
    def barras(lst, con_esc):
        out = []
        for x in lst:
            k, p = x[0], x[1]
            esc = f'<span class="esc">{x[2]} esc.</span>' if con_esc and len(x) > 2 and x[2] else ""
            out.append(f'<li><span class="pt"><i style="background:{PCOL.get(k, "#a3a7ae")}"></i>{E(pn(k))}</span>'
                       f'<span class="bar"><b style="width:{min(p, 100):.1f}%;background:{PCOL.get(k, "#a3a7ae")}"></b></span>'
                       f'<span class="pv">{n1(p)} %</span>{esc}</li>')
        return "<ul class=\"at-votos\">" + "".join(out) + "</ul>"
    c29 = (f'<div><h3>Generales del 29 de noviembre de 2026 <span class="at-tag">provisional</span></h3>{barras(r["v29"], True)}'
           f'<p class="at-note">Porcentaje sobre votos válidos sin contar el voto en blanco. {E(meta["fuente29_prov"])}; '
           f'pendiente del escrutinio oficial de Interior.</p></div>') if r.get("v29") else ""
    c23 = (f'<div><h3>Generales del 23 de julio de 2023</h3>{barras(r["v23"], False)}'
           f'<p class="at-note">Porcentaje sobre votos a candidaturas. {E(meta["fuente23"])}.</p></div>') if r.get("v23") else ""
    link = f'<p class="at-more"><a href="{enlace[1]}">{E(enlace[0])} →</a></p>' if enlace else ""
    return f'<section class="at-sec" id="voto"><h2>Cómo vota</h2><div class="at-two">{c29}{c23}</div>{link}</section>'

def gobierno_html(items):
    if not items: return ""
    li = "".join(f'<li><span class="rol">{E(g["rol"])}</span><strong>{E(g["nombre"])}</strong>'
                 f'<span class="par">{E(g.get("partido") or "")}</span></li>' for g in items)
    return (f'<section class="at-sec" id="gobierno"><h2>Quién gobierna</h2><ul class="at-gob">{li}</ul>'
            f'<p class="at-note">Cargos vigentes según Wikidata y, donde falta, Wikipedia. Se revisan a diario.</p></section>')

# ---------------------------------------------------------------- enlaces a otros paneles
def enlaces(niv, code, nombre):
    out = []
    cyl = (niv == "ccaa" and code == "07") or (niv == "prov" and P2C.get(code) == "07")
    if niv == "prov" and code not in ("51", "52"):
        out.append(("Ficha electoral de " + nombre, f"/atalaya/fichas/{PROV[code][1]}/", "Resultado del 29N y comparación con 2023, en Atalaya."))
    if cyl:
        out += [("Panel económico de Castilla y León", "/panel-economico-cyl/", "Presupuesto, subvenciones y mercado laboral."),
                ("¿Quién gobierna Castilla y León?", "/quien-gobierna-cyl/", "Composición de la Junta."),
                ("Radar de empleo público de Castilla y León", "/radar-empleo-publico-cyl/", "Convocatorias, plazas y plantilla por provincia."),
                ("Ayudas de Castilla y León y Salamanca", "/ayudas-castilla-leon-salamanca/", "Ayudas autonómicas y municipales.")]
    if niv == "prov" and code == "37":
        out += [("BOCyL en Salamanca", "/bocyl-salamanca/", "Qué publica el Boletín de Castilla y León sobre la provincia."),
                ("OpenSalamanca", "https://opensalamanca.es/", "Datos abiertos de la ciudad de Salamanca.")]
    out += [("Gasto público por comunidad", "/gasto-publico-espana/#ccaa", "Cuánto gasta cada comunidad autónoma."),
            ("Catálogo de ayudas sociales en España", "/catalogo-ayudas-espana/", "Prestaciones estatales, con requisitos y cuantías.")]
    li = "".join(f'<li><a class="at-link" href="{u}"><strong>{E(t)}</strong><span>{E(d)}</span></a></li>' for t, u, d in out)
    return f'<section class="at-sec" id="mas"><h2>Más sobre {E(nombre)}</h2><ul class="at-links">{li}</ul></section>'

# ---------------------------------------------------------------- fichas
def kpi(lbl, val, sub, extra=""):
    return f'<div class="at-kpi"><span class="lbl">{lbl}</span><strong>{val}</strong><span class="sub">{sub}</span>{extra}</div>'

def frase_pos(rk, niv, code, k, adj_alto, total_txt):
    r = rk.get((niv, code, k))
    return f"{ordinal(r[0])} {adj_alto} de {r[1]} {total_txt}" if r else ""

def kpis(r, esp, rk, niv, code, meta):
    grupo = "provincias" if niv == "prov" else "comunidades y ciudades autónomas"
    def vs(a, b, unidad="%"):
        d = rel(a, b)
        return "" if d is None else f'<span class="vs {"up" if d > 0 else "down"}">{pct(d)} frente a España</span>'
    def pp(a, b):
        if a is None or b is None: return ""
        d = a - b
        return f'<span class="vs {"up" if d > 0 else "down"}">{("+" if d > 0 else "") + n1(d).replace("-", "−")} puntos frente a España</span>'
    return "".join([
        kpi(f"Población {meta['anio_pob']}", n0(r["pob"]), frase_pos(rk, niv, code, "pob", "más poblada" if niv == "prov" else "más poblada", grupo)),
        kpi("Densidad", f'{n1(r["dens"])} <small>hab./km²</small>', frase_pos(rk, niv, code, "dens", "más densa", grupo), vs(r["dens"], esp["dens"])),
        kpi("Variación de población 2015-" + str(meta["anio_pob"]), pct(r["var15"]), frase_pos(rk, niv, code, "var15", "que más crece", grupo),
            f'<span class="vs">España: {pct(esp["var15"])}</span>'),
        kpi("Edad media", f'{n1(r["edad"])} <small>años</small>', frase_pos(rk, niv, code, "edad", "más envejecida", grupo),
            pp(r["edad"], esp["edad"]).replace("puntos", "años")),
        kpi("Mayores de 65 años", f'{n1(r["p65"])} %', frase_pos(rk, niv, code, "p65", "con más mayores", grupo), pp(r["p65"], esp["p65"])),
        kpi(f"Renta media por persona ({meta['anio_dem']})", eur(r["renta"]), frase_pos(rk, niv, code, "renta", "con más renta", grupo), vs(r["renta"], esp["renta"])),
    ])

def resumen(nombre, art, r, esp, meta):
    d_r = rel(r["renta"], esp["renta"]); v = r["var15"]
    s = (f'{art}{nombre} tiene {n0(r["pob"])} habitantes según el padrón de {meta["anio_pob"]}, con una densidad de {n1(r["dens"])} habitantes por km² '
         f'(la media de España es {n1(esp["dens"])}). ')
    if v is not None:
        s += f'Desde 2015 su población {"ha crecido" if v > 0 else "ha caído"} un {n1(abs(v))} %. '
    if d_r is not None:
        s += (f'La renta media por persona es de {eur(r["renta"])} al año, un {n1(abs(d_r))} % '
              f'{"por encima" if d_r > 0 else "por debajo"} de la media española, y la edad media es de {n1(r["edad"])} años.')
    return s

def faq(nombre, art, r, esp, meta, rk, niv, code, extra=None):
    grupo = "provincias" if niv == "prov" else "comunidades y ciudades autónomas"
    q = []
    q.append((f"¿Cuántos habitantes tiene {nombre}?",
              f"{art}{nombre} tiene {n0(r['pob'])} habitantes según las cifras oficiales del padrón a 1 de enero de {meta['anio_pob']} (INE)."
              + (f" Es la {ordinal(rk[(niv, code, 'pob')][0])} más poblada de las {rk[(niv, code, 'pob')][1]} {grupo}." if (niv, code, "pob") in rk else "")))
    if r["var15"] is not None:
        q.append((f"¿{nombre} gana o pierde población?",
                  f"Entre 2015 y {meta['anio_pob']} la población {'creció' if r['var15'] > 0 else 'cayó'} un {n1(abs(r['var15']))} %, "
                  f"frente al {pct(esp['var15'], False)} del conjunto de España."))
    if r["renta"] is not None:
        q.append((f"¿Cuál es la renta media por persona en {nombre}?",
                  f"La renta neta media por persona es de {eur(r['renta'])} al año ({meta['anio_dem']}, Atlas de distribución de renta de los hogares del INE). "
                  f"La media de España es de {eur(esp['renta'])}."))
    if r["dens"] is not None:
        q.append((f"¿Cuál es la densidad de población de {nombre}?",
                  f"{n1(r['dens'])} habitantes por km², con una superficie de {n0(r['km2'])} km². La media de España es de {n1(esp['dens'])} habitantes por km²."))
    if r.get("v29"):
        g = r["v29"][0]
        q.append((f"¿Quién ganó las elecciones generales de 2026 en {nombre}?",
                  f"Con datos provisionales, {pn(g[0])} fue la fuerza más votada en {nombre} el 29 de noviembre de 2026, con el {n1(g[1])} % de los votos válidos."))
    if extra: q += extra
    html = "".join(f"<details><summary>{E(a)}</summary><p>{E(b)}</p></details>" for a, b in q)
    ld = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in q]}
    return f'<section class="at-sec at-faq" id="faq"><h2>Preguntas frecuentes</h2>{html}</section>', ld

def metodo(meta, niv):
    return f"""<section class="at-sec at-meth" id="fuentes"><h2>Fuentes y método</h2><ul>
<li><strong>Población:</strong> {E(meta['fuente_pob'])}, a 1 de enero de cada año. Dato municipal sumado por provincia y comunidad.</li>
<li><strong>Superficie y densidad:</strong> superficie calculada sobre los límites municipales oficiales del IGN (georef-spain, CC BY 4.0). Puede diferir en décimas de la superficie registral.</li>
<li><strong>Edad, mayores de 65 y renta:</strong> {E(meta['fuente_dem'])}, último año publicado ({meta['anio_dem']}). Las medias de comunidad se ponderan por población.</li>
<li><strong>Elecciones:</strong> 2023, {E(meta['fuente23'])}. 29N de 2026, datos provisionales hasta el escrutinio oficial.</li>
<li>Todos los datos son de nivel municipal salvo el voto del 29N por provincia. Si falta un dato se muestra «—»: nunca se estima.</li>
</ul><p class="at-note">Datos actualizados el {fecha_es(HOY)}. <a href="/atlas/data/atlas.json">Descargar los datos (JSON)</a>.</p></section>"""

def ficha_prov(D, meta, rk, code, uni=None):
    r = D["prov"][code]; esp = D["esp"]; nombre = r["n"] if not uni else CCAA[uni][0]
    slug = r["slug"] if not uni else CCAA[uni][2]
    url = f"/atlas/{slug}/"; cc = P2C[code]
    if uni:
        tipo = "ciudad autónoma" if uni in CIUDADES else "comunidad autónoma uniprovincial"
        crumbs_items = [("Inicio", "/"), ("Territorio", "/territorio/"), ("Atlas España", "/atlas/"), (nombre, None)]
        art = ""
    else:
        tipo = "provincia de " + CCAA[cc][0]
        crumbs_items = [("Inicio", "/"), ("Territorio", "/territorio/"), ("Atlas España", "/atlas/"), (CCAA[cc][0], f"/atlas/{CCAA[cc][2]}/"), (nombre, None)]
        art = "La provincia de "
    nav, ld_bc = crumbs(crumbs_items)
    muns = {c: m for c, m in D["mun"].items() if c[:2] == code}
    capital = max(muns.values(), key=lambda m: m["pob"] or 0)
    top = sorted(muns.items(), key=lambda kv: -(kv[1]["pob"] or 0))[:10]
    f_top = [[f'{E(m["n"])}', n0(m["pob"]), pct(m["var15"]), n1(m["edad"]), eur(m["renta"])] for c, m in top]
    base = [m for m in muns.values() if (m["pob"] or 0) >= 1000 and m["var15"] is not None]
    crece = sorted(base, key=lambda m: -m["var15"])[:5]; cae = sorted(base, key=lambda m: m["var15"])[:5]
    f_crece = [[E(m["n"]), n0(m["pob"]), pct(m["var15"])] for m in crece]
    f_cae = [[E(m["n"]), n0(m["pob"]), pct(m["var15"])] for m in cae]
    n_mun = len(muns); peq = sum(1 for m in muns.values() if (m["pob"] or 0) < 1000)
    title = f"{nombre} en cifras · población, renta, edad y voto | Atlas España"
    desc = (f"{nombre} tiene {n0(r['pob'])} habitantes ({meta['anio_pob']}), {n1(r['dens'])} hab./km² y una renta media de {eur(r['renta'])} por persona. "
            f"Comparada con España y con el resto de provincias, municipio a municipio.")
    gob = (D_POL.get(code) or {}).get("gobierno") or []
    extra_faq = [(f"¿Cuántos municipios tiene {nombre}?",
                  f"{n_mun} municipios. {peq} de ellos tienen menos de 1.000 habitantes. El más poblado es {capital['n']}, con {n0(capital['pob'])} habitantes.")]
    faq_html, ld_faq = faq(nombre, art, r, esp, meta, rk, "prov", code, extra_faq)
    ld_main = {"@context": "https://schema.org", "@type": "Dataset", "name": f"{nombre} en cifras", "description": desc, "url": BASE + url,
               "inLanguage": "es", "isAccessibleForFree": True, "spatialCoverage": {"@type": "Place", "name": nombre + ", España"},
               "dateModified": HOY, "creator": AUTOR, "license": "https://creativecommons.org/licenses/by/4.0/",
               "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": BASE + "/atlas/data/atlas.json"}]}
    ranks_uni = ""
    if uni:
        rc = rk.get(("ccaa", uni, "renta"))
        ranks_uni = (f'<p class="at-note">Como comunidad autónoma, es la {ordinal(rk[("ccaa", uni, "pob")][0])} más poblada de 19'
                     + (f" y la {ordinal(rc[0])} con más renta por persona." if rc else ".") + "</p>")
    body = f"""<div class="at-wrap">
{nav}
<header class="at-hero">
<p class="at-kicker">Atlas España · {E(tipo)}</p>
<h1>{E(nombre)} en cifras</h1>
<p class="at-lead">{E(resumen(nombre, art, r, esp, meta))}</p>
<p class="at-updated">Actualizado el {fecha_es(HOY)} · <a href="/atlas/comparar/?a=p{code}">Comparar con otra provincia</a></p>
</header>
<section class="at-kpis" aria-label="Cifras clave">{kpis(r, esp, rk, "prov", code, meta)}</section>
{ranks_uni}
<section class="at-sec" id="mapa"><h2>Municipio a municipio</h2>
<div class="at-mapbox" data-atlas-map="prov" data-code="{code}" data-ind="dens"><p class="at-note">Cargando el mapa…</p></div>
<p class="at-note">{n_mun} municipios. Pasa el ratón o toca un municipio para ver sus datos.</p></section>
<section class="at-sec" id="poblacion"><h2>Evolución de la población</h2>{sparkline(r["serie"], meta["anios"])}
{tabla(["Año"] + [str(a) for a in sorted(meta["anios"])], [["Habitantes"] + [n0(v) for a, v in sorted(zip(meta["anios"], r["serie"]))]], "at-compact")}</section>
<section class="at-sec" id="municipios"><h2>Los municipios más poblados</h2>
{tabla(["Municipio", "Habitantes", "Variación desde 2015", "Edad media", "Renta por persona"], f_top)}
<div class="at-two"><div><h3>Los que más crecen</h3>{tabla(["Municipio", "Habitantes", "Desde 2015"], f_crece, "at-compact")}</div>
<div><h3>Los que más población pierden</h3>{tabla(["Municipio", "Habitantes", "Desde 2015"], f_cae, "at-compact")}</div></div>
<p class="at-note">Solo municipios de 1.000 habitantes o más, para que una variación de pocas personas no distorsione la lista.</p></section>
{votos_html(r, meta, None if code in ("51", "52") else ("Ver la ficha electoral completa en Atalaya", f"/atalaya/fichas/{PROV[code][1]}/"))}
{gobierno_html(gob)}
{enlaces("prov", code, nombre)}
{faq_html}
{metodo(meta, "prov")}
</div>"""
    return url, page(title, desc, url, [ld_main, ld_bc, ld_faq], body)

def ficha_ccaa(D, meta, rk, code):
    r = D["ccaa"][code]; esp = D["esp"]; nombre = r["n"]; url = f"/atlas/{r['slug']}/"
    nav, ld_bc = crumbs([("Inicio", "/"), ("Territorio", "/territorio/"), ("Atlas España", "/atlas/"), (nombre, None)])
    filas = []
    for p in r["provs"]:
        x = D["prov"][p]
        filas.append([f'<a href="/atlas/{x["slug"]}/">{E(x["n"])}</a>', n0(x["pob"]), n1(x["dens"]), pct(x["var15"]), n1(x["edad"]), eur(x["renta"])])
    muns = [m for c, m in D["mun"].items() if P2C.get(c[:2]) == code]
    grandes = sorted(muns, key=lambda m: -(m["pob"] or 0))[:10]
    f_g = [[E(m["n"]), n0(m["pob"]), pct(m["var15"]), eur(m["renta"])] for m in grandes]
    title = f"{nombre} en cifras · población, renta, edad y voto por provincia | Atlas España"
    desc = (f"{nombre} tiene {n0(r['pob'])} habitantes ({meta['anio_pob']}) y una renta media de {eur(r['renta'])} por persona. "
            f"Sus {len(r['provs'])} provincias y {len(muns)} municipios, comparados con España.")
    pres = []
    for p in r["provs"]:
        for g in (D_POL.get(p) or {}).get("gobierno") or []:
            if g.get("ambito") == "autonómico" and g["nombre"] not in [x["nombre"] for x in pres]: pres.append(g)
    art = ""
    extra = [(f"¿Qué provincias forman {nombre}?",
              f"{nombre} está formada por {len(r['provs'])} provincias: " + ", ".join(D["prov"][p]["n"] for p in r["provs"][:-1])
              + " y " + D["prov"][r["provs"][-1]]["n"] + f". Suman {len(muns)} municipios.")]
    faq_html, ld_faq = faq(nombre, art, r, esp, meta, rk, "ccaa", code, extra)
    ld_main = {"@context": "https://schema.org", "@type": "Dataset", "name": f"{nombre} en cifras", "description": desc, "url": BASE + url,
               "inLanguage": "es", "isAccessibleForFree": True, "spatialCoverage": {"@type": "Place", "name": nombre + ", España"},
               "dateModified": HOY, "creator": AUTOR, "license": "https://creativecommons.org/licenses/by/4.0/",
               "distribution": [{"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": BASE + "/atlas/data/atlas.json"}]}
    fichas_prov = "".join(f'<li><a href="/atalaya/fichas/{PROV[p][1]}/">{E(PROV[p][0])}</a></li>' for p in r["provs"])
    body = f"""<div class="at-wrap">
{nav}
<header class="at-hero">
<p class="at-kicker">Atlas España · comunidad autónoma</p>
<h1>{E(nombre)} en cifras</h1>
<p class="at-lead">{E(resumen(nombre, art, r, esp, meta))}</p>
<p class="at-updated">Actualizado el {fecha_es(HOY)} · <a href="/atlas/comparar/?a=c{code}">Comparar con otra comunidad</a></p>
</header>
<section class="at-kpis" aria-label="Cifras clave">{kpis(r, esp, rk, "ccaa", code, meta)}</section>
<section class="at-sec" id="mapa"><h2>Municipio a municipio</h2>
<div class="at-mapbox" data-atlas-map="ccaa" data-code="{code}" data-ind="dens"><p class="at-note">Cargando el mapa…</p></div></section>
<section class="at-sec" id="provincias"><h2>Sus provincias</h2>
{tabla(["Provincia", "Habitantes", "Hab./km²", "Desde 2015", "Edad media", "Renta por persona"], filas)}</section>
<section class="at-sec" id="poblacion"><h2>Evolución de la población</h2>{sparkline(r["serie"], meta["anios"])}
{tabla(["Año"] + [str(a) for a in sorted(meta["anios"])], [["Habitantes"] + [n0(v) for a, v in sorted(zip(meta["anios"], r["serie"]))]], "at-compact")}</section>
<section class="at-sec" id="municipios"><h2>Los municipios más poblados</h2>
{tabla(["Municipio", "Habitantes", "Desde 2015", "Renta por persona"], f_g)}</section>
{votos_html(r, meta)}
<section class="at-sec"><h3>Fichas electorales por provincia en Atalaya</h3><ul class="at-chips">{fichas_prov}</ul></section>
{gobierno_html(pres)}
{enlaces("ccaa", code, nombre)}
{faq_html}
{metodo(meta, "ccaa")}
</div>"""
    return url, page(title, desc, url, [ld_main, ld_bc, ld_faq], body)

# ---------------------------------------------------------------- índice y comparador
def bloque_indice(D):
    """Listado rastreable de todas las fichas, agrupadas por comunidad."""
    out = []
    for c, (n, nl, slug, provs) in sorted(CCAA.items(), key=lambda kv: kv[1][0]):
        if len(provs) == 1:
            out.append(f'<li><a href="/atlas/{slug}/"><strong>{E(n)}</strong></a></li>')
        else:
            sub = "".join(f'<a href="/atlas/{PROV[p][1]}/">{E(PROV[p][0])}</a>' for p in sorted(provs, key=lambda p: PROV[p][0]))
            out.append(f'<li><a href="/atlas/{slug}/"><strong>{E(n)}</strong></a><span>{sub}</span></li>')
    return '<ul class="at-index">' + "".join(out) + "</ul>"

def rellenar(path, marcas):
    t = path.read_text(encoding="utf8")
    for k, v in marcas.items():
        t = re.sub(rf"(<!-- atlas:{k} -->).*?(<!-- /atlas:{k} -->)", lambda m: m.group(1) + v + m.group(2), t, flags=re.S)
    path.write_text(t, encoding="utf8")

def sync_chrome(path):
    head, foot = chrome(); v = css_ver()
    t = path.read_text(encoding="utf8")
    t = re.sub(r'<header class="sg-header".*?</header>', lambda m: head, t, count=1, flags=re.S)
    t = re.sub(r'<footer class="sg-footer">.*?</footer>', lambda m: foot, t, count=1, flags=re.S)
    t = re.sub(r"/atlas/assets/atlas\.css\?v=[0-9a-z]+", f"/atlas/assets/atlas.css?v={v['atlas']}", t)
    t = re.sub(r"/atlas/assets/atlas\.js\?v=[0-9a-z]+", f"/atlas/assets/atlas.js?v={v['js']}", t)
    t = re.sub(r"/assets/css/chrome\.css\?v=[0-9a-z]+", f"/assets/css/chrome.css?v={v['chrome']}", t)
    path.write_text(t, encoding="utf8")

# ---------------------------------------------------------------- main
D_POL = {}

def main():
    f = faltan()
    if f:
        print("AVISO: faltan ficheros de entrada; no se toca nada publicado:", ", ".join(f)); sys.exit(0)
    global D_POL
    D_POL = J(AD / "politicos_prov.json").get("prov", {})
    D, meta = cargar(); rk = rankings(D)
    # comprobación: el padrón municipal sumado cuadra con el provincial del INE
    pad = J(AD / "padron.json")
    i25 = pad["anios"].index(max(pad["anios"]))
    malos = [p for p, s in pad.get("prov", {}).items() if p in D["prov"] and s[i25] and abs(D["prov"][p]["pob"] - s[i25]) > s[i25] * .001]
    if malos: print("AVISO: el padrón municipal no cuadra con el provincial en", malos)

    # JSON compacto para el navegador
    def fila(r): return [r.get(k) for k in CAMPOS]
    js = {"actualizado": HOY, "campos": CAMPOS, "meta": meta, "colores": PCOL, "nombres_partido": PNOM,
          "esp": fila(D["esp"]) + [D["esp"]["km2"]],
          "ccaa": {c: {"n": r["n"], "slug": r["slug"], "provs": r["provs"], "v": fila(r), "km2": r["km2"], "serie": r["serie"]} for c, r in D["ccaa"].items()},
          "prov": {c: {"n": r["n"], "slug": r["slug"] if len(CCAA[r["ccaa"]][3]) > 1 else CCAA[r["ccaa"]][2], "ccaa": r["ccaa"], "v": fila(r), "km2": r["km2"], "serie": r["serie"]}
                   for c, r in D["prov"].items()},
          "mun": {c: [m["n"]] + fila(m) + [m["gan29p"]] for c, m in D["mun"].items()}}
    (OUT / "data").mkdir(parents=True, exist_ok=True)
    (OUT / "data/atlas.json").write_text(json.dumps(js, ensure_ascii=False, separators=(",", ":")), encoding="utf8")

    urls = ["/atlas/"]
    for c, (n, nl, slug, provs) in CCAA.items():
        if len(provs) > 1:
            u, h = ficha_ccaa(D, meta, rk, c)
        else:
            u, h = ficha_prov(D, meta, rk, provs[0], uni=c)
        (RAIZ / u.strip("/")).mkdir(parents=True, exist_ok=True); (RAIZ / u.strip("/") / "index.html").write_text(h, encoding="utf8"); urls.append(u)
    for p in PROV:
        if len(CCAA[P2C[p]][3]) == 1: continue
        u, h = ficha_prov(D, meta, rk, p)
        (RAIZ / u.strip("/")).mkdir(parents=True, exist_ok=True); (RAIZ / u.strip("/") / "index.html").write_text(h, encoding="utf8"); urls.append(u)

    idx = OUT / "index.html"
    if idx.exists():
        sync_chrome(idx)
        rellenar(idx, {"indice": bloque_indice(D), "fecha": fecha_es(HOY)})
    comp = OUT / "comparar/index.html"
    if comp.exists(): sync_chrome(comp)
    sm = "".join(f"<url><loc>{BASE}{u}</loc><lastmod>{HOY}</lastmod></url>" for u in urls)
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                    + sm + "</urlset>\n", encoding="utf8")
    print(f"{len(urls) - 1} fichas · {len(D['mun'])} municipios · España {n0(D['esp']['pob'])} hab., {n1(D['esp']['dens'])} hab./km²")

if __name__ == "__main__":
    main()
