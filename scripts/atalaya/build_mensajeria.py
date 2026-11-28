#!/usr/bin/env python3
"""Atalaya: canales públicos de Telegram de los partidos (ritmo, formatos y visualizaciones).

Lee la vista web pública t.me/s/<canal> de los canales con lectura «automatica» del catálogo
atalaya/data/canales_mensajeria.json (los que enlaza la web oficial del partido o se han confirmado). No usa cuenta ni clave.
También lee, sin clave, YouTube (feed RSS oficial del canal: últimos 15 vídeos con fecha y visualizaciones) y Bluesky (API pública:
publicaciones propias, sin respuestas ni reposts). Estas dos van a atalaya/data/redes.json para no mezclarse con el análisis de Telegram
(embudo y CIS leen mensajeria.json con semántica de Telegram). YouTube no da seguidores en el feed y Bluesky no da visualizaciones.
WhatsApp no tiene API ni RSS públicos: sus canales solo están en el catálogo (seguimiento manual).

Principio del proyecto: nunca se borra nada. Cada mensaje se archiva una vez, con su fecha de primera captura:
  atalaya/data/archivo/mensajeria/AAAA-MM-DD.jsonl.gz   mensajes vistos por primera vez ese día (texto recortado a 600 caracteres,
                                                        visualizaciones en el momento de la primera captura)
Salida viva:
  atalaya/data/mensajeria.json   por canal: seguidores (con su historial), mensajes por día, formatos, visualizaciones y últimos mensajes

Cortesía: una petición cada 2 s, identificada, pocas páginas por canal y parada ante cualquier 429/403.
Uso (raíz del repo): python3 scripts/atalaya/build_mensajeria.py [--paginas N] [--canal handle]
"""
import argparse, html, json, re, statistics, sys, time, unicodedata, urllib.error, urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import archivo                       # noqa: E402  (helpers del archivo inmutable)
from manifest import marcar         # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
D = RAIZ / "atalaya/data"
CATALOGO = D / "canales_mensajeria.json"
SALIDA = D / "mensajeria.json"
SALIDA_REDES = D / "redes.json"
CARP = D / "archivo" / "mensajeria"
UA = "Mozilla/5.0 (compatible; EmirodgarBot/1.0; +https://emirodgar.es/atalaya)"
PAUSA = 2.0
VENTANA_DIAS = 30


# Temas del mensaje por palabras clave (sin acentos), con los mismos nombres que el clasificador de prensa de Atalaya y los problemas del CIS.
# Un mensaje puede tocar varios temas. Es una clasificación transparente y burda: no distingue si se habla a favor o en contra.
TEMAS = {"vivienda": r"vivienda|alquiler|hipoteca|desahuci|inquilin|casero|okupa|ocupacion ilegal",
         "empleo": r"empleo|desempleo|\bparo\b|salario|sueldo|laboral|trabajador|jornada de|\bsmi\b|autonomos",
         "inmigración": r"inmigra|migrante|migratori|frontera|extranjer|regulariza|asilo|menores no acompanados",
         "sanidad": r"sanidad|sanitari|hospital|medico|listas de espera|salud publica|atencion primaria",
         "educación": r"educacion|escuela|colegio|universidad|profesor|docente|estudiante|becas",
         "medio ambiente": r"clima|ambiental|renovable|sequia|incendio forestal|contaminacion",
         "corrupción y justicia": r"corrupci|fraude|\bjuez|justicia|imputad|fiscal(?:ia)?\b|\buco\b|trama|malversaci|mordida",
         "economía": r"econom|impuesto|pension|inflacion|precios|deuda|presupuesto|banca|\bpib\b",
         "seguridad": r"seguridad|delincuen|policia|guardia civil|crimen|terroris"}


