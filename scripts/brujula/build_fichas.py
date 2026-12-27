#!/usr/bin/env python3
"""Brújula: genera fichas estáticas, rastreables e indexables, pensadas para que buscadores y asistentes de IA
puedan citarlas: respuesta directa en el primer párrafo, tabla de datos clave, fuente y fecha, bloque «Cómo citar»,
JSON-LD (Article, BreadcrumbList, FAQPage, Dataset/Corporation) y enlace a los datos abiertos.

Solo usa datos del repositorio (brujula/data/*.json, generados por build_datos.py). Nunca inventa cifras.

Salida: brujula/fichas/index.html, metodologia/, indicador/<slug>/, empresa/<slug>/, sitemap.xml
Uso (raíz del repo): python3 scripts/brujula/build_fichas.py
     python3 scripts/brujula/build_fichas.py --solo oro|ibex|poblacion|trabajadores|temas   (solo esas fichas, el índice y sus fechas en el sitemap)
"""
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from html import escape as E
from pathlib import Path

import fichas_temas

RAIZ = Path(__file__).resolve().parents[2]
D = RAIZ / "brujula/data"
OUT = RAIZ / "brujula/fichas"
BASE = "https://emirodgar.es"
HOY = datetime.now(timezone.utc)
FECHA = HOY.strftime("%Y-%m-%d")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
AUTOR = {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}


def J(p):
    return json.loads(Path(p).read_text(encoding="utf8"))


def fecha_es(iso):
    d = datetime.fromisoformat(iso[:10])
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def nf(x, d=2):
    s = f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s


def sg(x, d=2):
    return ("+" if x > 0 else "") + nf(x, d)


CSS = """body{font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:820px;margin:0 auto;padding:24px 16px 64px;color:#1b2330;background:#fff}
h1{font-size:30px;line-height:1.2;margin:.2em 0 .4em}h2{font-size:21px;margin:1.6em 0 .4em;border-top:1px solid #e3e8ef;padding-top:1em}
.ans{background:#fff7e0;border-left:4px solid #d99a00;padding:14px 16px;border-radius:6px;font-size:18px}
table{border-collapse:collapse;width:100%;font-size:14px;margin:.6em 0}th,td{border:1px solid #d9e0ea;padding:6px 8px;text-align:right}th:first-child,td:first-child{text-align:left}th{background:#f4f6fa}
.meta,.src{color:#5b6778;font-size:14px}a{color:#9a6200}nav.bc{font-size:14px;color:#5b6778}.warn{background:#f1f4f9;border-left:4px solid #5b6778;padding:10px 14px;border-radius:6px;font-size:15px}
li{margin:.3em 0}table{display:block;max-width:100%;overflow-x:auto;overflow-wrap:break-word}thead th{white-space:nowrap}main,h1{overflow-wrap:anywhere}details{margin:.5em 0}summary{cursor:pointer;font-weight:600}
.cite{font:14px/1.5 ui-monospace,Menlo,Consolas,monospace;background:#f4f6fa;padding:10px 12px;border-radius:6px}
@media (prefers-color-scheme:dark){body{background:#0d1322;color:#e8ebf3}h2{border-color:#1c2740}.ans{background:#2a2108}th{background:#121a2e}th,td{border-color:#243150}.meta,.src,nav.bc{color:#98a3bb}a{color:#f5b942}.warn,.cite{background:#121a2e}}"""

NOAS = "Información divulgativa elaborada con datos públicos; no constituye asesoramiento financiero ni una recomendación de inversión."
PAGINAS = []  # rutas escritas en esta ejecución, para el sitemap
IGUALES = []  # (ruta, fecha) de las que se dejan como estaban


def pagina(ruta, titulo, desc, h1, cuerpo, jsonld, bc, tipo="article", conservar=False):
    """conservar=True: si lo único que cambia es la fecha de actualización, deja la ficha como está."""
    url = f"{BASE}/brujula/fichas/{ruta}"
    d = OUT / ruta.rstrip("/")
    previa = re.search(r'"datePublished": "([^"]+)"', (d / "index.html").read_text(encoding="utf8")) if (d / "index.html").exists() else None
    if previa:  # regenerar una ficha no cambia su fecha de publicación
        jsonld = [{**x, "datePublished": previa[1]} if "datePublished" in x else x for x in jsonld]
    pie = (f'Elaborado por <a href="{BASE}/sobre-mi">Emilio Rodríguez García</a> con el panel <a href="/brujula/">Brújula</a>. '
           f'Última actualización: {fecha_es(FECHA)}. {NOAS} <a href="/brujula/fichas/metodologia/">Metodología y fuentes</a>.')
    html = f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(titulo)}</title>
