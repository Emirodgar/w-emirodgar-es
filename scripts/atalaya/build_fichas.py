#!/usr/bin/env python3
"""Atalaya: genera fichas estáticas, rastreables e indexables, que responden a preguntas tipo
«¿Quién ganará las elecciones en Salamanca?» citando solo datos REALES del repositorio:
  - escaños por provincia desde 1977 (atalaya/data/escanos.json, Wikipedia/Interior)
  - media ponderada de encuestas (elecciones-espana/data/2026-11-29/encuestas.json)
  - titulares recientes con enlace (atalaya/data/noticias.json)
Nunca usa los datos simulados del panel.

Salida: atalaya/fichas/index.html, atalaya/fichas/espana/, atalaya/fichas/<provincia>/index.html, atalaya/fichas/sitemap.xml
Uso (raíz del repo): python3 scripts/atalaya/build_fichas.py
"""
import json, math, re, unicodedata
from datetime import datetime, timezone
from html import escape as E
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
D = RAIZ / "atalaya/data"; OUT = RAIZ / "atalaya/fichas"
BASE = "https://emirodgar.es"
ES = {"Araba": "Álava", "Alacant": "Alicante", "Castelló": "Castellón", "Illes Balears": "Baleares", "València": "Valencia",
      "Gipuzkoa": "Guipúzcoa", "Bizkaia": "Vizcaya"}
ID2P = {"PP": "PP", "PSOE": "PSOE", "VOX": "Vox", "SUMAR": "Sumar", "PODEMOS": "Podemos"}
CYL = {"05", "09", "24", "34", "37", "40", "42", "47", "49"}
HOY = datetime.now(timezone.utc)
FECHA = HOY.strftime("%Y-%m-%d")
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
def fecha_es(iso): d = datetime.fromisoformat(iso[:10]); return f"{d.day} de {MESES[d.month-1]} de {d.year}"

def slug(s): return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-")
def J(p): return json.loads(Path(p).read_text(encoding="utf8"))

def poll_avg():
    enc = J(RAIZ / "elecciones-espana/data/2026-11-29/encuestas.json")
    s = [x for x in enc["sondeos"] if not re.search("cis", x["empresa"], re.I)]
    last = datetime.fromisoformat(s[0]["fecha"])
    rec = [x for x in s if (last - datetime.fromisoformat(x["fecha"])).days <= 30]
    sm, ct = {}, {}
    for x in rec:
        w = math.sqrt(x.get("muestra") or 1000)
        for k, v in x["voto"].items():
            p = ID2P.get(k)
            if p: sm[p] = sm.get(p, 0) + v * w; ct[p] = ct.get(p, 0) + w
    return {p: sm[p] / ct[p] for p in sm}, len(rec), s[0]["fecha"]

CSS = """body{font:16px/1.6 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;max-width:820px;margin:0 auto;padding:24px 16px 64px;color:#1b2330;background:#fff}
h1{font-size:30px;line-height:1.2;margin:.2em 0 .4em}h2{font-size:21px;margin:1.6em 0 .4em;border-top:1px solid #e3e8ef;padding-top:1em}
.ans{background:#eef6ff;border-left:4px solid #2563eb;padding:14px 16px;border-radius:6px;font-size:18px}
table{border-collapse:collapse;width:100%;font-size:14px;margin:.6em 0}th,td{border:1px solid #d9e0ea;padding:6px 8px;text-align:right}th:first-child,td:first-child{text-align:left}th{background:#f4f7fb}
.meta,.src{color:#5b6778;font-size:14px}a{color:#1d4ed8}nav.bc{font-size:14px;color:#5b6778}.warn{background:#fff8e6;border-left:4px solid #d99a00;padding:10px 14px;border-radius:6px;font-size:15px}
li{margin:.3em 0}table{display:block;max-width:100%;overflow-x:auto}thead th{white-space:nowrap}table.cal td:first-child{white-space:normal}main,h1{overflow-wrap:anywhere}details{margin:.5em 0}summary{cursor:pointer;font-weight:600}
@media (prefers-color-scheme:dark){body{background:#0e1219;color:#e5e9f0}h2{border-color:#243044}.ans{background:#0f2036}th{background:#151d29}th,td{border-color:#273449}.meta,.src,nav.bc{color:#98a5b8}a{color:#7cb0ff}.warn{background:#2a2310}}"""

def pagina(ruta, titulo, desc, h1, cuerpo, jsonld, bc, shell=False, lang="es", alt=None, pie=None):
    url = f"{BASE}/atalaya/fichas/{ruta}"
    css_extra = '<link rel="stylesheet" href="/atalaya/assets/shell.css">' if shell else ""
    js_extra = '<script src="/atalaya/assets/shell.js?v=10"></script>' if shell else ""
    pad = "body{max-width:none;padding-left:calc(var(--sbp) + 24px)}main{max-width:820px}" if shell else ""
    alternates = "" if not alt else "".join(f'<link rel="alternate" hreflang="{l}" href="{BASE}/atalaya/fichas/{r}">' for l, r in ({lang: ruta, **(alt or {})}).items())
    pie = pie or f'Elaborado por <a href="https://emirodgar.es/sobre-mi">Emilio Rodríguez García</a> con el panel <a href="/atalaya/">Atalaya</a>. Última actualización: {fecha_es(FECHA)}. Contenido basado en datos públicos citados en cada apartado; no es una encuesta ni una predicción oficial. <a href="/atalaya/privacidad/">Política de privacidad</a>.'
    html = f"""<!DOCTYPE html>
<html lang="{lang}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(titulo)}</title>
<meta name="description" content="{E(desc)}">
<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">
<link rel="canonical" href="{url}">
<meta property="og:type" content="article"><meta property="og:locale" content="{'es_ES' if lang == 'es' else 'en_US'}"><meta property="og:site_name" content="Emirodgar">
<meta property="og:title" content="{E(titulo)}"><meta property="og:description" content="{E(desc)}"><meta property="og:url" content="{url}">
{alternates}<link rel="icon" href="/favicon.svg" type="image/svg+xml">
{css_extra}
<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>
<style>{CSS}{pad}</style>
</head>
<body>
{js_extra}
<nav class="bc" aria-label="Migas de pan">{bc}</nav>
<main>
<h1>{E(h1)}</h1>
{cuerpo}
</main>
<footer class="src"><p>{pie}</p></footer>
</body>
</html>
"""
    d = OUT / ruta.rstrip("/"); d.mkdir(parents=True, exist_ok=True); (d / "index.html").write_text(html, encoding="utf8")