def temas_de(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    return [k for k, rx in TEMAS.items() if re.search(rx, t)]


def pedir(handle, antes=None):
    url = f"https://t.me/s/{handle}" + (f"?before={antes}" if antes else "")
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return r.read().decode("utf8", "replace")
    except urllib.error.HTTPError as e:
        if e.code in (403, 429): raise SystemExit(f"Telegram responde {e.code}: se detiene para no insistir")
        raise


def num(s):
    s = (s or "").strip().replace(",", ".")
    m = re.match(r"^([\d.]+)([KM]?)$", s)
    if not m: return None
    v = float(m.group(1)); return int(v * {"": 1, "K": 1e3, "M": 1e6}[m.group(2)])


def limpiar(t):
    t = re.sub(r"<br\s*/?>", " ", t); t = re.sub(r"<[^>]+>", "", t)
    return re.sub(r"\s+", " ", html.unescape(t)).strip()


def formato(bloque):
    f = []
    if "tgme_widget_message_photo_wrap" in bloque: f.append("imagen")
    if "tgme_widget_message_video_player" in bloque or "tgme_widget_message_roundvideo" in bloque: f.append("vídeo")
    if "tgme_widget_message_voice" in bloque: f.append("audio")
    if "tgme_widget_message_poll" in bloque: f.append("encuesta")
    if "tgme_widget_message_document" in bloque: f.append("documento")
    if "tgme_widget_message_link_preview" in bloque: f.append("enlace")
    return f or ["texto"]


def mensajes(pagina, handle):
    """Mensajes de una página de t.me/s: id, fecha, texto, formato, visualizaciones, reenviado."""
    out = []
    for b in re.split(r'<div class="tgme_widget_message_wrap', pagina)[1:]:
        p = re.search(r'data-post="([^"]+)"', b); d = re.search(r'<time datetime="([^"]+)"', b)
        if not p or not d: continue
        tx = re.search(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>', b, re.S)
        v = re.search(r'tgme_widget_message_views">([^<]+)<', b)
        out.append({"i": p.group(1), "n": int(p.group(1).split("/")[-1]), "f": d.group(1), "t": limpiar(tx.group(1))[:600] if tx else "",
                    "fmt": formato(b), "v": num(v.group(1)) if v else None, "fw": "tgme_widget_message_forwarded_from" in b})
    return out


def cabecera(pagina):
    og = re.search(r'<meta property="og:title" content="([^"]*)"', pagina)
    s = re.search(r'counter_value">([^<]+)</span> <span class="counter_type">subscribers', pagina)
    return (html.unescape(og.group(1)) if og else None), (num(s.group(1)) if s else None)


def leer_canal(handle, max_paginas, vistos):
    """Recorre hacia atrás hasta toparse con un mensaje ya archivado o agotar las páginas."""
    nuevos, titulo, subs, antes = [], None, None, None
    for k in range(max_paginas):
        pg = pedir(handle, antes)
        if k == 0: titulo, subs = cabecera(pg)
        ms = mensajes(pg, handle)
        if not ms: break
        nuevos += [m for m in ms if m["i"] not in vistos]
        if any(m["i"] in vistos for m in ms): break          # ya alcanzamos lo archivado
        antes = min(m["n"] for m in ms)
        time.sleep(PAUSA)
    return titulo, subs, nuevos


def pedir_url(url):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "es"}), timeout=25) as r:
            return r.read().decode("utf8", "replace")
    except urllib.error.HTTPError as e:
        if e.code in (403, 429): raise SystemExit(f"{url.split('/')[2]} responde {e.code}: se detiene para no insistir")
        raise


def leer_youtube(c, vistos):
    """Feed RSS del canal (últimos 15 vídeos). Sin seguidores. Id de archivo: yt:<handle>/<idVídeo>."""
    x = pedir_url("https://www.youtube.com/feeds/videos.xml?channel_id=" + c["channel_id"])
    titulo = html.unescape(re.search(r"<title>([^<]*)</title>", x).group(1))
    nuevos = []
    for e in re.findall(r"<entry>(.*?)</entry>", x, re.S):
        v = re.search(r"<yt:videoId>([^<]+)", e); f = re.search(r"<published>([^<]+)", e); t = re.search(r"<title>([^<]*)", e)
        vi = re.search(r'<media:statistics views="(\d+)"', e)
        if not v or not f: continue
        i = f"yt:{c['handle']}/{v.group(1)}"
        if i in vistos: continue
        nuevos.append({"i": i, "f": f.group(1), "t": limpiar(t.group(1))[:600] if t else "", "fmt": ["vídeo"], "v": int(vi.group(1)) if vi else None, "fw": False})
    return titulo, None, nuevos