<meta name="description" content="{E(desc)}">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<link rel="canonical" href="{url}">
<meta property="og:type" content="{tipo}"><meta property="og:locale" content="es_ES"><meta property="og:site_name" content="Emirodgar · Brújula">
<meta property="og:title" content="{E(titulo)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>
<style>{CSS}</style>
</head>
<body>
<nav class="bc" aria-label="Migas de pan">{bc}</nav>
<main>
<h1>{E(h1)}</h1>
{cuerpo}
</main>
<footer class="src"><p>{pie}</p></footer>
</body>
</html>
"""
    if conservar and previa:
        vieja = (d / "index.html").read_text(encoding="utf8")
        antes = re.search(r'"dateModified": "([^"]+)"', vieja)[1]
        def sin_fecha(x):
            for f in (antes, FECHA):
                x = x.replace(f, "@").replace(fecha_es(f), "@")
            return x
        if sin_fecha(vieja) == sin_fecha(html):
            IGUALES.append((ruta, antes))
            return
    d.mkdir(parents=True, exist_ok=True)
    (d / "index.html").write_text(html, encoding="utf8")
    PAGINAS.append(ruta)


def migas(*partes):
    base = [("Brújula", "/brujula/"), ("Fichas", "/brujula/fichas/")] + list(partes)
    html = " › ".join(f'<a href="{u}">{E(t)}</a>' if u else E(t) for t, u in base)
    ld = {"@context": "https://schema.org", "@type": "BreadcrumbList",
          "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": t, **({"item": BASE + u} if u else {})} for i, (t, u) in enumerate(base)]}
    return html, ld


def articulo(url, headline, desc, about):
    return {"@context": "https://schema.org", "@type": "Article", "headline": headline, "description": desc, "inLanguage": "es",
            "datePublished": FECHA, "dateModified": FECHA, "author": AUTOR, "publisher": AUTOR, "mainEntityOfPage": url, "about": about}


def faq_ld(pares):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": re.sub(r"<[^>]+>", "", a)}} for q, a in pares]}


def faq_html(pares):
    return "<h2>Preguntas frecuentes</h2>" + "".join(f"<details><summary>{E(q)}</summary><p>{a}</p></details>" for q, a in pares)


def cita(titulo, ruta, fecha_dato):
    return (f'<h2>Cómo citar esta ficha</h2><p class="cite">Rodríguez García, E. (Brújula). «{E(titulo)}». emirodgar.es/brujula/fichas/{ruta} '
            f'(datos a {E(fecha_dato)}; ficha actualizada el {fecha_es(FECHA)}).</p>')


# ------------------------------------------------------------------ Indicadores macro
macro = J(D / "macro.json")
ibex = J(D / "ibex.json")
HIST_KEY = {"ipc": "ipc", "prima": "primaRiesgo", "bce": "tiposBCE", "euribor": "euribor", "fed": "fed", "pib": "pib", "paro": "paro"}
FUENTE_KEY = {"ipc": "ipc", "prima": "primaRiesgo", "bce": "tiposBCE", "euribor": "euribor", "fed": "fed", "pib": "pib", "paro": "paro"}
FUENTE_CORTA = {"ipc": "INE (IPC, avance)", "prima": "Trading Economics y prensa económica; serie mensual aproximada, no cifra oficial", "bce": "Banco Central Europeo",
                "euribor": "EMMI, a través de agregadores (media mensual)", "fed": "Reserva Federal de EE. UU.", "pib": "INE (Contabilidad Nacional Trimestral)",
                "paro": "INE (Encuesta de Población Activa)"}
COMP_KEY ={"ipc": "ipc", "pib": "pib", "paro": "paro"}
PREGUNTA = {
    "ipc": ("¿Cuál es la inflación en España?", "¿Cómo está la inflación en España ahora mismo?"),
    "prima": ("¿Cuál es la prima de riesgo de España?", "¿Cómo está la prima de riesgo de España?"),
    "bce": ("¿En qué tipo están los tipos de interés del BCE?", "¿Cuál es el tipo de interés del BCE?"),
    "euribor": ("¿Cuánto está el Euríbor a 12 meses?", "¿Cuál es el Euríbor a 12 meses?"),
    "fed": ("¿Cuál es el tipo de interés de la Reserva Federal?", "¿En qué tipo está la Reserva Federal?"),
    "pib": ("¿Cuánto crece la economía española?", "¿Cuánto crece el PIB de España?"),
    "paro": ("¿Cuál es la tasa de paro en España?", "¿Cuál es la tasa de paro de España?"),
}
unidad = lambda i: "pb" if i["unit"] == "pb" else "%"


def valor(i):
    return f"{nf(i['currentValue'], 0 if i['unit'] == 'pb' else 2)} {'puntos básicos' if i['unit'] == 'pb' else '%'}"


def ficha_indicador(i):
    slug = i["slug"]
    ruta = f"indicador/{slug}/"
    url = f"{BASE}/brujula/fichas/{ruta}"
    h1, q2 = PREGUNTA[i["id"]]
    hk = HIST_KEY[i["id"]]
    hist = [(x["month"], x.get(hk)) for x in macro["historico"] if x.get(hk) is not None]
    comp = next((c for c in macro["comparativa"] if c["id"] == COMP_KEY.get(i["id"])), None)
    fuente = macro["fuentes"].get(FUENTE_KEY[i["id"]], "")
    cambio = f"{sg(i['change'], 0 if i['unit'] == 'pb' else 2)} {unidad(i)}"
    resp = (f"{i['description']}: <b>{valor(i)}</b> ({E(i['changeLabel'])}: {cambio}). Datos a {E(macro['actualizado'])}. Fuente: {E(FUENTE_CORTA[i['id']])}.")
    filas = [("Valor actual", valor(i)), ("Variación", f"{cambio} · {i['changeLabel']}"), ("Descripción", i["description"])]
    if i.get("target") is not None:
        filas.append(("Referencia", f"{nf(i['target'], 0 if i['unit'] == 'pb' else 1)} {unidad(i)}"))
    tabla = "<table><tbody>" + "".join(f"<tr><td>{E(a)}</td><td style='text-align:left'>{E(b)}</td></tr>" for a, b in filas) + "</tbody></table>"
    ht = "<table><thead><tr><th>Mes</th><th>Valor</th></tr></thead><tbody>" + "".join(f"<tr><td>{E(m)}</td><td>{nf(v, 0 if i['unit'] == 'pb' else 2)} {unidad(i)}</td></tr>" for m, v in hist) + "</tbody></table>"
    cuerpo = f'<p class="meta">Datos a {E(macro["actualizado"])} · ficha actualizada el {fecha_es(FECHA)}</p><p class="ans">{resp}</p><h2>Datos clave</h2>{tabla}'
    if comp:
        mejor = (comp["valorEspana"] >= comp["valorZonaEuro"]) == comp["mejorSiMayor"]
        cuerpo += (f"<h2>España frente a la eurozona</h2><p>{E(comp['title'])} ({E(comp['periodo'])}): España {nf(comp['valorEspana'], 1)} % frente a "
                   f"{nf(comp['valorZonaEuro'], 1)} % de la eurozona, una situación {'más favorable' if mejor else 'menos favorable'} que la media europea. Fuente: Eurostat.</p>")
    cuerpo += f"<h2>Evolución mensual</h2>{ht}<h2>Fuente y método</h2><p>{E(fuente)}</p>"
    pares = [(q2, resp)]
    if hist and len(hist) > 1:
        mx = max(hist, key=lambda x: x[1]); mn = min(hist, key=lambda x: x[1])
        pares.append((f"¿Cuál ha sido el máximo y el mínimo en los últimos {len(hist)} meses?",
                      f"Entre {hist[0][0]} y {hist[-1][0]}, el máximo fue {nf(mx[1], 0 if i['unit'] == 'pb' else 2)} {unidad(i)} ({E(mx[0])}) y el mínimo {nf(mn[1], 0 if i['unit'] == 'pb' else 2)} {unidad(i)} ({E(mn[0])})."))
    cuerpo += faq_html(pares)
    cuerpo += cita(h1, ruta, macro["actualizado"])
    cuerpo += '<h2>Datos abiertos</h2><p>Serie completa en formato JSON: <a href="/brujula/data/macro.json">/brujula/data/macro.json</a>. Cita con atribución a Brújula y a la fuente original.</p>'
    bc, bcl = migas(("Indicadores macro", "/brujula/fichas/#macro"), (i["title"], None))
    desc = f"{i['description']}: {valor(i)}. Evolución mensual, comparación con la eurozona y fuente oficial."
    dataset = {"@context": "https://schema.org", "@type": "Dataset", "name": i["title"] + " en España", "description": desc, "inLanguage": "es",
               "creator": AUTOR, "dateModified": FECHA, "url": url, "spatialCoverage": "España",
               "distribution": {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE}/brujula/data/macro.json"}}
    ld = [articulo(url, h1, desc, "Economía de España"), bcl, faq_ld(pares), dataset]
    pagina(ruta, f"{h1} Dato actual y evolución | Brújula", desc, h1, cuerpo, ld, bc)


# ------------------------------------------------------------------ Oro (datos de build_oro.py)
ORO = J(D / "oro.json") if (D / "oro.json").exists() else None
ONZA = 31.1034768


def ficha_oro():
    ruta = "indicador/oro/"
    url = f"{BASE}/brujula/fichas/{ruta}"
    h1 = "¿A cuánto está el oro hoy en euros?"
    e, u = ORO["eur"], ORO["usd"]
    fd = fecha_es(ORO["fecha"])
    resp = (f"El gramo de oro puro (24 quilates) vale <b>{nf(e['gramo'])} €</b> y la onza troy {nf(e['onza'])} € ({nf(u['onza'])} $), según el cierre del {fd}. "
            f"En euros, el oro acumula {sg(e['ytd'], 1)} % en el año y {sg(e['a1'], 1)} % en 12 meses. "
            f"Fuente: futuro de COMEX (Yahoo Finance) y tipo de cambio del BCE.")
    filas = [("Gramo de oro de 24 quilates", f"{nf(e['gramo'])} €"), ("Gramo de oro de 18 quilates (75 % de oro)", f"{nf(e['gramo18'])} €"),
             ("Onza troy en euros", f"{nf(e['onza'])} €"), ("Onza troy en dólares", f"{nf(u['onza'])} $"),
             ("Cambio aplicado", f"1 € = {nf(ORO['cambio'], 4)} $ (BCE, {fecha_es(ORO['fecha_cambio'])})"),
             ("Máximo de 12 meses", f"{nf(e['max52']['valor'])} €/onza ({fecha_es(e['max52']['fecha'])})"),
             ("Mínimo de 12 meses", f"{nf(e['min52']['valor'])} €/onza ({fecha_es(e['min52']['fecha'])})"),
             ("Máximo de la serie (desde 2000)", f"{nf(e['maximo']['valor'])} €/onza ({fecha_es(e['maximo']['fecha'])})"),
             ("Distancia al máximo de la serie", f"{nf(e['desde_maximo'], 1)} %")]
    tabla = "<table><tbody>" + "".join(f"<tr><td>{E(a)}</td><td style='text-align:left'>{E(b)}</td></tr>" for a, b in filas) + "</tbody></table>"
    per = [("d1", "1 día"), ("m1", "1 mes"), ("m6", "6 meses"), ("ytd", "En el año"), ("a1", "12 meses"), ("a5", "5 años"), ("a10", "10 años")]
    tv = ("<table><thead><tr><th>Periodo</th><th>En euros</th><th>En dólares</th></tr></thead><tbody>"
          + "".join(f"<tr><td>{t}</td><td>{sg(e[k], 1)} %</td><td>{sg(u[k], 1)} %</td></tr>" for k, t in per) + "</tbody></table>")
    fm = lambda m: f"{MESES[int(m[5:]) - 1].capitalize()} {m[:4]}"
    th = ("<table><thead><tr><th>Mes</th><th>€/gramo</th><th>€/onza</th><th>$/onza</th></tr></thead><tbody>"
          + "".join(f"<tr><td>{fm(x[0])}</td><td>{nf(x[2] / ONZA)}</td><td>{nf(x[2])}</td><td>{nf(x[1])}</td></tr>" for x in reversed(ORO["mensual"][-13:])) + "</tbody></table>")
    pares = [("¿A cuánto está el gramo de oro hoy?", resp),
             ("¿Cuánto vale el gramo de oro de 18 quilates?", f"El oro de 18 quilates contiene un 75 % de oro puro, así que el metal de un gramo vale {nf(e['gramo18'])} € al cierre del {fd}. Es un valor teórico: quien compra o vende aplica su propio margen."),
             ("¿Cuál ha sido el precio máximo del oro en euros?", f"El cierre más alto de la serie, que empieza en agosto de 2000, fue de {nf(e['maximo']['valor'])} € por onza ({nf(e['maximo']['valor'] / ONZA)} € por gramo) el {fecha_es(e['maximo']['fecha'])}. En dólares fue de {nf(u['maximo']['valor'])} $ el {fecha_es(u['maximo']['fecha'])}."),
             ("¿Por qué el oro no sube lo mismo en euros que en dólares?", f"Porque cotiza en dólares y el cambio también se mueve. En los últimos 12 meses varió {sg(u['a1'], 1)} % en dólares y {sg(e['a1'], 1)} % en euros."),
             ("¿Es este el precio al que me comprarán el oro?", "No. Es una referencia del mercado mayorista. Las joyerías, las tiendas de compraventa y los vendedores de lingotes y monedas aplican márgenes, costes de fabricación e impuestos.")]
    cuerpo = (f'<p class="meta">Cierre del {fd} · ficha actualizada el {fecha_es(FECHA)}</p><p class="ans">{resp}</p>'
              f'<h2>Datos clave</h2>{tabla}<h2>Cuánto ha variado</h2>{tv}<h2>Evolución mensual</h2><p>Último cierre de cada mes. Gráficos desde 2000 y comparación con el IBEX 35 y los precios en el <a href="/brujula/oro/">panel del oro</a>.</p>{th}'
              '<h2>Fuente y método</h2><p>El precio es el cierre del futuro del oro en COMEX (GC=F) que publica Yahoo Finance, en dólares por onza troy (31,1035 gramos). '
              'No es el precio al contado ni la referencia de Londres (LBMA), aunque suele moverse muy cerca. Brújula lo pasa a euros con el tipo de cambio de referencia del Banco Central Europeo. '
              'Se actualiza tras cada sesión, de lunes a viernes; no es una cotización en tiempo real.</p>'
              f'{faq_html(pares)}{cita(h1, ruta, fd)}'
              '<h2>Datos abiertos</h2><p>Serie completa en formato JSON: <a href="/brujula/data/oro.json">/brujula/data/oro.json</a>. Cita con atribución a Brújula y a la fuente original.</p>')
    bc, bcl = migas(("Mercados", "/brujula/fichas/#mercados"), ("Oro", None))
    desc = f"Gramo de oro a {nf(e['gramo'])} € y onza a {nf(e['onza'])} € ({nf(u['onza'])} $) al cierre del {fd}. Evolución, máximos, oro de 18 quilates y fuente."
    dataset = {"@context": "https://schema.org", "@type": "Dataset", "name": "Precio del oro en euros y dólares", "description": desc, "inLanguage": "es",
               "creator": AUTOR, "dateModified": FECHA, "url": url, "temporalCoverage": f"{ORO['inicio']}/{ORO['fecha']}",
               "distribution": {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE}/brujula/data/oro.json"}}
    pagina(ruta, "Precio del oro hoy en euros: gramo y onza | Brújula", desc, h1, cuerpo,
           [articulo(url, h1, desc, "Precio del oro"), bcl, faq_ld(pares), dataset], bc)


# ------------------------------------------------------------------ Población, causas de muerte y virus (datos de build_poblacion.py)
POB = J(D / "poblacion.json") if (D / "poblacion.json").exists() else None
MOR = J(D / "mortalidad.json") if (D / "mortalidad.json").exists() else None
FICHAS_POB = [("poblacion", "¿Cuántos habitantes tiene España?"), ("causas-de-muerte", "¿De qué se muere en España?"), ("muertes-por-virus", "¿Cuántas personas mueren por gripe y otros virus en España?")]

TRA = J(D / "trabajadores.json") if (D / "trabajadores.json").exists() else None
FICHAS_TRA = [("trabajadores", "¿Cuántos trabajadores hay en España?"), ("autonomos", "¿Cuántos autónomos hay en España?"), ("paro-registrado", "¿Cuántos parados hay en España?")]


def tabla_html(cab, filas):
    return ("<table><thead><tr>" + "".join(f"<th>{E(c)}</th>" for c in cab) + "</tr></thead><tbody>"
            + "".join("<tr>" + "".join(f"<td>{E(str(c))}</td>" for c in f) + "</tr>" for f in filas) + "</tbody></table>")


def ficha_demografica(slug, titulo, desc, meta, resp, secciones, pares, fuente, panel, datos, fecha_dato, tema, grupo=("Población", "poblacion")):
    ruta = f"indicador/{slug}/"
    url = f"{BASE}/brujula/fichas/{ruta}"
    h1 = dict(FICHAS_POB + FICHAS_TRA + fichas_temas.PREGUNTAS)[slug]
    pares = [(h1, resp)] + pares
    cuerpo = (f'<p class="meta">{E(meta)} · ficha actualizada el {fecha_es(FECHA)}</p><p class="ans">{resp}</p>'
              + "".join(f"<h2>{E(t)}</h2>{c}" for t, c in secciones)
              + f'<p>Gráficos y más detalle en el <a href="{panel}">panel de Brújula</a>.</p><h2>Fuente y método</h2><p>{fuente}</p>{faq_html(pares)}{cita(h1, ruta, fecha_dato)}'
              f'<h2>Datos abiertos</h2><p>Series completas en formato JSON: <a href="/brujula/data/{datos}">/brujula/data/{datos}</a>. Cita con atribución a Brújula y a la fuente original.</p>')
    bc, bcl = migas((grupo[0], f"/brujula/fichas/#{grupo[1]}"), (tema, None))
    dataset = {"@context": "https://schema.org", "@type": "Dataset", "name": f"{tema} en España", "description": desc, "inLanguage": "es", "creator": AUTOR, "dateModified": FECHA,
               "url": url, "spatialCoverage": "España", "distribution": {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": f"{BASE}/brujula/data/{datos}"}}
    pagina(ruta, titulo, desc, h1, cuerpo, [articulo(url, h1, desc, f"{tema} en España"), bcl, faq_ld(pares), dataset], bc, conservar=True)


def fichas_poblacion():
    vp = lambda a, b: f"{sg((a / b - 1) * 100, 1)} %" if b else "–"
    pc = lambda a, b, d=1: f"{nf(a / b * 100, d)} %"
    n0 = lambda x: nf(x, 0)
    # --- población
    por = {x[0]: x for x in POB["serie"]}
    u = por[POB["fecha"]]; an = int(POB["fecha"][:4])
    hace1, hace10 = por[f"{an - 1}-01-01"], por[f"{an - 10}-01-01"]
    N = POB["nacionalidad"]; ex = N["serie"][-1]; mv = POB["movimiento"][-1]; ev = POB["esperanza"][-1]; es = POB["estructura"][-1]
    p3 = N["paises"][:3]
    fd = fecha_es(POB["fecha"])
    resp = (f"España tenía <b>{n0(u[1])} habitantes</b> el {fd}: {n0(u[3])} mujeres ({pc(u[3], u[1])}) y {n0(u[2])} hombres. Son {n0(u[1] - hace1[1])} más que un año antes. "
            f"El {nf(ex[2], 1)} % tiene nacionalidad extranjera ({n0(ex[1])} personas). Fuente: INE, Estadística Continua de Población.")
    ficha_demografica("poblacion", "Población de España: habitantes, sexo, edad y nacionalidades | Brújula",
        f"España tiene {n0(u[1])} habitantes a {fd}. Evolución desde 1971, mujeres y hombres, edad, nacionalidades, nacimientos y muertes.",
        f"Datos a {fd}", resp,
        [("Datos clave", tabla_html(["Dato", "Valor"], [("Habitantes", n0(u[1])), ("Mujeres", f"{n0(u[3])} ({pc(u[3], u[1])})"), ("Hombres", f"{n0(u[2])} ({pc(u[2], u[1])})"),
            ("Variación en 1 año", vp(u[1], hace1[1])), ("Variación en 10 años", vp(u[1], hace10[1])), ("65 años o más", f"{nf(es[2], 1)} %"), ("Menores de 15 años", f"{nf(es[1], 1)} %"),
            (f"Nacimientos ({mv[0]})", n0(mv[1])), (f"Defunciones ({mv[0]})", n0(mv[2])), (f"Esperanza de vida ({ev[0]})", f"{nf(ev[1], 1)} años (mujeres {nf(ev[3], 1)}; hombres {nf(ev[2], 1)})")])),
         ("Evolución desde 1971", tabla_html(["1 de enero", "Habitantes", "Mujeres", "Hombres"], [(a, n0(por[f"{a}-01-01"][1]), n0(por[f"{a}-01-01"][3]), n0(por[f"{a}-01-01"][2]))
            for a in [1971, 1981, 1991, 2001, 2011, *range(an - 5, an + 1)]])),
         ("Nacionalidades extranjeras más numerosas", tabla_html(["Nacionalidad", "Personas", "% de extranjeros", "En 10 años"], [(x["n"], n0(x["t"]), pc(x["t"], ex[1]), vp(x["t"], x["hace10"])) for x in N["paises"][:15]]))],
        [("¿Cuántos extranjeros viven en España?", f"El {fd} vivían en España {n0(ex[1])} personas de nacionalidad extranjera, el {nf(ex[2], 1)} % de la población. Las nacionalidades más numerosas son {p3[0]['n']} ({n0(p3[0]['t'])}), {p3[1]['n']} ({n0(p3[1]['t'])}) y {p3[2]['n']} ({n0(p3[2]['t'])})."),
         ("¿Nacen o mueren más personas en España?", f"En {mv[0]} hubo {n0(mv[1])} nacimientos y {n0(mv[2])} defunciones: una diferencia de {n0(mv[1] - mv[2])} personas. La población {'crece por la inmigración' if mv[1] < mv[2] and u[1] > hace1[1] else 'varía además por las migraciones'}."),
         ("¿Hay más hombres o mujeres en España?", f"Hay más mujeres: {n0(u[3])} frente a {n0(u[2])} hombres, es decir, {n0(u[3] - u[2])} más.")],
        "Población residente según la Estadística Continua de Población del INE (tablas 56934 y 56936). Nacimientos y defunciones: INE, Movimiento Natural de la Población. Esperanza de vida: Eurostat. "
        "La nacionalidad no es lo mismo que el país de nacimiento: quien obtiene la nacionalidad española deja de contar como extranjero.",
        "/brujula/poblacion/", "poblacion.json", fd, "Población")
    # --- causas de muerte
    a = MOR["anio"]; T = MOR["total"]; t = T["t"][-1]; C = MOR["capitulos"]
    resp = (f"En {a} murieron en España <b>{n0(t)} personas</b>. La primera causa fueron los tumores" if C[0]["n"] == "Tumores" else f"En {a} murieron en España <b>{n0(t)} personas</b>. La primera causa fue: {C[0]['n'].lower()}")
    resp += (f" ({n0(C[0]['t'])} muertes, el {pc(C[0]['t'], t)}), seguida de las enfermedades del {C[1]['n'].lower()} ({n0(C[1]['t'])}, el {pc(C[1]['t'], t)}) y del {C[2]['n'].lower()} ({n0(C[2]['t'])}, el {pc(C[2]['t'], t)}). "
             "Fuente: INE, Estadística de Defunciones según la Causa de Muerte.")
    top = lambda s: max(C, key=lambda x: x[s])
    ficha_demografica("causas-de-muerte", f"Causas de muerte en España en {a}: tumores, corazón y más | Brújula",
        f"En {a} murieron {n0(t)} personas en España. Principales causas de muerte por sexo y evolución, con datos del INE.",
        f"Año {a}, datos {MOR['estado']}", resp,
        [("Grandes grupos de causas", tabla_html(["Causa", "Muertes", "% del total", "Hombres", "Mujeres"], [(x["n"], n0(x["t"]), pc(x["t"], t), n0(x["h"]), n0(x["m"])) for x in C])),
         ("Causas concretas más frecuentes", tabla_html(["Causa", "Muertes", "En 1 año", "En 10 años"], [(x["n"], n0(x["t"]), vp(x["t"], x["hace1"]), vp(x["t"], x["hace10"])) for x in MOR["especificas"]])),
         ("Muertes por año", tabla_html(["Año", "Muertes", "Por 100.000 habitantes"], [(MOR["anios"][i], n0(T["t"][i]), nf(T["tasa"][i], 0)) for i in range(len(MOR["anios"]) - 11, len(MOR["anios"]))]))],
        [("¿Mueren de lo mismo los hombres y las mujeres?", f"No del todo. El grupo de causas más frecuente en los hombres fue {top('h')['n'].lower()} ({n0(top('h')['h'])} muertes) y en las mujeres, {top('m')['n'].lower()} ({n0(top('m')['m'])})."),
         ("¿A qué edad se producen más muertes?", f"El {pc(MOR['edad_total'][-1], t)} de las muertes de {a} fueron de personas de 85 años o más.")],
        "Estadística de Defunciones según la Causa de Muerte del INE, lista reducida (tabla 7947). Cada muerte se asigna a una sola causa, la que inició el proceso. La tabla de causas concretas no incluye categorías residuales («otros…», «resto de…»). "
        "En 1999 la clasificación pasó de CIE-9 a CIE-10, por lo que algunas causas no son del todo comparables con años anteriores.",
        "/brujula/mortalidad/", "mortalidad.json", f"año {a}", "Causas de muerte")
    # --- virus
    V = MOR["virus"]; A = MOR["anios"]; NV = {"gripe": "Gripe", "covid": "COVID-19", "hepatitis": "Hepatitis víricas", "vih": "VIH/sida", "neumonia": "Neumonía (cualquier origen)"}
    c = {k: V[k]["serie"][-1] for k in V}; h = MOR["hantavirus"]
    mx = lambda k: A[V[k]["serie"].index(max(V[k]["serie"]))]
    record = ", la cifra más alta desde 1980" if mx("gripe") == a else ""
    cuatro = c["gripe"] + c["covid"] + c["hepatitis"] + c["vih"]
    resp = (f"En {a} murieron en España <b>{n0(c['gripe'])} personas por gripe</b>{record}, y {n0(c['covid'])} por COVID-19. El VIH/sida causó {n0(c['vih'])} muertes y las hepatitis víricas, {n0(c['hepatitis'])}. "
            f"Los cuatro suman el {pc(cuatro, t)} de todas las muertes. Son muertes certificadas: el impacto real de la gripe es mayor. Fuente: INE.")
    ficha_demografica("muertes-por-virus", f"Muertes por gripe, COVID-19 y otros virus en España ({a}) | Brújula",
        f"Muertes por virus en España en {a}: {n0(c['gripe'])} por gripe y {n0(c['covid'])} por COVID-19. Evolución, edad y datos de VIH, hepatitis y hantavirus.",
        f"Año {a}, datos {MOR['estado']}", resp,
        [("Comparación entre virus", tabla_html(["Virus", "Muertes", "% del total", "Hombres", "Mujeres", "Año con más muertes"], [(NV[k], n0(c[k]), pc(c[k], t, 2), n0(V[k]["h"]), n0(V[k]["m"]), f"{mx(k)} ({n0(max(V[k]['serie']))})") for k in NV])),
         ("Evolución anual", tabla_html(["Año", "Gripe", "COVID-19", "Hepatitis víricas", "VIH/sida"], [(A[i], *(n0(V[k]["serie"][i]) for k in ("gripe", "covid", "hepatitis", "vih"))) for i in range(len(A) - 11, len(A))])),
         ("Hantavirus", f'<p>El INE no publica el hantavirus por separado. En el brote de 2026 en un crucero hubo {h["casos"]} casos y {h["fallecidos"]} muertes en todo el mundo. En España se confirmaron {h["casos_espana"]} casos, ambos dados de alta, y ninguna muerte, '
                        f'según el <a href="{E(h["url"])}" rel="nofollow noopener">informe final del Ministerio de Sanidad</a> ({fecha_es(h["fecha"])}).</p>')],
        [("¿Mata más la gripe o la COVID-19?", f"En {a}, la {'gripe' if c['gripe'] > c['covid'] else 'COVID-19'}: {n0(c['gripe'])} muertes por gripe y {n0(c['covid'])} por COVID-19. En {mx('covid')}, la COVID-19 causó {n0(max(V['covid']['serie']))}."),
         ("¿A qué edad mueren más personas por gripe?", f"El {pc(V['gripe']['edad'][-1], c['gripe'])} de las muertes por gripe de {a} fueron de personas de 85 años o más."),
         ("¿Cuántas personas han muerto por hantavirus en España?", f"En el brote de 2026 no murió nadie en España: hubo {h['casos_espana']} casos confirmados y ambos recibieron el alta. El INE no publica una serie propia de muertes por hantavirus.")],
        "Estadística de Defunciones según la Causa de Muerte del INE (tabla 7947). Solo cuentan las muertes cuya causa básica fue ese virus. Cuando la gripe agrava otra enfermedad, la muerte suele asignarse a esa otra causa, de modo que estas cifras son un mínimo. "
        "COVID-19 suma virus identificado, virus sospechoso y síndrome inflamatorio asociado; VIH suma sida y VIH+. La neumonía puede ser vírica o bacteriana y se muestra solo como contexto. La lista reducida del INE no separa el virus respiratorio sincitial, el del Nilo Occidental ni el sarampión.",
        "/brujula/virus/", "mortalidad.json", f"año {a}", "Muertes por virus")


# ------------------------------------------------------------------ Empresas del IBEX
EST = {"oportunidad": "en caída profunda con señales de giro (cribado técnico de Brújula)",
       "vigilancia": "en caída profunda, sin señales de giro suficientes (cribado técnico de Brújula)",
       "normal": "sin señal en el cribado técnico de Brújula"}


# ------------------------------------------------------------------ Trabajadores, autónomos y paro (datos de build_trabajadores.py)
def fichas_trabajadores():
    n0 = lambda x: nf(x, 0)
    s0 = lambda x: ("+" if x > 0 else "") + n0(x)
    pc = lambda a, b, d=1: f"{nf(a / b * 100, d)} %"
    vp = lambda a, b: f"{sg((a / b - 1) * 100, 1)} %"
    mes = lambda m: f"{MESES[int(m[5:]) - 1]} de {m[:4]}"
    mas = lambda a, b: f"{n0(abs(a - b))} {'más' if a > b else 'menos'}"
    A, P, EP = TRA["afiliacion"], TRA["paro"], TRA["epa"]["serie"]
    s, q = {x[0]: x for x in A["serie"]}, {x[0]: x for x in P["serie"]}
    antes = lambda d, m, k: d[f"{int(m[:4]) - k}{m[4:]}"]
    u, p, e = A["serie"][-1], P["serie"][-1], EP[-1]
    a1, a10, p1, p10 = antes(s, u[0], 1), antes(s, u[0], 10), antes(q, p[0], 1), antes(q, p[0], 10)
    fm, fp, mm = mes(u[0]), mes(p[0]), u[0][5:]
    trim = f"{e[0][5:]}.º trimestre de {e[0][:4]}"
    sx, ax, grupo = A["sexo"], A["autonomos_sexo"], ("Empleo", "empleo")
    anual = lambda d, m: [x for k, x in sorted(d.items(), reverse=True) if k[5:] == m[5:]]
    mx, pmx = max(A["serie"], key=lambda x: x[1]), max(P["serie"], key=lambda x: x[1])
    nota_doble = "Una persona con dos empleos en regímenes o empresas distintas puede contar más de una vez. "
    # --- trabajadores
    resp = (f"España tenía <b>{n0(u[1])} trabajadores afiliados</b> a la Seguridad Social de media en {fm}, {mas(u[1], a1[1])} que un año antes ({vp(u[1], a1[1])}). "
            f"De ellos, {n0(u[3])} son autónomos ({pc(u[3], u[1])}). Fuente: Tesorería General de la Seguridad Social.")
    nom = ["Régimen General", "Autónomos", "Asalariados del campo", "Empleadas de hogar", "Mar y carbón"]
    ficha_demografica("trabajadores", "Trabajadores en España: afiliados a la Seguridad Social por régimen, sector y comunidad | Brújula",
        f"España tiene {n0(u[1])} trabajadores afiliados en {fm}. Evolución desde 2001, autónomos, edad, sexo, sectores y comunidades.",
        f"Datos de {fm}", resp,
        [("Afiliados por régimen", tabla_html(["Régimen", "Afiliados", "% del total", "En 1 año", "En 10 años"], [(t, n0(u[i]), pc(u[i], u[1]), vp(u[i], a1[i]), vp(u[i], a10[i])) for i, t in enumerate(nom, 2)] + [("Total", n0(u[1]), "100 %", vp(u[1], a1[1]), vp(u[1], a10[1]))])),
         ("Hombres, mujeres y edad", tabla_html(["Edad", "Total", "Hombres", "Mujeres"], [(f"{x[0]} años" if "más" not in x[0] else "65 años o más", n0(x[1] + x[2]), n0(x[1]), n0(x[2])) for x in A["edad"]])),
         ("Sectores con más trabajadores", tabla_html(["Sector", "Afiliados", "De ellos, autónomos"], [(x[0], n0(x[1]), n0(x[2])) for x in A["sectores"][:12]]) + "<p>Solo Régimen General y autónomos; no incluye los sistemas especiales agrario y de empleados de hogar.</p>"),
         ("Por comunidad autónoma", tabla_html(["Comunidad", "Afiliados", "En 1 año"], [(c["n"], n0(c["t"]), vp(c["t"], c["hace1"])) for c in A["ccaa"]])),
         (f"Evolución ({MESES[int(mm) - 1]} de cada año)", tabla_html(["Año", "Afiliados", "Régimen General", "Autónomos"], [(x[0][:4], n0(x[1]), n0(x[2]), n0(x[3])) for x in anual(s, u[0])]))],
        [("¿Cuál es el máximo de afiliados a la Seguridad Social?", f"El mes con más afiliados de la serie, que empieza en 2001, es {mes(mx[0])}, con {n0(mx[1])} de media."),
         ("¿Trabajan más hombres o mujeres en España?", f"En {fm} había {n0(sx['h'])} hombres afiliados y {n0(sx['m'])} mujeres: ellas son el {pc(sx['m'], sx['h'] + sx['m'])} del total."),
         ("¿Cuántas personas trabajan según la EPA?", f"La Encuesta de Población Activa del INE estima {n0(e[1])} ocupados en el {trim}, con una tasa de empleo del {nf(e[2])} %. No coincide con la afiliación porque es una encuesta y cuenta a cada persona una sola vez."),
         ("¿Cuántos trabajadores tienen contrato temporal?", f"El {nf(e[4], 1)} % de los asalariados tenía contrato temporal en el {trim}, según la EPA.")],
        "Afiliados medios en alta de la Tesorería General de la Seguridad Social, sin ajuste estacional. " + nota_doble + "Los autónomos incluyen a los del campo. Los asalariados del campo y las empleadas de hogar pertenecen al Régimen General desde 2012, pero se muestran aparte.",
        "/brujula/trabajadores/", "trabajadores.json", fm, "Trabajadores", grupo)
    # --- autónomos
    ca = sorted(A["ccaa"], key=lambda c: -c["aut"])
    sa = sorted(A["sectores"], key=lambda x: -x[2])
    resp = (f"En España había <b>{n0(u[3])} autónomos</b> afiliados a la Seguridad Social de media en {fm}, {mas(u[3], a1[3])} que un año antes ({vp(u[3], a1[3])}). "
            f"Son el {pc(u[3], u[1])} de todos los afiliados. Fuente: Tesorería General de la Seguridad Social.")
    mxa = max(A["serie"], key=lambda x: x[3])
    ficha_demografica("autonomos", "Autónomos en España: cuántos hay, sectores y comunidades | Brújula",
        f"España tiene {n0(u[3])} autónomos en {fm}. Evolución desde 2001, hombres y mujeres, sectores y comunidades autónomas.",
        f"Datos de {fm}", resp,
        [("Datos clave", tabla_html(["Dato", "Valor"], [("Autónomos", n0(u[3])), ("% de los afiliados", pc(u[3], u[1])), ("Variación en 1 año", f"{s0(u[3] - a1[3])} ({vp(u[3], a1[3])})"), ("Variación en 10 años", f"{s0(u[3] - a10[3])} ({vp(u[3], a10[3])})"),
            ("Hombres", f"{n0(ax['h'])} ({pc(ax['h'], ax['h'] + ax['m'])})"), ("Mujeres", f"{n0(ax['m'])} ({pc(ax['m'], ax['h'] + ax['m'])})"), ("Máximo de la serie", f"{n0(mxa[3])} ({mes(mxa[0])})")])),
         ("Sectores con más autónomos", tabla_html(["Sector", "Autónomos", "% de los autónomos", "% del sector"], [(x[0], n0(x[2]), pc(x[2], u[3]), pc(x[2], x[1])) for x in sa[:12]])),
         ("Autónomos por comunidad", tabla_html(["Comunidad", "Autónomos", "% de sus afiliados", "En 1 año"], [(c["n"], n0(c["aut"]), pc(c["aut"], c["t"]), vp(c["aut"], c["aut_hace1"])) for c in ca])),
         (f"Evolución ({MESES[int(mm) - 1]} de cada año)", tabla_html(["Año", "Autónomos", "% de los afiliados"], [(x[0][:4], n0(x[3]), pc(x[3], x[1])) for x in anual(s, u[0])]))],
        [("¿Qué comunidad tiene más autónomos?", f"{ca[0]['n']}, con {n0(ca[0]['aut'])}, seguida de {ca[1]['n']} ({n0(ca[1]['aut'])}) y {ca[2]['n']} ({n0(ca[2]['aut'])})."),
         ("¿En qué sector hay más autónomos?", f"El sector con más autónomos es {sa[0][0].lower()}, con {n0(sa[0][2])}, seguido de {sa[1][0].lower()} ({n0(sa[1][2])}) y {sa[2][0].lower()} ({n0(sa[2][2])})."),
         ("¿Cuántas mujeres son autónomas?", f"{n0(ax['m'])}, el {pc(ax['m'], ax['h'] + ax['m'])} de los autónomos.")],
        "Afiliados medios en alta de la Tesorería General de la Seguridad Social, sin ajuste estacional. Incluye el Régimen Especial de Trabajadores Autónomos (RETA) y su sistema especial agrario (SETA); hasta 2007 se suman los autónomos del antiguo Régimen Agrario para que la serie sea continua. No incluye a los trabajadores del mar por cuenta propia. "
        "En sectores, el porcentaje compara con la suma de Régimen General y autónomos, sin el sistema especial agrario.",
        "/brujula/trabajadores/", "trabajadores.json", fm, "Autónomos", grupo)
    # --- paro registrado
    ed, se = P["edad"], P["sectores"]
    resp = (f"En España había <b>{n0(p[1])} parados registrados</b> en las oficinas de empleo en {fp}, {mas(p[1], p1[1])} que un año antes ({vp(p[1], p1[1])}). "
            f"El {pc(p[3], p[1])} son mujeres. Según la EPA, la tasa de paro es del {nf(e[3])} % ({trim}). Fuentes: SEPE e INE.")
    ficha_demografica("paro-registrado", "Paro registrado en España: cuántos parados hay, edad y sectores | Brújula",
        f"España tiene {n0(p[1])} parados registrados en {fp}. Evolución desde 2001, hombres y mujeres, edad y sectores, con datos del SEPE.",
        f"Datos de {fp}", resp,
        [("Datos clave", tabla_html(["Dato", "Valor"], [("Paro registrado", n0(p[1])), ("Variación en 1 año", f"{s0(p[1] - p1[1])} ({vp(p[1], p1[1])})"), ("Variación en 10 años", f"{s0(p[1] - p10[1])} ({vp(p[1], p10[1])})"),
            ("Hombres", f"{n0(p[2])} ({pc(p[2], p[1])})"), ("Mujeres", f"{n0(p[3])} ({pc(p[3], p[1])})"), ("Menores de 25 años", f"{n0(p[4])} ({pc(p[4], p[1])})"), ("Máximo de la serie", f"{n0(pmx[1])} ({mes(pmx[0])})")])),
         ("Parados por edad", tabla_html(["Edad", "Personas", "% del total"], [(f"{x[0]} años".replace(" o más años", " años o más"), n0(x[1]), pc(x[1], p[1])) for x in ed])),
         ("Parados por sector", tabla_html(["Sector del último empleo", "Personas", "% del total"], [(x[0], n0(x[1]), pc(x[1], p[1])) for x in se])),
         (f"Evolución ({MESES[int(p[0][5:]) - 1]} de cada año)", tabla_html(["Año", "Total", "Hombres", "Mujeres"], [(x[0][:4], n0(x[1]), n0(x[2]), n0(x[3])) for x in anual(q, p[0])]))],
        [("¿Cuándo hubo más paro en España?", f"El máximo de la serie, que empieza en 2001, es de {mes(pmx[0])}, con {n0(pmx[1])} parados registrados."),
         ("¿Por qué el paro registrado y el de la EPA son distintos?", 'El paro registrado cuenta a quienes están inscritos como demandantes en las oficinas de empleo y cumplen unos criterios legales. La EPA es una encuesta del INE que cuenta a quien no trabaja, busca empleo y puede empezar. Más en la <a href="/brujula/fichas/indicador/paro-epa/">ficha de la tasa de paro</a>.'),
         ("¿Hay más paro entre hombres o mujeres?", f"En {fp} había {n0(p[3])} mujeres y {n0(p[2])} hombres en paro registrado: ellas son el {pc(p[3], p[1])}.")],
        "Paro registrado del Servicio Público de Empleo Estatal (SEPE) el último día de cada mes, sin ajuste estacional. Los datos anteriores a mayo de 2005 están reconstruidos por el SEPE. No incluye a los fijos discontinuos en periodo de inactividad ni a otros demandantes que la norma excluye. Tasa de paro: INE, Encuesta de Población Activa.",
        "/brujula/trabajadores/", "trabajadores.json", fp, "Paro registrado", grupo)


def ficha_empresa(e, ranking, medias):
    ruta = f"empresa/{e['slug']}/"
    url = f"{BASE}/brujula/fichas/{ruta}"
    fd = fecha_es(ibex["fechaDatos"])
    h1 = f"¿Cuánto cotiza {e['nombre']} y cómo le va en bolsa?"
    pos = ranking[e["ticker"]]
    media_sec = medias[e["sector"]]
    resp = (f"{e['nombre']} (ticker {e['ticker']}, sector {E(e['sector'])}) cerró el {fd} a <b>{nf(e['precio'])} €</b>: {sg(e['d1'])} % en la sesión, "
            f"{sg(e['ytd'], 1)} % en lo que va de año y {sg(e['a1'], 1)} % en 12 meses. Cotiza un {nf(abs(e['caida']), 1)} % por debajo de su máximo de 52 semanas. "
            f"Fuente: Yahoo Finance (cierre diario), indicadores calculados por Brújula.")
    filas = [("Precio de cierre", f"{nf(e['precio'])} €"), ("1 día", f"{sg(e['d1'])} %"), ("1 mes", f"{sg(e['m1'])} %"), ("6 meses", f"{sg(e['m6'])} %"),
             ("En el año", f"{sg(e['ytd'], 1)} %"), ("12 meses", f"{sg(e['a1'], 1)} %"), ("Distancia al máximo de 52 semanas", f"{nf(e['caida'], 1)} %"),
             ("RSI (14 sesiones)", nf(e["rsi"], 1)), ("Media móvil 50 sesiones", f"{nf(e['sma50'])} €"), ("Media móvil 200 sesiones", f"{nf(e['sma200'])} €"),
             ("Posición por rentabilidad anual en el IBEX", f"{pos} de 35"), ("Sector", e["sector"])]
    tabla = "<table><tbody>" + "".join(f"<tr><td>{E(a)}</td><td style='text-align:left'>{E(b)}</td></tr>" for a, b in filas) + "</tbody></table>"
    ix = ibex["indice"]
    ctx = (f"<h2>Frente al mercado y a su sector</h2><p>En lo que va de año, {E(e['nombre'])} acumula {sg(e['ytd'], 1)} % frente a {sg(ix['ytd'], 1)} % del IBEX 35 y "
           f"{sg(media_sec['ytd'], 1)} % de media de las {media_sec['n']} empresas del sector {E(e['sector'])} en el índice. En 12 meses: {sg(e['a1'], 1)} % frente a {sg(ix['a1'], 1)} % del IBEX.</p>")
    senal = (f"<h2>Cribado técnico de Brújula</h2><p>Estado: {EST[e['estado']]}. El cribado marca las empresas que han caído al menos un 25 % desde su máximo de 52 semanas "
             f"y busca las primeras señales de giro (mínimo reciente, rebote, RSI, medias móviles). Es una herramienta de análisis técnico, <b>no una recomendación de compra ni de venta</b>.</p>")
    pares = [(f"¿A cuánto cotiza {e['nombre']}?", resp),
             (f"¿Cuánto ha subido o bajado {e['nombre']} este año?", f"{E(e['nombre'])} acumula {sg(e['ytd'], 1)} % en el año según el cierre del {fd} (IBEX 35: {sg(ix['ytd'], 1)} %). Fuente: Yahoo Finance.")]
    cuerpo = (f'<p class="meta">Cierre del {fd} · ficha actualizada el {fecha_es(FECHA)}</p><p class="ans">{resp}</p><h2>Datos clave</h2>{tabla}{ctx}{senal}'
              f'{faq_html(pares)}{cita(h1, ruta, ibex["fechaDatos"])}'
              '<h2>Datos abiertos</h2><p>Todas las empresas del IBEX en JSON: <a href="/brujula/data/ibex.json">/brujula/data/ibex.json</a>.</p>')
    bc, bcl = migas(("Empresas del IBEX 35", "/brujula/fichas/#ibex"), (e["nombre"], None))
    desc = f"{e['nombre']} ({e['ticker']}) cotiza a {nf(e['precio'])} €: {sg(e['ytd'], 1)} % en el año y {sg(e['a1'], 1)} % en 12 meses. Comparativa con el IBEX 35 y su sector."
    corp = {"@context": "https://schema.org", "@type": "Corporation", "name": e["nombre"], "tickerSymbol": f"BME:{e['ticker']}", "industry": e["sector"], "url": url}
    ld = [articulo(url, h1, desc, {"@type": "Corporation", "name": e["nombre"], "tickerSymbol": f"BME:{e['ticker']}"}), bcl, faq_ld(pares), corp]
    pagina(ruta, f"{e['nombre']} ({e['ticker']}): cotización, rentabilidad y tendencia | Brújula", desc, h1, cuerpo, ld, bc)


# ------------------------------------------------------------------ Grandes empresas por facturación
GE = J(D / "empresas.json") if (D / "empresas.json").exists() else None
VERBO = {"cifra_negocios": "facturó", "ingresos": "tuvo unos ingresos de", "margen_bruto": "obtuvo un margen bruto de", "primas": "ingresó en primas"}
TIPO_ES = {"cifra_negocios": "Cifra de negocios", "ingresos": "Ingresos", "margen_bruto": "Margen bruto", "primas": "Primas"}
PROP_ES = {"cotizada": "Cotizada", "familiar": "Familiar", "publica": "Pública", "filial_extranjera": "Filial de multinacional", "cooperativa": "Cooperativa", "mutua": "Mutua", "otra": "Otra"}


def url_ok(u):
    return isinstance(u, str) and u.startswith(("http://", "https://"))


def ficha_gran_empresa(e):
    ruta = f"gran-empresa/{e['slug']}/"
    url = f"{BASE}/brujula/fichas/{ruta}"
    n_ = e["nombre"]
    f = e["facturacion_meur"]
    tipo = e.get("tipo_cifra", "ingresos")
    detalle = e.get("tipo_cifra_detalle") or TIPO_ES.get(tipo, tipo)
    ej = e.get("ejercicio", "")
    h1 = f"¿Cuánto factura {n_}?"
    var = e.get("variacion_pct")
    vtxt = "" if var is None else f", un {nf(abs(var), 1)} % {'más' if var > 0 else 'menos'} que el ejercicio anterior" if var != 0 else ", igual que el ejercicio anterior"
    rn, emp, pe = e.get("resultado_neto_meur"), e.get("empleados"), e.get("pct_espana")
    docs = ", ".join(dict.fromkeys(E(x.get("documento") or "documento") for x in e.get("fuentes", []) if url_ok(x.get("url")) and x.get("campo") != "sede"))
    resp = (f"{E(n_)} {VERBO.get(tipo, 'registró')} <b>{nf(f, 0)} millones de euros</b> en el ejercicio {E(ej)} ({E(detalle)}){vtxt}. "
            f"Ocupa el puesto {e['rank']} de {GE['n_ranking']} en el ranking de Brújula, que no es exhaustivo. "
            + (f"Resultado neto: {nf(rn, 0)} millones de euros. " if rn is not None else "")
            + (f"Plantilla: {nf(emp, 0)} personas. " if emp else "")
            + (f"El {nf(pe, 0)} % de la cifra procede de España. " if pe is not None else "")
            + f"Fuente: {docs}.")
    filas = [("Facturación", f"{nf(f, 0)} M€"), ("Tipo de cifra", detalle), ("Ejercicio", f"{ej} (cierre {fecha_es(e['fecha_cierre'])})" if e.get("fecha_cierre") else ej),
             ("Perímetro", e.get("perimetro", "–")), ("Variación interanual", "–" if var is None else f"{sg(var, 1)} %"),
             ("Resultado neto", "–" if rn is None else f"{nf(rn, 0)} M€"), ("Margen neto sobre ventas", "–" if e.get("margen_neto_pct") is None else f"{nf(e['margen_neto_pct'], 1)} %"),
             ("Empleados", "–" if not emp else nf(emp, 0)), ("Facturación por empleado", "–" if not e.get("facturacion_por_empleado_keur") else f"{nf(e['facturacion_por_empleado_keur'], 0)} miles de €"),
             ("% de la cifra en España", "–" if pe is None else f"{nf(pe, 0)} %"), ("Sector", e.get("sector_grupo", e["sector"])), ("Actividad", e["sector"]),
             ("Sede", ", ".join(x for x in [e.get("sede_municipio"), e.get("sede_ccaa")] if x) or "–"), ("Propiedad", PROP_ES.get(e["propiedad"], e["propiedad"])),
             ("Posición en el ranking", f"{e['rank']} de {GE['n_ranking']}")]
    if e.get("ticker"):
        filas.append(("Ticker (BME)", e["ticker"]))
    filas.append(("Base documental de la facturación", "Nota de resultados de la empresa (no son las cuentas anuales auditadas)" if e.get("base_documental") == "nota_prensa" else "Informe anual o cuentas"))
    tabla = "<table><tbody>" + "".join(f"<tr><td>{E(a)}</td><td style='text-align:left'>{E(str(b))}</td></tr>" for a, b in filas) + "</tbody></table>"
    fu = "".join(f'<li><a href="{E(x["url"])}" rel="nofollow noopener">{E(x.get("documento") or x["url"])}</a>'
                 f' ({E(str(x.get("campo", "")))}{", p. " + E(str(x["pagina"])) if x.get("pagina") else ""})</li>' for x in e.get("fuentes", []) if url_ok(x.get("url")))
    cuerpo = f'<p class="meta">Ejercicio {E(ej)} · ficha actualizada el {fecha_es(FECHA)}</p><p class="ans">{resp}</p><h2>Datos clave</h2>{tabla}'
    if e.get("ibex_slug"):
        cuerpo += f'<p>{E(n_)} cotiza en el IBEX 35: consulta su <a href="/brujula/fichas/empresa/{e["ibex_slug"]}/">ficha bursátil</a>.</p>'
    if e.get("notas"):
        cuerpo += f"<h2>Notas sobre los datos</h2><p>{E(e['notas'])}</p>"
    cuerpo += f"<h2>Fuentes</h2><ul>{fu}</ul>"
    pares = [(h1, resp)]
    if emp:
        pares.append((f"¿Cuántos empleados tiene {n_}?", f"{E(n_)} tenía {nf(emp, 0)} empleados en el ejercicio {E(ej)} según su documentación oficial."))
    if rn is not None:
        pares.append((f"¿Qué resultado obtuvo {n_}?", f"En el ejercicio {E(ej)}, {E(n_)} obtuvo un resultado neto de {nf(rn, 0)} millones de euros."))
    cuerpo += faq_html(pares) + cita(h1, ruta, f"ejercicio {ej}")
    cuerpo += '<h2>Datos abiertos</h2><p>Ranking completo en JSON: <a href="/brujula/data/empresas.json">/brujula/data/empresas.json</a>.</p>'
    bc, bcl = migas(("Grandes empresas", "/brujula/fichas/#empresas"), (n_, None))
    desc = f"{n_} facturó {nf(f, 0)} millones de euros en el ejercicio {ej}: puesto {e['rank']} del ranking de Brújula, con resultado, plantilla y fuente de cada cifra."
    org = {"@context": "https://schema.org", "@type": "Corporation" if e.get("ticker") else "Organization", "name": n_, "url": url, "industry": e.get("sector_grupo", e["sector"]),
           "address": {"@type": "PostalAddress", "addressCountry": "ES", **({"addressLocality": e["sede_municipio"]} if e.get("sede_municipio") else {}),
                       **({"addressRegion": e["sede_ccaa"]} if e.get("sede_ccaa") else {})}}
    if e.get("razon_social"):
        org["legalName"] = e["razon_social"]
    if e.get("ticker"):
        org["tickerSymbol"] = f"BME:{e['ticker']}"
    if emp:
        org["numberOfEmployees"] = {"@type": "QuantitativeValue", "value": emp}
    ld = [articulo(url, h1, desc, {"@type": "Organization", "name": n_}), bcl, faq_ld(pares), org]
    pagina(ruta, f"¿Cuánto factura {n_}? Facturación {ej}, resultado y plantilla | Brújula", desc, h1, cuerpo, ld, bc)


# ------------------------------------------------------------------ Patrimonio bursátil de personas y familias
PAT = J(D / "patrimonios.json") if (D / "patrimonios.json").exists() else None


def ficha_persona(p):
    ruta = f"persona/{p['slug']}/"
    url = f"{BASE}/brujula/fichas/{ruta}"
    n_ = p["nombre"]
    h1 = f"¿Cuánto vale el patrimonio bursátil verificable de {n_}?"
    ps = p["participaciones"]
    mayor = ps[0]
    fp = fecha_es(PAT["fecha_precios"])
    resp = (f"Las participaciones de {E(n_)} en {p['n_sociedades']} sociedad{'es' if p['n_sociedades'] != 1 else ''} cotizada{'s' if p['n_sociedades'] != 1 else ''} española{'s' if p['n_sociedades'] != 1 else ''} "
            f"valían <b>{nf(p['total_meur'], 0)} millones de euros</b> al cierre del {fp}. La mayor es {E(mayor['empresa'])} ({nf(mayor['pct'], 2)} % de los derechos de voto, {nf(mayor['valor_meur'], 0)} M€). "
            f"Ocupa el puesto {p['rank']} de {PAT['n_ranking']} en el ranking de Brújula. Es un mínimo verificable, no la fortuna total: no incluye empresas no cotizadas, inmuebles ni liquidez.")
    filas = "".join(
        f"<tr><td>{E(x['empresa'])}</td><td>{E(x.get('ticker') or '–')}</td><td>{nf(x['pct'], 2)} %</td><td style='text-align:left'>{E(x.get('vehiculo') or 'Directa')}</td>"
        f"<td>{nf(x['valor_meur'], 0)}</td><td>{E(x.get('fecha_dato') or '–')}</td></tr>" for x in ps)
    tabla = ("<table><thead><tr><th>Sociedad</th><th>Ticker</th><th>% voto</th><th>Vehículo</th><th>Valor M€</th><th>Fecha del %</th></tr></thead><tbody>" + filas
             + f"<tr><td><b>Total</b></td><td></td><td></td><td></td><td><b>{nf(p['total_meur'], 0)}</b></td><td></td></tr></tbody></table>")
    fu = "".join(
        f'<li>{E(x["empresa"])}: <a href="{E(x["fuente"]["url"])}" rel="nofollow noopener">{E(x["fuente"].get("documento") or x["fuente"]["url"])}</a>'
        f'{", p. " + E(str(x["fuente"]["pagina"])) if x["fuente"].get("pagina") else ""} (participación); '
        + (f'<a href="{E(x["fuente_capital"]["url"])}" rel="nofollow noopener">{E(x["fuente_capital"].get("documento") or "capital social")}</a> (acciones del capital)' if (x.get("fuente_capital") or {}).get("url") else "capital social")
        + f"; precio de cierre {nf(x['precio'], 2)} € ({E(x['fecha_precio'])}), Yahoo Finance.</li>"
        for x in ps if url_ok((x.get("fuente") or {}).get("url")))
    cuerpo = (f'<p class="meta">Precios a {fp} · ficha actualizada el {fecha_es(FECHA)}</p><p class="ans">{resp}</p>'
              f'<p class="warn"><b>Cómo leer esta cifra.</b> Valor = % de derechos de voto × acciones del capital × precio de cierre. Los porcentajes tienen la fecha que figura en la tabla y pueden haber cambiado después. '
              'No es una valoración del patrimonio total de la persona ni una recomendación de inversión.</p>'
              f'<h2>Participaciones en sociedades cotizadas</h2>{tabla}')
    if p.get("roles"):
        cuerpo += "<h2>Cargos públicos en esas sociedades</h2><ul>" + "".join(f"<li>{E(r['empresa'])}: {E(r['rol'])}</li>" for r in p["roles"]) + "</ul>"
    if p.get("nacionalidad_o_residencia"):
        cuerpo += f"<p>Dato recogido en la documentación oficial: {E(p['nacionalidad_o_residencia'])}.</p>"
    if p.get("no_cotizadas"):
        cuerpo += ("<h2>Otras participaciones sin valoración de mercado</h2><ul>" + "".join(
            f"<li>{E(x['empresa'])}{' (' + nf(x['pct_total'], 1) + ' %)' if x.get('pct_total') is not None else ''}{', a través de ' + E(x['vehiculo']) if x.get('vehiculo') else ''}</li>" for x in p["no_cotizadas"])
            + "</ul><p>No se suman al total porque no cotizan y no hay un precio de mercado verificable.</p>")
    if p.get("notas"):
        cuerpo += "<h2>Notas sobre los datos</h2><ul>" + "".join(f"<li>{E(x)}</li>" for x in p["notas"]) + "</ul>"
    cuerpo += f"<h2>Fuentes</h2><ul>{fu}</ul>"
    pares = [(h1, resp),
             (f"¿Cuál es la mayor participación de {n_}?", f"La mayor participación bursátil verificable de {E(n_)} es la de {E(mayor['empresa'])}: {nf(mayor['pct'], 2)} % de los derechos de voto, valorada en {nf(mayor['valor_meur'], 0)} millones de euros al cierre del {fp}."),
             ("¿Es esta la fortuna total?", "No. Es el patrimonio bursátil verificable: solo suma participaciones en sociedades cotizadas españolas con su documento oficial. No incluye empresas no cotizadas, inmuebles ni liquidez.")]
    cuerpo += faq_html(pares) + cita(h1, ruta, f"precios a {PAT['fecha_precios']}")
    cuerpo += ('<h2>Rectificación</h2><p>Si detectas un error en alguna cifra o en una fecha, puedes solicitar su revisión a través de la <a href="' + BASE + '/sobre-mi">página del autor</a>; '
               'se corregirá con la fuente oficial. Brújula solo publica tenencias accionariales y cargos públicos, no datos de vida privada.</p>'
               '<h2>Datos abiertos</h2><p>Ranking completo en JSON: <a href="/brujula/data/patrimonios.json">/brujula/data/patrimonios.json</a>.</p>')
    bc, bcl = migas(("Patrimonios", "/brujula/fichas/#patrimonios"), (n_, None))
    desc = f"Patrimonio bursátil verificable de {n_}: {nf(p['total_meur'], 0)} millones de euros en {p['n_sociedades']} cotizadas españolas. Participaciones, fechas y documentos oficiales."
    sujeto = {"@type": "Organization" if p.get("tipo") == "familia" else "Person", "name": n_}
    ld = [articulo(url, h1, desc, sujeto), bcl, faq_ld(pares), {"@context": "https://schema.org", **sujeto, "url": url, "description": f"Accionista en sociedades cotizadas españolas: {', '.join(x['empresa'] for x in ps)}."}]
    pagina(ruta, f"{n_}: patrimonio bursátil verificable y participaciones en cotizadas | Brújula", desc, h1, cuerpo, ld, bc)


# ------------------------------------------------------------------ Metodología e índice
def metodologia():
    ruta = "metodologia/"
    url = f"{BASE}/brujula/fichas/{ruta}"
    fu = macro["fuentes"]
    lista = "".join(f"<li><b>{E(t)}</b>: {E(fu[k])}</li>" for k, t in
                    [("ipc", "Inflación (IPC)"), ("primaRiesgo", "Prima de riesgo"), ("tiposBCE", "Tipos del BCE"), ("euribor", "Euríbor"), ("fed", "Reserva Federal"),
                     ("pib", "PIB"), ("paro", "Paro (EPA)")] if k in fu)
    cuerpo = f"""<p class="meta">Actualizado el {fecha_es(FECHA)}</p>