def tabla_escanos(v, n=6):
    labs = v["elecciones"][-n:]
    pts = [p for p in ["PP", "PSOE", "Vox", "Cs", "Podemos", "Sumar", "IU"] if p in v["partidos"] and any(v["partidos"][p][-n:])]
    th = "".join(f"<th>{E(l)}</th>" for l in labs)
    filas = "".join(f"<tr><td>{p}</td>" + "".join(f"<td>{x}</td>" for x in v["partidos"][p][-n:]) + "</tr>" for p in pts)
    tot = v.get("total")
    if tot: filas += "<tr><td><b>Total escaños</b></td>" + "".join(f"<td><b>{x if x is not None else '–'}</b></td>" for x in tot[-n:]) + "</tr>"
    return f"<table><thead><tr><th>Partido</th>{th}</tr></thead><tbody>{filas}</tbody></table>"

def analisis_provincia(v, nacional):
    """Devuelve (frase_respuesta, líder, victorias, N, detalle) usando solo escaños reales."""
    n = 6; labs = v["elecciones"][-n:]; part = {p: s[-n:] for p, s in v["partidos"].items()}
    last = {p: s[-1] for p, s in part.items()}
    top = sorted(last.items(), key=lambda x: -x[1]); L, ls = top[0]
    tot = (v.get("total") or [None])[-1]
    empate = len(top) > 1 and top[1][1] == ls
    otros = (tot - sum(last.values())) if tot else 0
    wins = sum(1 for i in range(len(labs)) if part[L][i] > max([part[p][i] for p in part if p != L] or [0]))
    lider_enc = max(nacional, key=nacional.get) if nacional else None
    return L, ls, tot, empate, otros, wins, len(labs), lider_enc

def nes(x):
    return f"{x:,}".replace(",", ".")

def de(ls, tot):
    return f"{ls} de {tot}" if tot else f"{ls} escaños"

def art(p, cap=False):
    t = ("el " + p) if p in ("PP", "PSOE") else {"Cs": "Ciudadanos"}.get(p, p)
    return t[0].upper() + t[1:] if cap else t

def respuesta(nombre, v, nacional):
    L, ls, tot, empate, otros, wins, N, enc = analisis_provincia(v, nacional)
    aL, aLc = art(L), art(L, True)
    anos = f"{v['elecciones'][-N].split()[0]}–{v['elecciones'][-1].split()[0]}"
    if empate or (tot and otros >= ls):
        return (f"En {nombre} el resultado está abierto: en 2023 hubo empate a escaños en la cabeza o el peso de otras fuerzas es comparable al del primer partido ({aL}, {de(ls, tot)}), "
                f"así que con los datos públicos disponibles no se puede señalar un favorito claro."), L, "abierto"
    base = f"{aLc} fue el partido con más escaños en {nombre} en 2023 ({de(ls, tot)}) y lo ha sido en {wins} de las últimas {N} convocatorias generales ({anos})."
    if wins >= N - 1 and (enc is None or L == enc or L not in ("PP", "PSOE")):
        return (f"Lo más probable es que {aL} vuelva a ser la fuerza con más escaños en {nombre}. {base} La media nacional de encuestas no apunta a un cambio de tendencia.", L, "probable")
    if wins >= N - 1:
        return (f"{aLc} parte como favorito en {nombre}, aunque con riesgo: {base} Sin embargo, la media nacional de encuestas favorece ahora a {art(enc)}, lo que podría reducir su ventaja.", L, "favorito con riesgo")
    if wins >= N // 2:
        return (f"El resultado en {nombre} está abierto, con ligera ventaja para {aL}. {base}", L, "abierto")
    return (f"Muy abierto: en {nombre} ningún partido domina de forma estable. {aLc} fue primero en 2023 ({de(ls, tot)}) pero solo en {wins} de las últimas {N} convocatorias.", L, "muy abierto")

def nrm(t): return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()

def titulares(pc, nombre, n=5):
    """Solo titulares cuyo texto o medio nombran la provincia: evita el ruido de la búsqueda de Google Noticias."""
    claves = {nrm(nombre), nrm(ES.get(nombre, nombre)), nrm(PROV[pc])}
    nw = [x for x in J(D / "noticias.json")["noticias"] if pc in x["pv"] and any(k in nrm(x["t"]) or k in nrm(x["m"]) for k in claves)]
    return nw[:n]