def formato_bsky(emb):
    t = (emb or {}).get("$type", "")
    if "recordWithMedia" in t: return formato_bsky(emb.get("media"))
    if "images" in t: return ["imagen"]
    if "video" in t: return ["vídeo"]
    if "external" in t: return ["enlace"]
    return ["texto"]


def leer_bluesky(c, vistos, max_paginas):
    """API pública de Bluesky: publicaciones propias (sin respuestas ni reposts). Sin visualizaciones. Id de archivo: bsky:<handle>/<rkey>."""
    api = "https://public.api.bsky.app/xrpc/"; h = c["handle"]
    perfil = json.loads(pedir_url(api + "app.bsky.actor.getProfile?actor=" + h)); time.sleep(PAUSA)
    nuevos, cursor = [], None
    for k in range(max_paginas):
        r = json.loads(pedir_url(api + "app.bsky.feed.getAuthorFeed?filter=posts_no_replies&limit=50&actor=" + h + (f"&cursor={cursor}" if cursor else "")))
        ms = []
        for it in r.get("feed", []):
            p = it["post"]
            if it.get("reason") or p["author"]["did"] != perfil["did"]: continue
            rec = p["record"]
            ms.append({"i": f"bsky:{h}/{p['uri'].rsplit('/', 1)[-1]}", "f": rec.get("createdAt") or p["indexedAt"], "t": limpiar(rec.get("text", ""))[:600],
                       "fmt": formato_bsky(p.get("embed")), "v": None, "fw": False})
        nuevos += [m for m in ms if m["i"] not in vistos]
        cursor = r.get("cursor")
        if any(m["i"] in vistos for m in ms) or not cursor or not r.get("feed"): break
        time.sleep(PAUSA)
    return perfil.get("displayName"), perfil.get("followersCount"), nuevos


def prefijo(c):
    """Prefijo (en minúsculas) de los ids de archivo de un canal."""
    return {"youtube": f"yt:{c['handle']}/", "bluesky": f"bsky:{c['handle']}/"}.get(c["plataforma"], c["handle"] + "/").lower()


def url_mensaje(i):
    if i.startswith("yt:"): return "https://www.youtube.com/watch?v=" + i.rsplit("/", 1)[-1]
    if i.startswith("bsky:"):
        h, rk = i[5:].split("/"); return f"https://bsky.app/profile/{h}/post/{rk}"
    return "https://t.me/" + i