<p class="ans">Brújula solo publica cifras con fuente identificable y fecha. Los indicadores macro proceden de organismos oficiales (INE, BCE, Eurostat, Reserva Federal) y las cotizaciones del IBEX 35 de Yahoo Finance; todo lo demás se calcula a partir de ahí y se explica en esta página.</p>
<h2>Indicadores macroeconómicos</h2><ul>{lista}</ul>
<p>La comparación con la eurozona usa Eurostat (inflación armonizada, PIB y paro armonizado), que puede diferir del dato nacional por la metodología. Los datos macro se revisan a mano contra la fuente oficial en cada actualización.</p>
<h2>IBEX 35 y empresas</h2>
<p>Precios de cierre diario de Yahoo Finance. Brújula calcula las variaciones a 1 día, 1 mes, 6 meses, en el año y a 12 meses; la distancia al máximo de 52 semanas; el RSI de 14 sesiones y las medias móviles de 50 y 200 sesiones. El workflow se ejecuta cada día hábil tras el cierre y no vuelve a escribir una sesión ya procesada.</p>
<p>El <b>cribado técnico</b> marca como «vigilancia» las empresas con una caída de al menos el 25 % desde su máximo de 52 semanas, mantenida durante meses y bajo su media de 200 sesiones; y como «giro» las que además muestran señales de rebote (mínimo reciente, RSI recuperado desde sobreventa, precio sobre su media de 20 sesiones). Es una herramienta de análisis técnico, no una recomendación.</p>
<p>La composición del IBEX 35 se revisa cuando el comité de BME la modifica (junio y diciembre).</p>
<h2>Oro</h2>
<p>Precio de cierre del futuro del oro en COMEX (GC=F), de Yahoo Finance, en dólares por onza troy. No es el precio al contado ni la referencia de Londres (LBMA). Se convierte a euros con el tipo de cambio de referencia diario del BCE y a gramos dividiendo entre 31,1035; el de 18 quilates es el 75 % del oro puro. La serie une contratos de futuros sucesivos, por lo que puede tener pequeños saltos al cambiar de vencimiento. La comparación con el IBEX 35 (sin dividendos) y con los precios de consumo (IPCA de Eurostat) usa el último cierre de cada mes. Se actualiza de forma automática tras cada sesión, de lunes a viernes, y no usa sesiones sin terminar.</p>
<h2>Población, causas de muerte y virus</h2>
<p>La población, el sexo, la edad y la nacionalidad proceden de la Estadística Continua de Población del INE; los nacimientos y las defunciones, del Movimiento Natural de la Población; y la esperanza de vida, de Eurostat. Las causas de muerte son las de la Estadística de Defunciones según la Causa de Muerte del INE (lista reducida), que asigna a cada muerte una sola causa. Por eso las muertes por gripe u otros virus son un <b>mínimo</b>: cuando el virus agrava otra enfermedad, la muerte suele contarse en esa otra causa. Las tasas dividen las muertes entre la población a 1 de julio, sin ajustar por edad, así que parte de su aumento se debe al envejecimiento. Antes de publicar se comprueba que las sumas por causa, edad y nacionalidad cuadran con los totales oficiales. Los datos del hantavirus son los del informe final del Ministerio de Sanidad. Cada día laborable se comprueba si el INE o Eurostat han actualizado sus tablas y, si hay datos nuevos, se publican de forma automática.</p>
<h2>Trabajadores, autónomos y paro</h2>
<p>Los trabajadores son los afiliados medios de cada mes que publica la Tesorería General de la Seguridad Social, sin ajuste estacional; por eso se comparan con el mismo mes de otros años. Una persona con dos empleos en regímenes o empresas distintas puede contar más de una vez. Para que la serie sea continua desde 2001, los autónomos del campo se cuentan siempre como autónomos, y los asalariados del campo y las empleadas de hogar se muestran aparte aunque desde 2012 estén en el Régimen General. El paro registrado es el del SEPE. Los ocupados, las tasas de empleo y paro y la temporalidad son de la Encuesta de Población Activa del INE. Antes de publicar se comprueba que regímenes, edades, sectores y comunidades suman los totales oficiales.</p>
<h2>Vivienda, energía, cuentas públicas, salarios y sociedad</h2>
<p>Estas fichas usan los mismos datos que los paneles de Brújula y se actualizan con ellos. Cada una indica su fuente y sus límites. Las fuentes son: Ministerio de Vivienda, Banco de España e INE (vivienda); Eurostat y Ember (energía); BOE, Eurostat e IGAE (presupuestos, deuda y comunidades); Seguridad Social (pensiones); Base de Datos Nacional de Subvenciones (ayudas y sindicatos); BOE e INE (salarios); Registro Central de Personal (empleo público); INE y Seguridad Social (inmigración); Eurostat (educación); el registro LEI y el INE (sedes), y Eurostat y Banco Mundial (comparación con la Unión Europea y el G7). La economía sumergida no se puede medir de forma directa: su ficha reúne estimaciones de terceros con su autor y su año. Antes de publicar, los programas comprueban que las sumas cuadran con los totales oficiales y se detienen si no es así.</p>
<h2>Grandes empresas por facturación</h2>
<p>El ranking de grandes empresas es propio y <b>no es exhaustivo</b>: se parte de una lista de empresas candidatas y solo entran las que tienen la facturación respaldada por un documento oficial, por lo que puede haber grandes empresas todavía sin incorporar y su puesto es relativo al conjunto publicado. Se ordena por la facturación consolidada del último ejercicio cerrado, tomada del informe anual, las cuentas anuales o la nota de resultados de cada empresa, con la URL del documento en su ficha (y se indica si la cifra procede de una nota de resultados y no de las cuentas auditadas). Una cifra que solo aparece en medios de comunicación, o que es provisional, no se publica. No se copian rankings de terceros. La cifra es la línea de ventas totales del grupo (cifra de negocios o ingresos); en bancos se usa el margen bruto y en aseguradoras las primas, por lo que no son estrictamente comparables y la ficha indica siempre el tipo de cifra. En filiales de multinacionales se usa el perímetro España publicado. Si una cifra no se puede verificar en un documento, no se publica: la empresa queda fuera del ranking y consta como excluida en los datos abiertos. Los ejercicios no coinciden siempre con el año natural (por ejemplo, Inditex y El Corte Inglés cierran en enero y febrero), y cada ficha indica el ejercicio y su fecha de cierre.</p>
<h2>Patrimonio bursátil de personas y familias</h2>
<p>El ranking de patrimonios es un <b>mínimo verificable</b>, no una lista de las mayores fortunas. Para cada persona o familia se suman sus participaciones en sociedades cotizadas españolas: porcentaje de derechos de voto (directos e indirectos) que figura en el informe anual de gobierno corporativo o en la CNMV, multiplicado por el número de acciones del capital social y por el precio de cierre del último día disponible. Cada participación enlaza con su documento y su fecha. No incluye empresas no cotizadas, inmuebles, liquidez ni deudas, por lo que puede infravalorar mucho los patrimonios con peso fuera de bolsa; los titulares de grandes empresas no cotizadas se listan aparte, sin valoración. Brújula no copia rankings de riqueza de terceros (Forbes, Bloomberg u otros) y no estima valoraciones por múltiplos. Solo se publican tenencias accionariales y cargos públicos, nunca datos de vida privada, y cualquier error puede comunicarse para su corrección.</p>
<h2>Límites</h2><ul>
<li>Las cotizaciones son de cierre, no en tiempo real, y pueden tener retrasos o errores de la fuente.</li>
<li>Un dato macro «preliminar» o «avance» puede revisarse; la ficha lo indica cuando es así.</li>
<li>{NOAS}</li></ul>
<h2>Datos abiertos y cómo citar</h2>
<p>Los datos de las fichas están disponibles en <a href="/brujula/data/macro.json">macro.json</a>, <a href="/brujula/data/ibex.json">ibex.json</a>, <a href="/brujula/data/oro.json">oro.json</a>, <a href="/brujula/data/poblacion.json">poblacion.json</a>, <a href="/brujula/data/mortalidad.json">mortalidad.json</a> y <a href="/brujula/data/trabajadores.json">trabajadores.json</a>; las demás fichas enlazan el suyo. Puedes citarlos con atribución a Brújula (emirodgar.es/brujula) y a la fuente original; cada ficha incluye un bloque «Cómo citar».</p>
<h2>Autor</h2><p><a href="{BASE}/sobre-mi">Emilio Rodríguez García</a>.</p>"""
    bc, bcl = migas(("Metodología", None))
    desc = "De dónde sale cada dato de Brújula, cómo se calculan los indicadores y qué límites tiene."
    pagina(ruta, "Metodología y fuentes de Brújula: de dónde sale cada dato", desc, "Metodología y fuentes de Brújula", cuerpo,
           [articulo(url, "Metodología y fuentes de Brújula", desc, "Brújula"), bcl], bc)


def indice():
    tema = lambda g: [(f[0], f[1]) for f in fichas_temas.FICHAS if f[2][1] == g]
    ind = "".join(f'<li><a href="/brujula/fichas/indicador/{i["slug"]}/">{E(PREGUNTA[i["id"]][0])}</a> — {E(i["title"])}: {valor(i)}</li>' for i in macro["indicadores"])
    emp = "".join(f'<li><a href="/brujula/fichas/empresa/{e["slug"]}/">{E(e["nombre"])}</a> ({E(e["ticker"])}) — {E(e["sector"])}</li>' for e in sorted(ibex["empresas"], key=lambda x: x["nombre"]))
    cuerpo = (f'<p class="ans">Fichas de Brújula con la cifra, su fecha y su fuente: {len(macro["indicadores"])} indicadores macroeconómicos de España, {len(FICHAS_POB + FICHAS_TRA + fichas_temas.FICHAS)} fichas de vivienda, energía, empleo, población y cuentas públicas, y las {len(ibex["empresas"])} empresas del IBEX 35.</p>'
              f'<h2 id="macro">Indicadores macroeconómicos</h2><ul>{ind}</ul>'
              + (f'<h2 id="mercados">Mercados</h2><ul><li><a href="/brujula/fichas/indicador/oro/">¿A cuánto está el oro hoy en euros?</a> — {nf(ORO["eur"]["gramo"])} €/gramo ({fecha_es(ORO["fecha"])})</li></ul>' if ORO else "")
              + ('<h2 id="poblacion">Población</h2><ul>' + "".join(f'<li><a href="/brujula/fichas/indicador/{s}/">{E(q)}</a></li>' for s, q in FICHAS_POB) + "</ul>" if POB and MOR else "")
              + ('<h2 id="empleo">Empleo</h2><ul>' + "".join(f'<li><a href="/brujula/fichas/indicador/{s}/">{E(q)}</a></li>' for s, q in FICHAS_TRA + tema("empleo")) + "</ul>")
              + "".join(f'<h2 id="{g[1]}">{E(g[0])}</h2><ul>' + "".join(f'<li><a href="/brujula/fichas/indicador/{s}/">{E(q)}</a></li>' for s, q in tema(g[1])) + "</ul>" for g in (fichas_temas.VIV, fichas_temas.CUE, fichas_temas.SOC, fichas_temas.UEG))
              + f'<h2 id="ibex">Empresas del IBEX 35</h2><ul>{emp}</ul>'
              + (('<h2 id="empresas">Grandes empresas por facturación</h2><ul>' + "".join(
                  f'<li>{e["rank"]}. <a href="/brujula/fichas/gran-empresa/{e["slug"]}/">{E(e["nombre"])}</a> — {nf(e["facturacion_meur"], 0)} M€ ({E(e.get("ejercicio", ""))})</li>' for e in GE["empresas"]) + "</ul>") if GE else "")
              + (('<h2 id="patrimonios">Patrimonio bursátil de personas y familias</h2><ul>' + "".join(
                  f'<li>{p["rank"]}. <a href="/brujula/fichas/persona/{p["slug"]}/">{E(p["nombre"])}</a> — {nf(p["total_meur"], 0)} M€</li>' for p in PAT["ranking"]) + "</ul>") if PAT else "")
              +
              '<h2>Cómo se elaboran</h2><p>Consulta la <a href="/brujula/fichas/metodologia/">metodología y fuentes</a>.</p>')
    bc = '<a href="/brujula/">Brújula</a> › Fichas'
    desc = "Fichas con datos oficiales de España: economía, vivienda, empleo, salarios, pensiones, deuda y empresas del IBEX 35, con fuente y fecha de cada dato."
    url = f"{BASE}/brujula/fichas/"
    bcl = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": 1, "name": "Brújula", "item": f"{BASE}/brujula/"}, {"@type": "ListItem", "position": 2, "name": "Fichas"}]}
    pagina("", "Fichas de Brújula: economía, vivienda, empleo y empresas de España", desc, "Fichas de Brújula", cuerpo, [articulo(url, "Fichas de Brújula", desc, "Economía de España"), bcl], bc)


def sitemap():
    urls = [(f"{BASE}/brujula/fichas/{r}", f) for r, f in [(r, FECHA) for r in PAGINAS] + IGUALES]
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(
        f"<url><loc>{u}</loc><lastmod>{f}</lastmod></url>\n" for u, f in urls) + "</urlset>\n"
    (OUT / "sitemap.xml").write_text(xml, encoding="utf8")


def sitemap_parcial():
    """Pone la fecha de hoy solo a las páginas recién generadas y conserva las demás."""
    f = OUT / "sitemap.xml"
    xml = f.read_text(encoding="utf8")
    for r in PAGINAS:
        loc = f"<loc>{BASE}/brujula/fichas/{r}</loc>"
        linea = f"<url>{loc}<lastmod>{FECHA}</lastmod></url>\n"
        xml, hay = re.subn(rf"<url>{re.escape(loc)}<lastmod>[^<]*</lastmod></url>\n", linea, xml)
        if not hay:
            xml = xml.replace("</urlset>", linea + "</urlset>")
    f.write_text(xml, encoding="utf8")


def fichas_ibex():
    orden = sorted(ibex["empresas"], key=lambda e: -e["ytd"])
    ranking = {e["ticker"]: i + 1 for i, e in enumerate(orden)}
    medias = {}
    for s in {e["sector"] for e in ibex["empresas"]}:
        l = [e["ytd"] for e in ibex["empresas"] if e["sector"] == s]
        medias[s] = {"ytd": sum(l) / len(l), "n": len(l)}
    for e in ibex["empresas"]:
        ficha_empresa(e, ranking, medias)


def fichas_temas_todas():
    fichas_temas.todas(sys.modules[__name__])


def main():
    if sys.argv[1:2] == ["--solo"]:
        solo = {"oro": ficha_oro, "ibex": fichas_ibex, "poblacion": fichas_poblacion, "trabajadores": fichas_trabajadores, "temas": fichas_temas_todas}.get(" ".join(sys.argv[2:]))
        if not solo:
            raise SystemExit("Uso: build_fichas.py [--solo oro|ibex|poblacion|trabajadores|temas]")
        solo()
        if not PAGINAS:
            print("Fichas sin cambios")
            return
        indice()
        sitemap_parcial()
        print(f"{len(PAGINAS)} fichas actualizadas")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for i in macro["indicadores"]:
        ficha_indicador(i)
    if ORO:
        ficha_oro()
    if POB and MOR:
        fichas_poblacion()
    if TRA:
        fichas_trabajadores()
    fichas_temas_todas()
    fichas_ibex()
    if GE:
        for e in GE["empresas"]:
            ficha_gran_empresa(e)
    if PAT:
        for p in PAT["ranking"]:
            ficha_persona(p)
    metodologia()
    indice()
    sitemap()
    print(f"{len(PAGINAS)} fichas generadas y {len(IGUALES)} sin cambios en {OUT}")


if __name__ == "__main__":
    main()