RC = None

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    global PROV
    ind = J(D / "indice.json"); prov = ind["prov"]; PROV = prov; esc = J(D / "escanos.json")
    pad = J(D / "padron.json"); anio_pad = pad["anios"][0]
    dem = J(D / "demografia.json") if (D / "demografia.json").exists() else None
    global RC; RC = J(D / "resultados/congreso-2023-07/circunscripciones.json") if (D / "resultados/congreso-2023-07/circunscripciones.json").exists() else None
    # clima de prensa por provincia a partir de la clasificación automática de titulares (si existe)
    sj = J(D / "sentimiento.json")["items"] if (D / "sentimiento.json").exists() else {}
    clima = {}
    for x in J(D / "noticias.json")["noticias"]:
        sc = sj.get(x.get("i"))
        if not sc: continue
        for pc_ in x["pv"]:
            c = clima.setdefault(pc_, {"n": 0, "neg": 0, "pos": 0, "riesgo": 0, "temas": {}})
            c["n"] += 1; c["neg"] += sc["tono"] < 0; c["pos"] += sc["tono"] > 0; c["riesgo"] += sc["riesgo"] >= 2
            c["temas"][sc["tema"]] = c["temas"].get(sc["tema"], 0) + 1
    nacional, nsond, fsond = poll_avg()
    orden = sorted(nacional.items(), key=lambda x: -x[1]); lider = orden[0][0]
    conv = J(RAIZ / "elecciones-espana/data/2026-11-29/convocatoria.json")
    urls = []
    items = []
    # Congreso: fichas de diputados y legislaturas (antes de las provincias, que enlazan a sus diputados)
    def publicar(ruta, titulo, desc, q, cuerpo_, faqs_, bc_nombre, lang="es", alt=None, pie=None):
        """Publica una ficha con Article + FAQPage + BreadcrumbList y la añade al sitemap."""
        u = f"{BASE}/atalaya/fichas/{ruta}"
        raiz = "Atalaya" if lang == "es" else "Atalaya"
        ld_ = [{"@context": "https://schema.org", "@type": "Article", "headline": q, "description": desc, "inLanguage": lang, "datePublished": FECHA, "dateModified": FECHA,
                "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "publisher": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "mainEntityOfPage": u},
               {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": lang, "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faqs_]},
               {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                   {"@type": "ListItem", "position": 1, "name": raiz, "item": f"{BASE}/atalaya/"}, {"@type": "ListItem", "position": 2, "name": bc_nombre, "item": u}]}]
        bc_ = ("<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › " if lang == "es" else "<a href='/atalaya/'>Atalaya</a> › ") + E(bc_nombre)
        pagina(ruta, titulo, desc, q, cuerpo_, ld_, bc_, lang=lang, alt=alt, pie=pie)
        urls.append(u)

    # Volatilidad territorial: ¿qué provincias y ciudades pueden cambiar de partido? (módulos aparte)
    import volatilidad, fichas_cambio
    ps_ = {pc_: (ES.get(n_, n_), slug(ES.get(n_, n_)) + "/") for pc_, n_ in prov.items()}
    VOL = volatilidad.calcular(dict(J=J, D=D, RAIZ=RAIZ))
    bloque_cambio, frase_cambio = fichas_cambio.generar(dict(E=E, FECHA=FECHA, fecha_es=fecha_es, ps=ps_, publicar=publicar, slug=slug), VOL)

    from fichas_congreso import parlamento
    hub_parl, urls_parl, dips = parlamento(dict(E=E, BASE=BASE, FECHA=FECHA, fecha_es=fecha_es, slug=slug, pagina=pagina, J=J, D=D,
                                               prov_slug={pc_: (ES.get(n_, n_), slug(ES.get(n_, n_)) + "/") for pc_, n_ in prov.items()}))
    urls += urls_parl

    for pc, nom in prov.items():
        nombre = ES.get(nom, nom); sl = slug(nombre); ruta = f"{sl}/"
        v = esc.get(pc); tit = titulares(pc, nombre)
        pob = (pad["prov"].get(pc) or [None])[0]
        q = f"¿Quién ganará las elecciones generales en {nombre}?"
        if v:
            resp, L, nivel = respuesta(nombre, v, nacional)
            pv_ = VOL["P"][pc]
            if pv_["cat"] == "cambio":
                resp += f" Si los sondeos recientes se trasladan a los votos de 2023, {art(volatilidad.nom(pv_['lm']))} pasaría a ser la lista más votada ({f'{pv_[chr(109)+chr(109)]:.1f}'.replace('.', ',')} puntos)."
            elif pv_["cat"] == "aire":
                resp += f" Si los sondeos recientes se trasladan a los votos de 2023, su ventaja bajaría a {f'{pv_[chr(109)+chr(109)]:.1f}'.replace('.', ',')} puntos."
            tot = (v.get("total") or [None])[-1]
            cab = f"<p class='ans'>{E(resp)}</p>"
            ev = (f"<h2>1. Qué ha votado {E(nombre)} en las últimas elecciones generales</h2><p>Escaños al Congreso por partido en las últimas convocatorias generales (fuente: <a href='{v['url']}'>Wikipedia, «{E(v['titulo'])}»</a>, que recoge datos oficiales; la serie completa llega hasta 1977):</p>{tabla_escanos(v)}"
                  f"<p>{E(nombre)} elige {tot} diputados al Congreso. Con pocos escaños en juego, unos pocos votos pueden mover el último escaño entre partidos." + (f" Tiene {nes(pob)} habitantes (INE, 1 de enero de {anio_pad}), unos {nes(round(pob / tot))} por diputado." if pob else "") + "</p>" if tot else "")
            faq_hist = f"En 2023, {art(volatilidad.nom(pv_['l23']))} fue el partido más votado en {nombre} y obtuvo {pv_['seats23'].get(pv_['l23'], 0)} de {tot} escaños." if tot else f"En 2023, {art(volatilidad.nom(pv_['l23']))} fue el partido más votado en {nombre}."
            desc = resp.split(". ")[0].rstrip(".") + ". Escaños en el Congreso, encuestas y noticias recientes."
        else:
            resp = f"No hay todavía datos suficientes para señalar un favorito en {nombre}: no hemos podido cargar su histórico de escaños. Lo que sí se sabe es el contexto nacional: la media de encuestas sitúa a {art(lider)} en cabeza."
            cab = f"<p class='ans'>{E(resp)}</p>"; ev = f"<h2>1. Histórico de {E(nombre)}</h2><p>Pendiente de carga desde fuentes oficiales.</p>"
            faq_hist = ""; desc = resp.split(". ")[0].rstrip(".") + "."; nivel = "sin datos"
        rc = ((RC or {}).get("prov") or {}).get(pc)
        if rc and rc["validos"]:
            c1_ = lambda x: f"{x:.1f}".replace(".", ",")
            top = sorted(rc["v"].items(), key=lambda kv: -kv[1][0])[:6]
            part = round(100 * rc["votantes"] / rc["censo"], 1) if rc["censo"] else None
            ev += (f"<h2>Votos en las elecciones generales de julio de 2023 (datos oficiales)</h2><p>En {E(nombre)} votaron {nes(rc['votantes'])} personas" + (f" (participación del {c1_(part)} %)" if part else "") + ". Reparto de los votos válidos: "
                   + ", ".join(f"{E(k)} {c1_(100 * v_[0] / rc['validos'])} % ({v_[1]} escaño{'s' if v_[1] != 1 else ''})" for k, v_ in top)
                   + ". Fuente: <a href='https://infoelectoral.interior.gob.es/'>Ministerio del Interior</a>.</p>")
        nac = ", ".join(f"{p} {v_:.1f}%" for p, v_ in orden[:5])
        ev += (f"<h2>2. El clima nacional antes del 29N</h2><p>Media ponderada de {nsond} sondeos publicados en los 30 días previos al {fecha_es(fsond)} (sin CIS): {E(nac)}. "
               f"No hay una encuesta pública específica de {E(nombre)} cargada en este análisis, así que se aplica la tendencia general como contexto, no como previsión provincial. "
               f"Fuente: <a href='/elecciones-espana/'>Elecciones en España</a>.</p>")
        if tit:
            ev += f"<h2>3. Señales recientes en {E(nombre)}</h2><ul>" + "".join(f"<li><a href='{E(x['u'])}' rel='nofollow noopener'>{E(re.sub(chr(32)+'-'+chr(32)+'[^-]{3,60}$', '', x['t']))}</a> <span class='meta'>({E(x['m'])}, {fecha_es(x['f'])})</span></li>" for x in tit) + "</ul>"
        else:
            ev += f"<h2>3. Señales recientes en {E(nombre)}</h2><p>No se han detectado titulares recientes sobre política en {E(nombre)} en las fuentes monitorizadas.</p>"
        dp = dem["prov"].get(pc) if dem else None
        if dp and dp[0] is not None and dp[3] is not None:
            es_ = dem["esp"]; c1 = lambda x: f"{x:.1f}".replace(".", ",")
            ev += (f"<h2>4. Perfil demográfico y renta</h2><p>La edad media en {E(nombre)} es de {c1(dp[0])} años (en España, {c1(es_[0])}); un {c1(dp[2])} % de la población tiene 65 años o más "
                   f"y un {c1(dp[1])} % menos de 18. La renta neta media por persona es de {nes(round(dp[3]))} euros ({nes(round(es_[3]))} en el conjunto de España), según el Atlas de distribución de renta de los hogares del INE de {dem['anio']}.</p>")
        cl = clima.get(pc)
        if cl and cl["n"] >= 8:
            pct = lambda k: round(100 * cl[k] / cl["n"])
            riesgo_txt = (f"{cl['riesgo']} titular{'es recogen' if cl['riesgo'] != 1 else ' recoge'} hechos de riesgo (por ejemplo, investigaciones judiciales o accidentes). "
                          if cl["riesgo"] else "Ninguno recoge hechos de riesgo como investigaciones judiciales o accidentes. ")
            temas = ", ".join(t for t, _ in sorted(((t, n) for t, n in cl["temas"].items() if t != "otros"), key=lambda kv: -kv[1])[:3])
            ev += (f"<h2>{5 if (dp and dp[0] is not None and dp[3] is not None) else 4}. El clima de prensa</h2><p>De {cl['n']} titulares recientes sobre {E(nombre)} clasificados de forma automática, un {pct('neg')} % tiene un tono negativo, "
                   f"un {100 - pct('neg') - pct('pos')} % neutro y un {pct('pos')} % positivo. Los temas más frecuentes son: {E(temas)}. "
                   f"{riesgo_txt}"
                   f"Es una estimación orientativa: el modelo solo ve el titular y esto no equivale a una encuesta de opinión.</p>")
        limites = ("<h2>Qué podría cambiar el resultado</h2><ul><li>Un cambio de tendencia nacional en las semanas finales de campaña.</li><li>Un hecho que afecte a la imagen de los candidatos locales o nacionales (imputaciones, dimisiones, crisis de gestión).</li>"
                   "<li>La participación y el reparto de los indecisos, que en provincias con pocos escaños pueden mover el último diputado.</li></ul>"
                   "<h2>Lo que este análisis no incluye</h2><p class='warn'>Todavía no usa encuestas provinciales ni análisis de sentimiento en redes. Los resultados municipales de 2023 se muestran como contexto, no entran en la estimación. Es una estimación razonada con datos públicos, no una encuesta ni una previsión oficial.</p>")
        dl = sorted(dips.get(pc, []))
        dipsec = (f"<h2>Diputados de {E(nombre)} en el Congreso</h2><p>Diputados vigentes en la XV Legislatura (Cortes disueltas el 6 de octubre de 2026):</p><ul>"
                  + "".join(f"<li><a href='/atalaya/fichas/{r}'>{E(n_)}</a> <span class='meta'>({E(pt_)})</span></li>" for n_, r, pt_ in dl) + "</ul>") if dl else ""
        from ficha_provincia_extra import bloques as bloques_prov
        extra_h, extra_faqs, extra_fu = bloques_prov(dict(E=E, J=J, D=D, nes=nes), pc, nombre)
        dipsec += extra_h
        from ficha_ccaa import ccaa_de
        cc_ = ccaa_de(pc)
        if cc_: dipsec += f"<p>Comunidad autónoma: <a href='/atalaya/fichas/{cc_[1]}'>{E(cc_[0])}</a>, con todas sus provincias.</p>"
        from ficha_ciudades import ruta_capital
        cap_ = ruta_capital(pc)
        dipsec += f"<p>Capital: <a href='/atalaya/fichas/{cap_[1]}'>{E(cap_[0])}</a>, con sus resultados municipales, población y alcalde.</p>"
        fesc = ("<a href='" + v["url"] + "'>Wikipedia</a> (que recoge datos oficiales de resultados)") if v else "pendiente"
        fuentes = (f"<h2>Fuentes y método</h2><ul><li>Escaños por provincia: {fesc}.</li>"
                   f"<li>Encuestas: sondeos publicados por empresas y medios, ponderados por antigüedad y tamaño de muestra, en <a href='/elecciones-espana/'>Elecciones en España</a>.</li>"
                   "<li>Noticias: titulares por RSS de medios nacionales y de Google Noticias para prensa local, etiquetados por provincia.</li>"
                   + "".join(f"<li>{x}</li>" for x in extra_fu) +
                   "<li>Método: el partido con más escaños en 2023 y su regularidad en las últimas seis convocatorias, contrastados con la tendencia nacional de encuestas.</li></ul>"
                   f"<p>Explora el territorio en el <a href='/atalaya/#{pc}'>panel Atalaya</a>.</p>")
        # Tras el 29N: la ficha abre con el resultado y conserva la previa como registro (ficha_resultado_29n.py)
        import ficha_resultado_29n
        r29 = ficha_resultado_29n.provincia(dict(E=E, J=J, D=D), pc, nombre, (L, nivel) if v else None)
        if r29:
            r_h, r_resp, r_faqs, _ = r29
            q = f"¿Quién ha ganado las elecciones generales en {nombre}?"
            cab = (f"<p class='ans'>{E(r_resp)}</p>{r_h}<h2>La previa: qué apuntaban los datos antes del 29N</h2>"
                   f"<p class='meta'>Análisis redactado antes de la votación; se conserva como registro para contrastarlo con el resultado.</p><p>{E(resp)}</p>")
            limites = ""
            desc = r_resp.split(". ")[0].rstrip(".") + ". Resultados del 29N, comparación con 2023 y la previa."
            faqs = r_faqs + [(f"¿Qué se esperaba en {nombre} antes del 29N?", resp)]
        else:
            faqs = [(q, resp)]
            faqs.append((f"¿Puede cambiar de partido {nombre} en las elecciones del 29N?", frase_cambio(VOL['P'][pc])))
        if faq_hist: faqs.append((f"¿Quién ganó en {nombre} en las elecciones generales de 2023?", faq_hist))
        faqs += extra_faqs
        faqs.append((f"¿Cuándo son las próximas elecciones generales?", "Las últimas se celebraron el 29 de noviembre de 2026. La legislatura dura cuatro años, así que las siguientes serán como tarde a finales de 2030, salvo disolución anticipada." if r29 else "Las elecciones generales se celebran el 29 de noviembre de 2026."))
        if tot: faqs.append((f"¿Cuántos diputados elige {nombre} al Congreso?", f"{nombre} elige {tot} diputados al Congreso de los Diputados."))
        if pob: faqs.append((f"¿Cuántos habitantes tiene {nombre}?", f"{nombre} tiene {nes(pob)} habitantes según el padrón del INE a 1 de enero de {anio_pad}."))
        faq_html = "<h2>Preguntas frecuentes</h2>" + "".join(f"<details><summary>{E(a)}</summary><p>{E(b)}</p></details>" for a, b in faqs)
        ld = [{"@context": "https://schema.org", "@type": "Article", "headline": q, "description": desc, "inLanguage": "es", "datePublished": FECHA, "dateModified": FECHA,
               "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"},
               "publisher": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "mainEntityOfPage": f"{BASE}/atalaya/fichas/{ruta}", "about": nombre},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faqs]},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"},
                  {"@type": "ListItem", "position": 2, "name": "Fichas", "item": f"{BASE}/atalaya/fichas/"},
                  {"@type": "ListItem", "position": 3, "name": nombre, "item": f"{BASE}/atalaya/fichas/{ruta}"}]}]
        bc = "<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › " + E(nombre)
        cuerpo = f"<p class='meta'>Actualizado el {fecha_es(FECHA)} · Elecciones generales del 29 de noviembre de 2026</p>{cab}{ev}{dipsec}{bloque_cambio(pc)}{limites}{faq_html}{fuentes}"
        pagina(ruta, f"Elecciones generales en {nombre}: resultados del 29N 2026 y análisis" if r29 else f"¿Quién ganará las elecciones en {nombre}? Análisis y datos (29N 2026)", desc, q, cuerpo, ld, bc)
        urls.append(f"{BASE}/atalaya/fichas/{ruta}"); items.append((nombre, ruta, ("29N: ganó " + ficha_resultado_29n.nom(r29[3])) if r29 else nivel, r29[1] if r29 else resp))

    # comunidades autónomas (módulo aparte)
    import ficha_ccaa
    urls_cc, hub_cc = ficha_ccaa.generar(dict(E=E, BASE=BASE, FECHA=FECHA, fecha_es=fecha_es, nes=nes, pagina=pagina, J=J, D=D, VOL=VOL, ps=ps_, clima=clima,
                                              nom=volatilidad.nom, titulares=titulares, nacional=nacional, RC=RC))
    urls += urls_cc
    print("Fichas de comunidades:", len(urls_cc))

    # capitales de provincia (módulo aparte)
    import ficha_ciudades
    from ficha_ccaa import ccaa_de as _ccaa_de
    urls_ci, hub_ci = ficha_ciudades.generar(dict(E=E, BASE=BASE, FECHA=FECHA, fecha_es=fecha_es, nes=nes, pagina=pagina, J=J, D=D, VOL=VOL, ps=ps_,
                                                  nom=volatilidad.nom, lider=volatilidad._lider, ccaa_de=_ccaa_de, RC=RC))
    urls += urls_ci
    print("Fichas de capitales:", len(urls_ci))

    # España: ficha nacional «¿Quién ganaría hoy?» (módulo aparte)
    from ficha_nacional import construir
    cuerpo, faqs_n, resp, desc_n, info = construir(dict(E=E, BASE=BASE, FECHA=FECHA, fecha_es=fecha_es, J=J, D=D, RAIZ=RAIZ))
    cuerpo = cuerpo.replace("<h2>Por provincias</h2><p>Consulta cómo ha votado cada provincia y quién va primero en las <a href='/atalaya/fichas/'>fichas por provincia</a>.</p>",
                            "<h2>Por provincias</h2><p>Consulta cómo ha votado cada provincia y quién va primero en su ficha:</p><ul>" + "".join(f"<li><a href='/atalaya/fichas/{r}'>{E(n)}</a></li>" for n, r, _, _ in items) + "</ul>")
    q = "¿Quién ganaría hoy las elecciones generales de 2026 en España?"
    titulo_n = "¿Quién ganaría hoy las elecciones generales? Encuestas y escaños (29N 2026)"
    if (D / "resultados-29n.json").exists():  # tras el 29N: abre con el resultado y conserva la previa como registro
        import ficha_resultado_29n
        rn_h, rn_resp, rn_faqs = ficha_resultado_29n.nacional(dict(E=E, J=J, D=D))
        cuerpo = (f"<p class='meta'>Actualizado el {fecha_es(FECHA)} · Elecciones generales del 29 de noviembre de 2026 · resultados provisionales</p><p class='ans'>{E(rn_resp)}</p>{rn_h}"
                  "<h2>La previa: qué decían las encuestas antes del 29N</h2><p class='meta'>Análisis redactado antes de la votación; se conserva como registro para contrastarlo con el resultado.</p>"
                  + cuerpo.replace("<p class='ans'>", "<p>", 1))
        faqs_n = rn_faqs + [("¿Qué decían las encuestas antes del 29N?" if a.startswith("¿Quién ganaría hoy") else a,
                             "Las elecciones se celebraron el domingo 29 de noviembre de 2026." if a.startswith("¿Cuándo son") else b) for a, b in faqs_n]
        q = "¿Quién ha ganado las elecciones generales de 2026 en España?"
        desc_n = rn_resp.split(". ")[0] + ". Resultados del 29N, escaños, mayoría y contraste con las encuestas."
        titulo_n = "Elecciones generales 2026 en España: resultados del 29N y encuestas previas"
    ld = [{"@context": "https://schema.org", "@type": "Article", "headline": q, "description": desc_n, "inLanguage": "es", "datePublished": FECHA, "dateModified": FECHA,
           "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "publisher": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"},
           "mainEntityOfPage": f"{BASE}/atalaya/fichas/espana/"},
          {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faqs_n]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"},
              {"@type": "ListItem", "position": 2, "name": "Fichas", "item": f"{BASE}/atalaya/fichas/"},
              {"@type": "ListItem", "position": 3, "name": "España", "item": f"{BASE}/atalaya/fichas/espana/"}]}]
    pagina("espana/", titulo_n, desc_n, q, cuerpo, ld, "<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › España")
    # Presidente del Gobierno (módulo aparte)
    from ficha_presidente import construir as construir_pres
    cp, faqs_p, resp_p, desc_p = construir_pres(dict(E=E, FECHA=FECHA, fecha_es=fecha_es, J=J, D=D, RAIZ=RAIZ), info)
    qp = "¿Quién es el presidente de España y cómo se elige?"
    ldp = [{"@context": "https://schema.org", "@type": "Article", "headline": qp, "description": desc_p, "inLanguage": "es", "datePublished": FECHA, "dateModified": FECHA,
            "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "publisher": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"},
            "mainEntityOfPage": f"{BASE}/atalaya/fichas/presidente/"},
           {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faqs_p]},
           {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
               {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"},
               {"@type": "ListItem", "position": 2, "name": "Fichas", "item": f"{BASE}/atalaya/fichas/"},
               {"@type": "ListItem", "position": 3, "name": "Presidente del Gobierno", "item": f"{BASE}/atalaya/fichas/presidente/"}]}]
    pagina("presidente/", "¿Quién es el presidente de España? Cómo se elige y cuánto dura (2026)", desc_p, qp, cp, ldp, "<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › Presidente del Gobierno",
           alt={"es": "presidente/", "en": "en/prime-minister-of-spain/"})
    urls.append(f"{BASE}/atalaya/fichas/presidente/")
    # Calendario y cómo votar (módulo aparte)
    from ficha_calendario import construir as construir_cal
    cc, faqs_c, resp_c, desc_c, ev_c = construir_cal(dict(E=E, FECHA=FECHA, fecha_es=fecha_es, J=J, D=D, RAIZ=RAIZ))
    qc = "¿Cuándo son las elecciones generales y cómo se vota?"
    ldc = [{"@context": "https://schema.org", "@type": "Article", "headline": qc, "description": desc_c, "inLanguage": "es", "datePublished": FECHA, "dateModified": FECHA,
            "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "publisher": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"},
            "mainEntityOfPage": f"{BASE}/atalaya/fichas/calendario/"}, ev_c,
           {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faqs_c]},
           {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
               {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"},
               {"@type": "ListItem", "position": 2, "name": "Fichas", "item": f"{BASE}/atalaya/fichas/"},
               {"@type": "ListItem", "position": 3, "name": "Calendario y cómo votar", "item": f"{BASE}/atalaya/fichas/calendario/"}]}]
    pagina("calendario/", "¿Cuándo son las elecciones generales y cómo se vota? Calendario 29N 2026", desc_c, qc, cc, ldc, "<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › Calendario y cómo votar")
    urls.append(f"{BASE}/atalaya/fichas/calendario/")
    # Circunscripciones y escaños (módulo aparte)
    from ficha_circunscripciones import construir as construir_circ
    ps_ = {pc_: (ES.get(n_, n_), slug(ES.get(n_, n_)) + "/") for pc_, n_ in prov.items()}
    ci, faqs_ci, resp_ci, desc_ci = construir_circ(dict(E=E, FECHA=FECHA, fecha_es=fecha_es, J=J, D=D, RAIZ=RAIZ, prov_slug=ps_))
    qci = "¿Cuántas circunscripciones electorales hay y cuántos escaños elige la mía?"
    ldci = [{"@context": "https://schema.org", "@type": "Article", "headline": qci, "description": desc_ci, "inLanguage": "es", "datePublished": FECHA, "dateModified": FECHA,
             "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "publisher": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"},
             "mainEntityOfPage": f"{BASE}/atalaya/fichas/circunscripciones/"},
            {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faqs_ci]},
            {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"},
                {"@type": "ListItem", "position": 2, "name": "Fichas", "item": f"{BASE}/atalaya/fichas/"},
                {"@type": "ListItem", "position": 3, "name": "Circunscripciones", "item": f"{BASE}/atalaya/fichas/circunscripciones/"}]}]
    pagina("circunscripciones/", "Circunscripciones electorales de España: escaños de cada provincia y reparto D'Hondt", desc_ci, qci, ci, ldci, "<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › Circunscripciones")
    urls.append(f"{BASE}/atalaya/fichas/circunscripciones/")

    # Versión en inglés: Prime Minister of Spain (módulo aparte)
    from ficha_en_primer_ministro import construir as construir_en
    en_c, faqs_en, resp_en, desc_en, pie_en = construir_en(dict(E=E, FECHA=FECHA, J=J, D=D, RAIZ=RAIZ), info)
    qen = "Who is the Prime Minister of Spain?"
    lden = [{"@context": "https://schema.org", "@type": "Article", "headline": qen, "description": desc_en, "inLanguage": "en", "datePublished": FECHA, "dateModified": FECHA,
             "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "publisher": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"},
             "mainEntityOfPage": f"{BASE}/atalaya/fichas/en/prime-minister-of-spain/"},
            {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "en", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faqs_en]},
            {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"},
                {"@type": "ListItem", "position": 2, "name": "Prime Minister of Spain", "item": f"{BASE}/atalaya/fichas/en/prime-minister-of-spain/"}]}]
    pagina("en/prime-minister-of-spain/", "Who is the Prime Minister of Spain? How the PM is chosen (2026)", desc_en, qen, en_c, lden, "<a href='/atalaya/'>Atalaya</a> › Prime Minister of Spain",
           lang="en", alt={"es": "presidente/", "en": "en/prime-minister-of-spain/"}, pie=pie_en)
    urls.append(f"{BASE}/atalaya/fichas/en/prime-minister-of-spain/")

    # Rey de España
    from ficha_rey import construir as construir_rey
    cr, fq_r, _, desc_r = construir_rey(dict(E=E, FECHA=FECHA, fecha_es=fecha_es, J=J, RAIZ=RAIZ))
    publicar("rey/", "¿Quién es el rey de España? Funciones, Familia Real y papel en las elecciones", desc_r, "¿Quién es el rey de España y qué papel tiene en las elecciones?", cr, fq_r, "Rey de España")
    # Escrutinio y resultados
    from ficha_escrutinio import construir as construir_esc
    ce_, fq_e, _, desc_e = construir_esc(dict(E=E, FECHA=FECHA, fecha_es=fecha_es, J=J, D=D, RAIZ=RAIZ))
    publicar("escrutinio/", "¿Cuándo se conocen los resultados? Escrutinio y calendario del 29N 2026", desc_e, "¿Cuándo se conocen los resultados de las elecciones y cómo funciona el escrutinio?", ce_, fq_e, "Escrutinio y resultados")
    # Sistema político y partidos (inglés)
    from ficha_en_sistema import construir as construir_sis
    cs_, fq_s, _, desc_s, pie_s = construir_sis(dict(E=E, FECHA=FECHA, J=J, D=D, RAIZ=RAIZ), nacional, nsond)
    publicar("en/spanish-politics-parties/", "How does Spain's political system work? Main parties and the 2026 election", desc_s, "How does Spain's political system work and who are the main parties?", cs_, fq_s, "Spanish politics and parties", lang="en", pie=pie_s)

    # Comparativa PSOE frente a PP (módulo aparte)
    from ficha_comparativa import construir as construir_cmp
    cm, faqs_m, resp_m, desc_m = construir_cmp(dict(E=E, FECHA=FECHA, fecha_es=fecha_es, J=J, D=D, RAIZ=RAIZ, slug=slug, nacional=nacional, nsond=nsond, fsond=fsond))
    qm = "¿Qué diferencias hay entre el PSOE y el PP?"
    ldm = [{"@context": "https://schema.org", "@type": "Article", "headline": qm, "description": desc_m, "inLanguage": "es", "datePublished": FECHA, "dateModified": FECHA,
            "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "publisher": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"},
            "mainEntityOfPage": f"{BASE}/atalaya/fichas/comparar/psoe-pp/"},
           {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faqs_m]},
           {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
               {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"},
               {"@type": "ListItem", "position": 2, "name": "Fichas", "item": f"{BASE}/atalaya/fichas/"},
               {"@type": "ListItem", "position": 3, "name": "PSOE frente a PP", "item": f"{BASE}/atalaya/fichas/comparar/psoe-pp/"}]}]
    pagina("comparar/psoe-pp/", "PSOE frente a PP: diferencias, coincidencias y posiciones (2026)", desc_m, qm, cm, ldm, "<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › PSOE frente a PP")
    urls.append(f"{BASE}/atalaya/fichas/comparar/psoe-pp/")
    print("España:", info["lid"], info["pm"].get("PP"), info["n_pv"], "/", info["n"])
    urls.insert(0, f"{BASE}/atalaya/fichas/espana/")

    # fichas de partido y de tema (módulo aparte)
    from fichas_tematicas import generar
    import ficha_promesas
    pidx = ficha_promesas.indice(J, D)
    extra, urls_extra = generar(dict(E=E, BASE=BASE, FECHA=FECHA, fecha_es=fecha_es, slug=slug, nes=nes, pagina=pagina, J=J, D=D, RAIZ=RAIZ,
                                     nacional=nacional, nsond=nsond, fsond=fsond, promesas_idx=pidx))
    urls += urls_extra
    urls_prom, _, _ = ficha_promesas.generar(dict(E=E, BASE=BASE, FECHA=FECHA, fecha_es=fecha_es, slug=slug, pagina=pagina, J=J, D=D), pidx)
    urls += urls_prom
    print("Fichas partido×tema:", len(urls_prom))
    from ficha_eurodiputados import generar as generar_eu   # una ficha por eurodiputado de España (+ índice, que enlaza FICHAS_POLITICO)
    urls_eu = generar_eu()
    urls += urls_eu
    print("Fichas de eurodiputados:", len(urls_eu))

    # fichas de político (Promesas vs. Hechos / Discurso vs. Votos) y de histórico macro: cada una la genera
    # su propio script aparte (ficha_politico_autonomico.py, ficha_discurso_votos.py, ficha_macro.py); aquí
    # solo se enlazan en el hub y en el sitemap, para que sobrevivan a cada regeneración de esta página.
    FICHAS_POLITICO = [
        ("politico/manueco/", "¿Qué prometió Mañueco en su investidura de 2022 y qué ha cumplido?"),
        ("politico/ayuso/", "¿Qué prometió Ayuso en su investidura de 2023 y qué ha cumplido?"),
        ("politico/feijoo/", "¿Qué prometió Feijóo en su investidura de 2016 y qué ha cumplido?"),
        ("politico/abascal/", "¿Es coherente Abascal con los votos de Vox en el Congreso?"),
        ("politico/sanchidrian/", "¿Quién es Cristina Sanchidrián, consejera de Movilidad de Castilla y León?"),
        ("politico/garcia-carbayo/", "¿Quién es Carlos García Carbayo, alcalde de Salamanca?"),
        ("politico/sanchez/", "¿Quién es Pedro Sánchez y por qué ha dimitido como líder del PSOE?"),
        ("politico/colau/", "¿Quién es Ada Colau, candidata de Frente Amplio?"),
        ("politico/montero/", "¿Quién es Irene Montero, candidata de Podemos?"),
        ("politico/rufian/", "¿Quién es Gabriel Rufián, cabeza de lista de ERC por Barcelona?"),
        ("politico/nogueras/", "¿Quién es Míriam Nogueras, portavoz de Junts en el Congreso?"),
        ("politico/vaquero/", "¿Quién es Maribel Vaquero, portavoz del PNV en el Congreso?"),
        ("politico/rego/", "¿Quién es Néstor Rego, diputado del BNG por A Coruña?"),
        ("politico/valido/", "¿Quién es Cristina Valido, diputada de Coalición Canaria?"),
        ("politico/catalan/", "¿Quién es Alberto Catalán, diputado de UPN por Navarra?"),
        ("politico/pradales/", "¿Quién es Imanol Pradales, lehendakari del País Vasco?"),
        ("politico/illa/", "¿Quién es Salvador Illa, president de la Generalitat?"),
        ("politico/garcia-page/", "¿Quién es Emiliano García-Page, presidente de Castilla-La Mancha?"),
        ("politico/perez-llorca/", "¿Quién es Juanfran Pérez Llorca, presidente de la Generalitat Valenciana?"),
        ("politico/moreno/", "¿Quién es Juanma Moreno, presidente de la Junta de Andalucía?"),
        ("politico/rueda/", "¿Quién es Alfonso Rueda, presidente de la Xunta de Galicia?"),
        ("politico/azcon/", "¿Quién es Jorge Azcón, presidente de Aragón?"),
        ("politico/guardiola/", "¿Quién es María Guardiola, presidenta de Extremadura?"),
        ("politico/prohens/", "¿Quién es Marga Prohens, presidenta de Baleares?"),
        ("politico/capellan/", "¿Quién es Gonzalo Capellán, presidente de La Rioja?"),
        ("politico/lopez-miras/", "¿Quién es Fernando López Miras, presidente de la Región de Murcia?"),
        ("politico/barbon/", "¿Quién es Adrián Barbón, presidente de Asturias?"),
        ("politico/clavijo/", "¿Quién es Fernando Clavijo, presidente de Canarias?"),
        ("politico/saenz-de-buruaga/", "¿Quién es María José Sáenz de Buruaga, presidenta de Cantabria?"),
        ("politico/chivite/", "¿Quién es María Chivite, presidenta de Navarra?"),
        ("eurodiputado/", "¿Quiénes son los eurodiputados de España?"),
    ]
    FICHAS_MACRO = [
        ("macro/presion-fiscal/", "¿Cómo ha evolucionado la presión fiscal en España desde 1995?"),
        ("macro/paro/", "¿Cómo ha evolucionado la tasa de paro en España desde 2006?"),
        ("macro/pib/", "¿Cómo ha evolucionado el crecimiento del PIB en España desde 1976?"),
        ("macro/autonomos/", "¿Cómo ha evolucionado el número de autónomos en España desde 2013?"),
        ("macro/pib-per-capita/", "¿Cómo ha evolucionado el PIB per cápita en España desde 1976?"),
        ("macro/deficit/", "¿Cómo ha evolucionado el déficit público en España desde 1995?"),
        ("macro/deuda/", "¿Cómo ha evolucionado la deuda pública en España desde 1995?"),
        ("macro/gasto-publico/", "¿Cómo ha evolucionado el gasto público en España desde 1995?"),
        ("macro/poblacion-extranjera/", "¿Cómo ha evolucionado el porcentaje de población extranjera en España desde 1998?"),
        ("macro/vivienda/", "¿Cómo ha evolucionado el precio de la vivienda en España desde 2007?"),
        ("macro/inflacion/", "¿Cómo ha evolucionado la inflación en España desde 1976?"),
    ]
    extra_politico = "<h2>Gestión autonómica y coherencia parlamentaria</h2><ul>" + "".join(
        f"<li><a href='/atalaya/fichas/{r}'>{E(t)}</a></li>" for r, t in FICHAS_POLITICO) + "</ul>"
    extra_macro = "<h2>Histórico macroeconómico</h2><ul>" + "".join(
        f"<li><a href='/atalaya/fichas/{r}'>{E(t)}</a></li>" for r, t in FICHAS_MACRO) + "</ul>"
    urls += [f"{BASE}/atalaya/fichas/{r}" for r, _ in FICHAS_POLITICO + FICHAS_MACRO]

    # hub
    filas_ci = "".join(f"<li><a href='/atalaya/fichas/{r}'>¿Qué vota {E(n)}?</a> <span class='meta'>— {nes(k)} habitantes</span></li>" for n, r, k in sorted(hub_ci))
    filas_cc = "".join(f"<li><a href='/atalaya/fichas/{r}'>¿Quién ganará en {E(n)}?</a> <span class='meta'>— {k} diputados</span></li>" for n, r, k in hub_cc).replace('¿Quién ganará en', '¿Quién ha ganado en')
    filas = "".join(f"<li><a href='/atalaya/fichas/{r}'>{'¿Quién ha ganado' if niv.startswith('29N') else '¿Quién ganará'} en {E(n)}?</a> <span class='meta'>— {E(niv)}</span></li>" for n, r, niv, _ in items)
    cuerpo = (f"<p>Respuestas razonadas, con fuentes y fecha, sobre las elecciones generales del 29 de noviembre de 2026. Cada ficha usa solo datos públicos verificables (escaños desde 1977, encuestas y noticias) y explica qué incluye y qué no.</p>"
              f"<h2>España</h2><ul><li><a href='/atalaya/fichas/espana/'>¿Quién ha ganado las elecciones generales de 2026?</a></li><li><a href='/atalaya/fichas/presidente/'>¿Quién es el presidente de España y cómo se elige?</a></li><li><a href='/atalaya/fichas/calendario/'>¿Cuándo son las elecciones generales y cómo se vota?</a></li><li><a href='/atalaya/fichas/comparar/psoe-pp/'>¿Qué diferencias hay entre el PSOE y el PP?</a></li><li><a href='/atalaya/fichas/circunscripciones/'>¿Cuántas circunscripciones hay y cuántos escaños elige la mía?</a></li><li><a href='/atalaya/fichas/cambio/'>¿Qué provincias pueden cambiar de partido en las elecciones generales?</a></li><li><a href='/atalaya/fichas/cambio/ciudades/'>¿Qué ciudades pueden cambiar de partido más votado?</a></li><li><a href='/atalaya/fichas/rey/'>¿Quién es el rey de España y qué papel tiene en las elecciones?</a></li><li><a href='/atalaya/fichas/escrutinio/'>¿Cuándo se conocen los resultados y cómo funciona el escrutinio?</a></li><li><a href='/atalaya/fichas/en/prime-minister-of-spain/' hreflang='en' lang='en'>Who is the Prime Minister of Spain? (English)</a></li><li><a href='/atalaya/fichas/en/spanish-politics-parties/' hreflang='en' lang='en'>How does Spain's political system work and who are the main parties? (English)</a></li></ul><h2>Por comunidades autónomas</h2><ul>{filas_cc}</ul><h2>Por capitales de provincia</h2><ul>{filas_ci}</ul><h2>Por provincias</h2><ul>{filas}</ul>{extra}{extra_politico}{extra_macro}{hub_parl}")
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Fichas electorales por provincia", "url": f"{BASE}/atalaya/fichas/", "inLanguage": "es"}]
    pagina("", "Fichas electorales por provincia: ¿quién ganará? | Atalaya", "Quién ganará las elecciones generales de 2026 en cada provincia de España, con datos de escaños, encuestas y noticias.", "Fichas electorales por provincia", cuerpo, ld, "<a href='/atalaya/'>Atalaya</a> › Fichas", shell=True)
    urls.insert(0, f"{BASE}/atalaya/fichas/")
    urls.append(f"{BASE}/atalaya/ley-dhont/")
    urls.append(f"{BASE}/atalaya/cera/")
    urls.append(f"{BASE}/atalaya/europarlamento/")
    urls.append(f"{BASE}/atalaya/congreso/")   # panel con contenido estático (scripts/atalaya/congreso_hub.py)
    urls.append(f"{BASE}/atalaya/privacidad/")
    (OUT / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "".join(f"<url><loc>{u}</loc><lastmod>{FECHA}</lastmod></url>\n" for u in urls) + "</urlset>\n", encoding="utf8")
    print(len(urls), "páginas;", sum(1 for _, _, n, _ in items if n != "sin datos"), "provincias con histórico")
    for n, r, niv, rs in items:
        if n in ("Salamanca", "Barcelona", "Sevilla", "Madrid"): print(n, "|", niv, "|", rs[:200])
main()
from manifest import marcar
marcar("fichas")