def archivados():
    todos = {}
    if CARP.exists():
        for f in sorted(CARP.glob("*.jsonl.gz")):
            for r in archivo.leer_lineas(f): todos[r["i"]] = r
    return todos


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--paginas", type=int, default=None); ap.add_argument("--canal")
    ap.add_argument("--sin-red", action="store_true", help="no consulta las redes: recalcula los ficheros solo con lo archivado")
    a = ap.parse_args()
    cat = json.loads(CATALOGO.read_text(encoding="utf8"))
    clave = lambda c: f"{c['plataforma']}:{c['handle']}"
    canales = [c for c in cat["canales"] if c["plataforma"] in ("telegram", "youtube", "bluesky") and c.get("lectura") == "automatica"]
    leer = [c for c in canales if not a.canal or c["handle"] == a.canal]
    arch = archivados(); vistos = set(arch)
    hist_prev = {}
    for f in (SALIDA, SALIDA_REDES):
        if f.exists():
            for c in json.loads(f.read_text(encoding="utf8"))["canales"]: hist_prev[f"{c.get('plataforma', 'telegram')}:{c['handle']}"] = c.get("historial_seguidores", [])
    ahora = datetime.now(timezone.utc); hoy = ahora.strftime("%Y-%m-%d")
    nuevos_total = []; info = {}
    for c in ([] if a.sin_red else leer):
        h = c["handle"]; pl = c["plataforma"]
        primera = not any(k.lower().startswith(prefijo(c)) for k in vistos)   # Telegram devuelve el id con su mayúscula canónica
        if pl == "telegram": titulo, subs, nuevos = leer_canal(h, a.paginas or (8 if primera else 3), vistos)
        elif pl == "youtube": titulo, subs, nuevos = leer_youtube(c, vistos)
        else: titulo, subs, nuevos = leer_bluesky(c, vistos, a.paginas or (4 if primera else 2))
        for m in nuevos: m["cap"] = hoy
        nuevos_total += nuevos; info[clave(c)] = (titulo, subs)
        print(f"{c['partido']:13s} {pl:8s} {h}: {len(nuevos)} nuevos, {subs} seguidores")
        time.sleep(PAUSA)
    # archivo inmutable: solo se añade
    if nuevos_total:
        fila = lambda m: {"i": m["i"], "f": m["f"], "t": m["t"], "fmt": m["fmt"], "v": m["v"], "fw": m["fw"], "cap": m["cap"]}
        archivo.anadir_al_dia(CARP, [fila(m) for m in nuevos_total])
    arch = archivados()
    salida = {"telegram": [], "redes": []}
    corte = (ahora - timedelta(days=VENTANA_DIAS)).strftime("%Y-%m-%dT")
    for c in canales:
        h = c["handle"]; pl = c["plataforma"]
        ms = sorted((r for r in arch.values() if r["i"].lower().startswith(prefijo(c))), key=lambda r: r["f"])
        titulo, subs = info.get(clave(c), (None, None))
        hist = hist_prev.get(clave(c), [])
        if subs and not any(x["f"] == hoy for x in hist): hist = hist + [{"f": hoy, "n": subs}]
        seg = subs or (hist[-1]["n"] if hist else c.get("seguidores"))
        rec = [m for m in ms if m["f"] >= corte]
        pd = Counter(m["f"][:10] for m in rec)
        dias = max(1, (ahora.date() - datetime.fromisoformat(rec[0]["f"][:10]).date()).days + 1) if rec else 1
        dias = min(dias, VENTANA_DIAS)
        vs = [m["v"] for m in rec if m["v"]]
        fm = Counter(f for m in rec for f in m["fmt"])
        fila_c = {"partido": c["partido"], "plataforma": pl, "handle": h, "url": c["url"], "nombre": titulo or c.get("nombre"), "origen": c["origen"],
                  "seguidores": seg, "historial_seguidores": hist,
                  "mensajes_archivados": len(ms), "primero": ms[0]["f"][:10] if ms else None, "ultimo": ms[-1]["f"][:10] if ms else None,
                  "ventana": {"dias": dias, "mensajes": len(rec), "por_dia": round(len(rec) / dias, 1), "vistas_total": sum(vs),
                              "vistas_mediana": int(statistics.median(vs)) if vs else None,
                              "vistas_por_seguidor": round(statistics.median(vs) / seg, 2) if vs and seg else None,
                              "temas": dict(Counter(t for m in rec for t in temas_de(m["t"])).most_common()), "con_tema": sum(1 for m in rec if temas_de(m["t"])),
                              "formatos": dict(fm.most_common()), "reenviados": sum(1 for m in rec if m["fw"]),
                              "serie": [{"f": d, "n": pd[d]} for d in sorted(pd)]},
                  "ultimos": [{"f": m["f"], "t": m["t"][:220], "u": url_mensaje(m["i"]), "v": m["v"], "fmt": m["fmt"]} for m in ms[-5:][::-1]]}
        salida["telegram" if pl == "telegram" else "redes"].append(fila_c)
    base = {"actualizado": ahora.replace(microsecond=0).isoformat(), "ventana_dias": VENTANA_DIAS}
    SALIDA.write_text(json.dumps({**base,
        "aviso": "Solo canales públicos de Telegram enlazados por la web de cada partido (o confirmados). Las visualizaciones son las de la primera captura de cada mensaje; los mensajes recientes pueden estar infravalorados. No es una medida de apoyo ni de alcance total. Los partidos sin canal confirmado no aparecen.",
        "canales": salida["telegram"]}, ensure_ascii=False, indent=1), encoding="utf8")
    if salida["redes"]:
        SALIDA_REDES.write_text(json.dumps({**base,
            "aviso": "Canales públicos de YouTube (feed RSS: últimos 15 vídeos, con las visualizaciones de la captura; sin seguidores) y de Bluesky (publicaciones propias, sin respuestas ni reposts; sin visualizaciones). Los canales sin confirmar se marcan en 'origen'.",
            "canales": salida["redes"]}, ensure_ascii=False, indent=1), encoding="utf8")
    marcar("mensajeria")
    print(len(nuevos_total), "mensajes nuevos;", len(arch), "archivados en total")


if __name__ == "__main__":
    main()
