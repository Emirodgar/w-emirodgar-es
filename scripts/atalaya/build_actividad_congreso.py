#!/usr/bin/env python3
"""Atalaya: actividad parlamentaria del Congreso (fase 1: votaciones, participación, cargos y retribuciones).

Fuentes oficiales (congreso.es):
  Votaciones: /es/opendata/votaciones  calendario de días con votación (diasVotaciones) y, por día, un zip con el JSON
              de cada votación: voto nominal de cada diputado (Sí / No / Abstención / No vota) y su grupo.
  Diputados:  buscador de diputados (searchDiputados, JSON) con el código de cada diputado de la legislatura, y su ficha
              pública con el «Histórico de cargos» (Mesa, portavocías, comisiones) y los enlaces a sus declaraciones.
  Retribuciones: /cem/regecodip, copiadas a mano en atalaya/data/parlamento/retribuciones_congreso.json (un bloque por año).

Salida (atalaya/data/parlamento/):
  congreso_votaciones_<leg>.json  todas las votaciones, en formato compacto (ver guardar_votaciones)
  congreso_cargos_<leg>.json      cargos y declaraciones de cada diputado
  actividad_congreso_<leg>.json        métricas por diputado y por grupo, calculadas a partir de los dos anteriores (las usan las fichas)
  actividad_congreso_panel_<leg>.json  versión ligera para /atalaya/actividad-parlamentaria/
  actividad_congreso_indice.json       legislaturas con datos

Repositorio histórico: nunca se borra nada. Las votaciones ya guardadas no se vuelven a descargar y los cargos ya leídos
se conservan aunque dejen de aparecer en la fuente.

Uso (raíz del repo):
  python scripts/atalaya/build_actividad_congreso.py              descarga lo que falte y recalcula
  python scripts/atalaya/build_actividad_congreso.py --calcular    solo recalcula con lo ya descargado
  python scripts/atalaya/build_actividad_congreso.py --leg 15      otra legislatura (por defecto, la de congreso.json)
"""
import argparse, io, json, os, re, subprocess, sys, time, unicodedata, zipfile
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
D = RAIZ / "atalaya/data/parlamento"
HOY = date.today().isoformat()
UA = "Mozilla/5.0 (compatible; atalaya-bot/1.0; +https://emirodgar.es)"
BASE = "https://www.congreso.es"
PAUSA = 0.8  # segundos entre peticiones: el Congreso es un servicio público, no hay prisa
ROM = {i: r for i, r in enumerate("Const. I II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI XVII".split())}

VOTO = {"sí": "S", "si": "S", "no": "N", "abstención": "A", "abstencion": "A", "no vota": "X"}
# Siglas de grupo en los JSON de votaciones -> nombre corto
GRUPOS = {"GP": "Popular", "GS": "Socialista", "GVOX": "VOX", "GSUMAR": "Sumar", "GR": "Republicano", "GJxCAT": "Junts",
          "GEH Bildu": "EH Bildu", "GV (EAJ-PNV)": "PNV", "GMx": "Mixto"}


def log(*a): print(*a, flush=True)


def curl(url, data=None):
    cmd = ["curl", "-sk", "-m", "120", "-A", UA, "-L", url]
    if data is not None: cmd[1:1] = ["-X", "POST", "--data", data]
    for i in range(3):
        r = subprocess.run(cmd, capture_output=True)
        if r.stdout and b"403 Forbidden" not in r.stdout[:600]:
            time.sleep(PAUSA); return r.stdout
        time.sleep(5 * (i + 1))
    raise RuntimeError(f"sin respuesta de {url}")


def texto(b):
    for enc in ("utf-8-sig", "cp1252"):
        try: return b.decode(enc)
        except UnicodeDecodeError: pass
    return b.decode("utf8", "replace")


def norm(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip()
def clave(apellidos_nombre): return norm(apellidos_nombre.replace(",", " "))   # mismo id que build_parlamento.py
def leer(p, defecto): return json.loads(p.read_text(encoding="utf8")) if p.exists() else defecto
def escribir(p, obj): p.write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")), encoding="utf8")


# ───────── votaciones ─────────
def guardar_votaciones(leg, dias_nuevos):
    """Formato compacto: dip = lista append-only de ids de persona; grp = lista append-only de siglas de grupo.
    Cada votación lleva v (un carácter por posición de dip: S, N, A, X = no vota, . = no figuraba) y g (índice de grupo en base36, . si no figuraba)."""
    p = D / f"congreso_votaciones_{leg}.json"
    db = leer(p, {"fuente": BASE + "/es/opendata/votaciones", "legislatura": leg, "dip": [], "nombres": {}, "grp": [], "dias": [], "votaciones": []})
    hechos = set(db["dias"]); pos = {k: i for i, k in enumerate(db["dip"])}; gpos = {g: i for i, g in enumerate(db["grp"])}
    vistos = {(x["s"], x["n"], x.get("sub", "")) for x in db["votaciones"]}
    url_cal = f"{BASE}/es/opendata/votaciones?p_p_id=votaciones&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view&targetLegislatura={ROM[leg]}"
    cal = texto(curl(url_cal))
    m = re.search(r"var diasVotaciones = \[([^\]]*)\]", cal)
    dias = sorted(set(re.findall(r"\d{8}", m.group(1)))) if m else []
    pend = [d for d in dias if d not in hechos]
    log(f"Votaciones {ROM[leg]}: {len(dias)} días con votación, {len(pend)} por descargar")
    for i, d in enumerate(pend, 1):
        f = f"{d[6:]}/{d[4:6]}/{d[:4]}"
        pag = texto(curl(f"{url_cal}&targetDate={f}"))
        zips = sorted(set(re.findall(r'href="(/webpublica/opendata/votaciones/[^"]+\.zip)"', pag)))
        jsons = sorted(set(re.findall(r'href="(/webpublica/opendata/votaciones/[^"]+/Votacion\d+/[^"]+\.json)"', pag)))
        docs = []
        for z in zips:
            try:
                zf = zipfile.ZipFile(io.BytesIO(curl(BASE + z)))
                docs += [texto(zf.read(n)) for n in sorted(zf.namelist()) if n.lower().endswith(".json")]
            except (zipfile.BadZipFile, RuntimeError) as e: log("  zip ilegible", z, e)
        if not docs:  # algunos días el zip solo trae imágenes: se piden los JSON sueltos
            for j in jsons:
                try: docs.append(texto(curl(BASE + j)))
                except RuntimeError as e: log("  ", e)
        n0 = len(db["votaciones"])
        for raw in docs:
            try: x = json.loads(raw)
            except json.JSONDecodeError: continue
            inf, tot, vs = x.get("informacion", {}), x.get("totales", {}), x.get("votaciones") or []
            k = (inf.get("sesion"), inf.get("numeroVotacion"), inf.get("tituloSubGrupo") or "")
            if k in vistos: continue
            vistos.add(k)
            for r in vs:
                kk = clave(r["diputado"])
                if kk not in pos: pos[kk] = len(db["dip"]); db["dip"].append(kk); db["nombres"][kk] = r["diputado"]
                g = r.get("grupo") or "?"
                if g not in gpos: gpos[g] = len(db["grp"]); db["grp"].append(g)
            v = ["."] * len(db["dip"]); gg = ["."] * len(db["dip"])
            for r in vs:
                i_ = pos[clave(r["diputado"])]
                v[i_] = VOTO.get((r.get("voto") or "").strip().lower(), "?")
                gg[i_] = "0123456789abcdefghijklmnopqrstuvwxyz"[gpos[r.get("grupo") or "?"]]
            fe = re.match(r"(\d+)/(\d+)/(\d{4})", inf.get("fecha", ""))
            db["votaciones"].append({
                "f": f"{fe[3]}-{int(fe[2]):02d}-{int(fe[1]):02d}" if fe else f"{d[:4]}-{d[4:6]}-{d[6:]}",
                "s": inf.get("sesion"), "n": inf.get("numeroVotacion"), "sub": inf.get("tituloSubGrupo") or "",
                "t": (inf.get("titulo") or "").strip(), "x": (inf.get("textoExpediente") or "").strip(), "xs": (inf.get("textoSubGrupo") or "").strip(),
                "asent": (tot.get("asentimiento") or "").lower().startswith("s"),
                "tot": {k2: tot.get(k2) for k2 in ("presentes", "afavor", "enContra", "abstenciones", "noVotan")},
                "v": "".join(v).rstrip("."), "g": "".join(gg).rstrip(".")})
        db["dias"].append(d)
        log(f"  [{i}/{len(pend)}] {d}: {len(db['votaciones']) - n0} votaciones")
        if i % 10 == 0 or i == len(pend):
            db["capturado"] = HOY; db["votaciones"].sort(key=lambda x: (x["f"], x["s"] or 0, x["n"] or 0, x["sub"])); escribir(p, db)
    db["capturado"] = db.get("capturado") or HOY
    db["votaciones"].sort(key=lambda x: (x["f"], x["s"] or 0, x["n"] or 0, x["sub"])); escribir(p, db)
    return db


# ───────── cargos ─────────
MES = {m: i for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(), 1)}
def fecha_larga(s):  # "Thu Apr 04 00:00:00 CEST 2024" -> 2024-04-04
    m = re.search(r"([A-Z][a-z]{2}) (\d\d) [\d:]+ \w+ (\d{4})", s or "")
    return f"{m[3]}-{MES[m[1]]:02d}-{m[2]}" if m else None


def limpio(html_):
    from html import unescape
    t = re.sub(r"<script.*?</script>|<style.*?</style>", "", html_, flags=re.S)
    t = re.sub(r"<[^>]+>", "\n", t); t = unescape(t)
    return [l.strip() for l in t.split("\n") if l.strip() and l.strip() not in ("(", ")")]


def ficha_cargos(cod, leg):
    url = (f"{BASE}/es/busqueda-de-diputados?p_p_id=diputadomodule&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view"
           f"&_diputadomodule_mostrarFicha=true&codParlamentario={cod}&idLegislatura={ROM[leg]}")
    h = texto(curl(url)); L = limpio(h)
    cargos = []
    if "Histórico de cargos" in L:
        i = L.index("Histórico de cargos") + 1
        fin = next((j for j in range(i, len(L)) if L[j] in ("Iniciativas Parlamentarias", "Intervenciones Parlamentarias", "Agenda")), len(L))
        blq = L[i:fin]; j = 0
        while j < len(blq):
            if j + 2 < len(blq) and blq[j + 2].startswith("desde el"):
                c = {"cargo": blq[j], "organo": blq[j + 1], "desde": fecha_larga(blq[j + 2]), "hasta": None}
                j += 3
                if j < len(blq) and blq[j].startswith("al "): c["hasta"] = fecha_larga(blq[j]); j += 1
                cargos.append(c)
            else: j += 1
    decl = []
    for href in sorted(set(re.findall(r'href="(/doc(?:bienes|acteco)/[^"]+\.pdf)"', h))):
        m = re.search(r"_(\d{8})\.pdf$", href)
        decl.append({"tipo": "bienes" if "/docbienes/" in href else "intereses", "fecha": f"{m[1][:4]}-{m[1][4:6]}-{m[1][6:]}" if m else None, "url": BASE + href})
    plena = next((fecha_larga(l) for l in L if l.startswith("Condición plena")), None)
    return {"cargos": cargos, "declaraciones": decl, "condicion_plena": plena, "url": url}


def guardar_cargos(leg, refrescar):
    p = D / f"congreso_cargos_{leg}.json"
    db = leer(p, {"fuente": BASE + "/es/busqueda-de-diputados", "legislatura": leg, "diputados": {}})
    q = (f"_diputadomodule_idLegislatura={leg}&_diputadomodule_genero=all&_diputadomodule_grupo=all&_diputadomodule_tipo=2"
         "&_diputadomodule_nombre=&_diputadomodule_apellidos=&_diputadomodule_formacion=all&_diputadomodule_filtroProvincias=[]&_diputadomodule_nombreCircunscripcion=")
    lista = json.loads(texto(curl(f"{BASE}/es/busqueda-de-diputados?p_p_id=diputadomodule&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view"
                                  "&p_p_resource_id=searchDiputados&p_p_cacheability=cacheLevelPage", q)))["data"]
    log(f"Diputados {ROM[leg]}: {len(lista)} registros en el buscador")
    hechos = 0
    for r in lista:
        k = clave(r["apellidosNombre"]); prev = db["diputados"].get(k, {})
        base = {"cod": r["codParlamentario"], "nombre": r["apellidosNombre"], "circ": r.get("nombreCircunscripcion"), "formacion": r.get("formacion"),
                "grupo": r.get("grupo"), "alta": r.get("fchAlta"), "baja": r.get("fchBaja"), "genero": r.get("genero")}
        if prev.get("leido") and not refrescar:
            prev.update({kk: vv for kk, vv in base.items() if vv}); db["diputados"][k] = prev; continue
        try: f = ficha_cargos(r["codParlamentario"], leg)
        except RuntimeError as e: log("  ", e); db["diputados"][k] = {**prev, **base}; continue
        viejos = {(c["cargo"], c["organo"], c["desde"]) for c in f["cargos"]}
        f["cargos"] += [c for c in prev.get("cargos", []) if (c["cargo"], c["organo"], c["desde"]) not in viejos]   # nunca se pierde un cargo leído
        db["diputados"][k] = {**prev, **base, **f, "leido": HOY}
        hechos += 1
        if hechos % 25 == 0: log(f"  {hechos} fichas leídas"); escribir(p, db)
    db["capturado"] = HOY; escribir(p, db)
    return db


# ───────── intervenciones ─────────
def minutos(a, b):
    try:
        h1, m1 = map(int, a.split(":")); h2, m2 = map(int, b.split(":"))
        d = (h2 * 60 + m2) - (h1 * 60 + m1)
        return d if 0 <= d <= 600 else None
    except (AttributeError, ValueError): return None


def guardar_intervenciones(leg, cerrada):
    """IntervencionesCronologicamente (un JSON de ~60 MB con toda la legislatura en curso) en formato compacto:
    tablas de textos repetidos (org, fase, obj, cargo, orador) y una fila por intervención
    [fecha, org, fase, obj, orador, cargo, inicio, fin, id_video]. Solo añade: la clave es (fecha, órgano, orador, inicio, objeto)."""
    p = D / f"congreso_intervenciones_{leg}.json"
    db = leer(p, {"fuente": BASE + "/es/opendata/intervenciones", "legislatura": leg, "tablas": {"org": [], "fase": [], "obj": [], "cargo": [], "orador": []}, "filas": []})
    if cerrada and db["filas"]: log(f"Intervenciones {ROM[leg]}: legislatura cerrada y ya descargada"); return db
    pag = texto(curl(BASE + "/es/opendata/intervenciones"))
    m = re.findall(r'href="(/webpublica/opendata/intervenciones/IntervencionesCronologicamente__\d+\.json)"', pag)
    if not m: log("AVISO: no encuentro el JSON de intervenciones"); return db
    datos = json.loads(texto(curl(BASE + m[0])))
    if not datos or datos[0].get("LEGISLATURA") != f"Leg.{leg}":
        log(f"Intervenciones: el fichero publicado es de {datos[0].get('LEGISLATURA') if datos else '¿?'}, no de la {ROM[leg]}"); return db
    T = db["tablas"]; idx = {k: {v: i for i, v in enumerate(T[k])} for k in T}
    def ix(k, v):
        v = re.sub(r"\s+", " ", (v or "")).strip()
        if v not in idx[k]: idx[k][v] = len(T[k]); T[k].append(v)
        return idx[k][v]
    vistos = {(f[0], f[1], f[4], f[6], f[3]) for f in db["filas"]}; n0 = len(db["filas"])
    for x in datos:
        if x.get("TIPOINTERVENCION") != "Intervención" or not x.get("ORADOR"): continue
        fe = re.match(r"(\d\d)/(\d\d)/(\d{4})", x.get("SESION") or "")
        if not fe: continue
        fila = [f"{fe[3]}-{fe[2]}-{fe[1]}", ix("org", x.get("ORGANO")), ix("fase", x.get("FASE")), ix("obj", x.get("OBJETOINICIATIVA")),
                ix("orador", x["ORADOR"]), ix("cargo", x.get("CARGOORADOR")), x.get("INICIOINTERVENCION") or "", x.get("FININTERVENCION") or "",
                (x.get("ENLACEDIFERIDO") or "").rsplit("/", 1)[-1]]
        k = (fila[0], fila[1], fila[4], fila[6], fila[3])
        if k in vistos: continue
        vistos.add(k); db["filas"].append(fila)
    db["filas"].sort(key=lambda f: (f[0], f[6]))
    db["capturado"] = HOY; escribir(p, db)
    log(f"Intervenciones {ROM[leg]}: {len(db['filas'])} ({len(db['filas']) - n0} nuevas)")
    return db


# ───────── iniciativas ─────────
TIPOS_INI = {"preguntas_escritas": "Preguntas escritas", "preguntas_orales": "Preguntas orales", "sol_informes": "Solicitudes de informe",
             "sol_comparecencia": "Solicitudes de comparecencia", "sol_comisiones": "Solicitudes de creación de comisiones", "declaraciones": "Declaraciones"}


def guardar_iniciativas(leg, refrescar):
    """Por diputado: el «cuadro estadístico» oficial (iniciativas firmadas, por tipo) y una muestra de sus 25 iniciativas más recientes
    con el número de firmantes de cada una (el listado completo exigiría decenas de miles de peticiones)."""
    p = D / f"congreso_iniciativas_{leg}.json"
    db = leer(p, {"fuente": BASE + "/es/iniciativas-diputado", "legislatura": leg, "diputados": {}})
    car = leer(D / f"congreso_cargos_{leg}.json", {"diputados": {}})["diputados"]
    hechos = 0
    for k, c in car.items():
        if not c.get("cod") or (db["diputados"].get(k, {}).get("leido") and not refrescar): continue
        u = (f"{BASE}/es/iniciativas-diputado?p_p_id=iniciativas&p_p_lifecycle=2&p_p_state=normal&p_p_mode=view&p_p_resource_id={{}}"
             f"&p_p_cacheability=cacheLevelPage&_iniciativas_codigo_diputado={c['cod']}&_iniciativas_legislatura={ROM[leg]}")
        try:
            cu = json.loads(texto(curl(u.format("datosCuadroEstadistico"), "_iniciativas_legislatura=&_iniciativas_codigo=&_iniciativas_numeroAcin=3&_iniciativas_tipoLlamada=D&_iniciativas_total=")))
        except (RuntimeError, json.JSONDecodeError) as e: log("  cuadro", k, e); continue
        li = {}
        if int(cu.get("total") or 0):   # sin iniciativas, el listado no devuelve JSON
            try:
                li = json.loads(texto(curl(u.format("filtrarListado"), "_iniciativas_legislatura=&_iniciativas_codigo=&_iniciativas_codigoOrgano=&_iniciativas_supertipo="
                                                                          "&_iniciativas_numeroAcin=3&_iniciativas_tipoLlamada=D&_iniciativas_paginaActual=1")))
            except (RuntimeError, json.JSONDecodeError) as e: log("  listado", k, e)
        muestra = []
        for x in (li.get("lista_iniciativas") or {}).values():
            autores = [a.strip() for a in re.split(r"<br\s*/?>", x.get("autor") or "") if a.strip()]
            muestra.append({"id": x.get("id_iniciativa"), "tipo": (x.get("tipo") or "").strip().rstrip("."), "titulo": (x.get("titulo") or "").strip(),
                            "presentada": x.get("fecha_presentado"), "resultado": x.get("resultado_tram"), "firmantes": len(autores)})
        tot = {t: int(cu.get(t) or 0) for t in TIPOS_INI}; tot["total"] = int(cu.get("total") or 0)
        prev = db["diputados"].get(k, {})
        db["diputados"][k] = {"cod": c["cod"], "totales": tot, "muestra": muestra or prev.get("muestra", []), "leido": HOY,
                              "historial": prev.get("historial", []) + ([{"fecha": prev["leido"], "totales": prev["totales"]}] if prev.get("totales") and prev["totales"] != tot else [])}
        hechos += 1
        if hechos % 25 == 0: log(f"  {hechos} diputados con iniciativas leídas"); escribir(p, db)
    db["capturado"] = HOY; escribir(p, db)
    log(f"Iniciativas {ROM[leg]}: {len(db['diputados'])} diputados ({hechos} leídos ahora)")
    return db


# ───────── métricas ─────────
CAMARA = [  # (patrón de cargo, patrón de órgano, clave de complemento) — el primero que encaja
    (r"^president", r"^mesa del congreso", "presidente"), (r"^vicepresident", r"^mesa del congreso", "vicepresidente_mesa"),
    (r"^secretari", r"^mesa del congreso", "secretario_mesa"),
    (r"^portavoz (adjunt|sustitut)", r"^(grupo|junta de portavoces)", "portavoz_adjunto"), (r"^portavoz", r"^(grupo|junta de portavoces)", "portavoz")]
COMISION = [(r"^president", "presidente_comision"), (r"^vicepresident", "vicepresidente_comision"), (r"^secretari", "secretario_comision"),
            (r"^portavoz adjunt", "portavoz_adjunto_comision"), (r"^portavoz", "portavoz_comision")]


SIN_LINEA = {"GMx", "?"}   # el Grupo Mixto reúne partidos distintos: no tiene una línea de voto común con la que comparar


def casar(claves_votos, claves_congreso):
    """Ids de las votaciones que no coinciden con congreso.json («cuesta rodriguez maria del socorro» frente a «cuesta rodriguez maria»):
    se casan si las palabras de uno contienen todas las del otro y solo hay un candidato."""
    eq = {}
    for k in claves_votos:
        if k in claves_congreso: continue
        a = set(k.split()); cand = [c for c in claves_congreso if (set(c.split()) <= a or a <= set(c.split())) and len(set(c.split()) & a) >= 3]
        if len(cand) == 1: eq[k] = cand[0]
    return eq


def vigente(c, dia):
    return (c.get("desde") or "") <= dia and (not c.get("hasta") or c["hasta"] >= dia)


def retribucion(cargos, madrid, dia, tabla):
    """Estimación mensual según la tabla oficial: asignación + indemnización + un complemento de Cámara + uno de Comisión
    (los de cada grupo no son acumulables: se toma el mayor de cada uno)."""
    comp = tabla["complementos"]; tot = lambda k: sum(comp[k].values())
    cam, com = [], []
    for c in cargos:
        if not vigente(c, dia): continue
        car, org = norm(c["cargo"]), norm(c["organo"])
        for pc, po, k in CAMARA:
            if re.search(pc, car) and re.search(po, org): cam.append(k); break
        else:
            if org.startswith("comision"):  # las subcomisiones y ponencias no tienen complemento
                for pc, k in COMISION:
                    if re.search(pc, car): com.append(k); break
    kc = max(cam, key=tot, default=None); kk = max(com, key=tot, default=None)
    if kc == "presidente": kk = None   # preside por su cargo varias comisiones (Reglamento, gastos reservados...): no se suma
    lineas = [("Asignación constitucional", tabla["asignacion"], True),
              ("Indemnización por gastos (" + ("electos por Madrid" if madrid else "otras circunscripciones") + ")", tabla["indemnizacion_madrid" if madrid else "indemnizacion_resto"], False)]
    for k in (kc, kk):
        if k:
            for concepto, v in comp[k].items(): lineas.append((f"{tabla['nombres'][k]}: {concepto}", v, concepto.startswith("Complemento")))
    return {"total": round(sum(v for _, v, _ in lineas), 2), "lineas": [{"concepto": a, "euros": v, "tributa": t} for a, v, t in lineas],
            "complementos": [k for k in (kc, kk) if k]}


def calcular(leg):
    cg = leer(RAIZ / "atalaya/data/parlamento/congreso.json", {})
    vot = leer(D / f"congreso_votaciones_{leg}.json", None); car = leer(D / f"congreso_cargos_{leg}.json", {"diputados": {}})
    ret = leer(D / "retribuciones_congreso.json", None)
    if not vot or not vot["votaciones"]: log("Sin votaciones descargadas: nada que calcular"); return
    eq = casar(vot["dip"], {m["p"] for m in cg.get("mandatos", []) if m["l"] == leg})
    dip, grp = [eq.get(k, k) for k in vot["dip"]], vot["grp"]
    gcode = lambda ch: grp[int(ch, 36)] if ch not in (".", "") else None
    nom = [x for x in vot["votaciones"] if not x["asent"] and x["v"]]
    # voto mayoritario de cada grupo en cada votación (entre quienes votan S/N/A)
    st = defaultdict(lambda: Counter())  # persona -> contadores
    rupt = defaultdict(list)             # persona -> votaciones en que votó distinto de su grupo
    acuerdo = defaultdict(Counter)       # (g1,g2) -> [coinciden, total]
    for idx, x in enumerate(nom):
        v, g = x["v"], x["g"]
        por_g = defaultdict(Counter)
        for i, ch in enumerate(v):
            if ch in "SNA" and gcode(g[i]) not in SIN_LINEA: por_g[gcode(g[i])][ch] += 1
        mayor = {gg: c.most_common(1)[0][0] for gg, c in por_g.items() if c}
        for i, ch in enumerate(v):
            if ch == ".": continue
            p = dip[i]; gg = gcode(g[i]); s = st[p]
            s["listado"] += 1
            if ch == "X": s["no_vota"] += 1; continue
            s["vota"] += 1; s[ch] += 1
            if gg in mayor and sum(por_g[gg].values()) >= 2:
                s["con_grupo_base"] += 1
                if ch == mayor[gg]: s["con_grupo"] += 1
                else: rupt[p].append({"i": idx, "voto": ch, "grupo": mayor[gg]})
        gs = sorted(mayor)
        for a in gs:
            for b in gs:
                acuerdo[(a, b)]["total"] += 1
                if mayor[a] == mayor[b]: acuerdo[(a, b)]["igual"] += 1
    # datos de mandato desde congreso.json (provincia, partido, vigencia) y cargos
    mand = {m["p"]: m for m in cg.get("mandatos", []) if m["l"] == leg}
    ultimo_dia = max(x["f"] for x in vot["votaciones"])
    tabla = ret["anios"][max(ret["anios"])] if ret else None
    # intervenciones: como diputado (Pleno / comisiones) y, aparte, como miembro del Gobierno
    itv = leer(D / f"congreso_intervenciones_{leg}.json", None); iv = defaultdict(Counter); iv_org = defaultdict(set)
    if itv:
        T = itv["tablas"]; eq_o = casar({clave(o) for o in T["orador"]}, set(mand))
        for f in itv["filas"]:
            cargo = T["cargo"][f[5]]; p_ = clave(T["orador"][f[4]]); p_ = eq_o.get(p_, p_)
            if p_ not in mand: continue
            mins = minutos(f[6], f[7]) or 0
            if cargo.startswith("Diputad"):
                c_ = iv[p_]; c_["n"] += 1; c_["min"] += mins; iv_org[p_].add(f[1])
                c_["pleno" if T["org"][f[1]] == "Pleno" else "comision"] += 1
                if T["fase"][f[2]] == "Pregunta-contestación": c_["preguntas"] += 1
            elif re.search(r"Ministr|del Gobierno", cargo): iv[p_]["gobierno"] += 1; iv[p_]["min_gobierno"] += mins
    ini = leer(D / f"congreso_iniciativas_{leg}.json", {"diputados": {}})["diputados"]
    iso_es = lambda d: "-".join(reversed(d.split("/"))) if d and d.count("/") == 2 else ""
    def iniciativas(p_):
        """Las declaraciones de bienes, actividades e intereses son obligatorias: no cuentan como iniciativas."""
        x = ini.get(p_)
        if not x: return None
        mu = sorted((m_ for m_ in x.get("muestra", []) if not (m_.get("tipo") or "").startswith("Declaración")),
                    key=lambda m_: iso_es(m_.get("presentada")), reverse=True)
        fs = [m_["firmantes"] for m_ in mu if m_.get("firmantes")]
        tot = dict(x["totales"]); tot["total"] = tot["total"] - tot.pop("declaraciones", 0)
        return {**tot, "muestra_n": len(fs), "firmantes_mediana": sorted(fs)[len(fs) // 2] if fs else None,
                "solo_pct": round(100 * sum(1 for f_ in fs if f_ == 1) / len(fs)) if fs else None, "recientes": mu[:10]}
    dips = {}
    for p in sorted(set(st) | set(car["diputados"])):
        s = st.get(p, Counter()); m = mand.get(p, {}); c = car["diputados"].get(p, {})
        cargos = c.get("cargos", [])
        fin = m.get("baja") or ultimo_dia
        dia_ref = min(fin, ultimo_dia) if m.get("baja") else ultimo_dia
        prov = m.get("c") or None
        # solo con la tabla del mismo año: para quien dejó el escaño antes, las cuantías actuales no le corresponden
        r = retribucion(cargos, prov == "28", dia_ref, tabla) if tabla and dia_ref[:4] == max(ret["anios"]) else None
        dips[p] = {
            "n": cg.get("personas", {}).get(p, {}).get("n") or c.get("nombre") or vot["nombres"].get(p, p),
            "pt": m.get("pt") or c.get("formacion"), "g": (m.get("g") or c.get("grupo") or "").replace("Grupo Parlamentario ", "").replace(" en el Congreso", ""),
            "c": prov, "cn": m.get("cn") or c.get("circ"), "alta": m.get("alta"), "baja": m.get("baja"), "vig": bool(m.get("vig")),
            "cod": c.get("cod"),
            "votaciones": s["listado"], "vota": s["vota"], "no_vota": s["no_vota"], "si": s["S"], "no": s["N"], "abst": s["A"],
            "participacion": round(100 * s["vota"] / s["listado"], 1) if s["listado"] else None,
            "con_grupo": round(100 * s["con_grupo"] / s["con_grupo_base"], 2) if s["con_grupo_base"] else None,
            "rupturas": len(rupt.get(p, [])),
            "rupturas_det": [{"f": nom[r_["i"]]["f"], "s": nom[r_["i"]]["s"], "n": nom[r_["i"]]["n"], "t": nom[r_["i"]]["t"], "x": nom[r_["i"]]["x"][:400],
                              "voto": r_["voto"], "grupo": r_["grupo"]} for r_ in rupt.get(p, [])],
            "cargos": cargos, "declaraciones": c.get("declaraciones", []), "url_congreso": c.get("url"),
            "retribucion": r, "retribucion_dia": dia_ref,
            "intervenciones": ({"n": iv[p]["n"], "minutos": iv[p]["min"], "pleno": iv[p]["pleno"], "comision": iv[p]["comision"], "preguntas": iv[p]["preguntas"],
                                "organos": len(iv_org[p]), "gobierno": iv[p]["gobierno"], "minutos_gobierno": iv[p]["min_gobierno"]} if itv else None),
            "iniciativas": iniciativas(p),
        }
    nombres_g = {g: GRUPOS.get(g, g) for g in grp}
    gs = sorted({a for a, _ in acuerdo})
    out = {
        "legislatura": leg, "capturado": vot.get("capturado"), "calculado": HOY,
        "fuentes": {"votaciones": vot["fuente"], "cargos": car.get("fuente"), "retribuciones": ret.get("fuente") if ret else None,
                    "intervenciones": itv["fuente"] if itv else None, "iniciativas": BASE + "/es/busqueda-de-iniciativas" if ini else None},
        "intervenciones_periodo": {"desde": itv["filas"][0][0], "hasta": itv["filas"][-1][0]} if itv and itv["filas"] else None,
        "periodo": {"desde": min(x["f"] for x in vot["votaciones"]), "hasta": ultimo_dia},
        "n_votaciones": len(vot["votaciones"]), "n_nominales": len(nom), "n_asentimiento": sum(1 for x in vot["votaciones"] if x["asent"]),
        "dias": len(vot["dias"]),
        "retribuciones": {"anio": max(ret["anios"]), **tabla} if tabla else None,
        "grupos": {g: nombres_g[g] for g in gs},
        "acuerdo_grupos": {f"{a}|{b}": round(100 * acuerdo[(a, b)]["igual"] / acuerdo[(a, b)]["total"], 1) for a in gs for b in gs if acuerdo[(a, b)]["total"]},
        "diputados": dips,
    }
    escribir(D / f"actividad_congreso_{leg}.json", out)
    # versión ligera para /atalaya/actividad-parlamentaria/ (sin textos de votaciones ni enlaces)
    def principal(cargos, dia):
        orden = ["Mesa del Congreso", "Junta de Portavoces"]
        vig = [c for c in cargos if vigente(c, dia) and c["organo"] != "Congreso de los Diputados"]
        vig.sort(key=lambda c: (orden.index(c["organo"]) if c["organo"] in orden else 2, 0 if not norm(c["cargo"]).startswith(("vocal", "adscrit", "miembro")) else 1))
        return f"{vig[0]['cargo']} · {vig[0]['organo']}" if vig else None
    panel = {k: out[k] for k in ("legislatura", "capturado", "calculado", "fuentes", "periodo", "intervenciones_periodo", "n_votaciones", "n_nominales", "n_asentimiento", "dias", "grupos", "acuerdo_grupos")}
    panel["diputados"] = [{"p": p, "n": d["n"], "g": d["g"], "pt": d["pt"], "c": d["c"], "cn": d["cn"], "vig": d["vig"], "alta": d["alta"], "baja": d["baja"],
                           "vt": d["votaciones"], "vo": d["vota"], "part": d["participacion"], "disc": d["con_grupo"], "rup": d["rupturas"],
                           "si": d["si"], "no": d["no"], "ab": d["abst"],
                           "nc": sum(1 for c in d["cargos"] if c["organo"].startswith(("Comisión", "Subcomisión"))),
                           "cargo": principal(d["cargos"], d["retribucion_dia"]), "ret": d["retribucion"]["total"] if d["retribucion"] else None,
                           "iv": (d["intervenciones"] or {}).get("n"), "ivm": (d["intervenciones"] or {}).get("minutos"),
                           "ivp": (d["intervenciones"] or {}).get("pleno"), "ivg": (d["intervenciones"] or {}).get("gobierno"),
                           "in": (d["iniciativas"] or {}).get("total"), "pe": (d["iniciativas"] or {}).get("preguntas_escritas"),
                           "po": (d["iniciativas"] or {}).get("preguntas_orales"), "fm": (d["iniciativas"] or {}).get("firmantes_mediana")}
                          for p, d in dips.items()]
    escribir(D / f"actividad_congreso_panel_{leg}.json", panel)
    legs = sorted(int(re.search(r"_(\d+)\.json$", f.name)[1]) for f in D.glob("actividad_congreso_panel_*.json"))
    escribir(D / "actividad_congreso_indice.json", {"legislaturas": legs, "actualizado": HOY})
    log(f"actividad_congreso_{leg}.json: {len(dips)} diputados, {len(nom)} votaciones nominales ({out['periodo']['desde']} a {ultimo_dia})")
    sin = [p for p in st if p not in mand]
    if sin: log(f"AVISO: {len(sin)} nombres de las votaciones no casan con congreso.json: {sin[:8]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--leg", type=int); ap.add_argument("--calcular", action="store_true"); ap.add_argument("--refrescar-cargos", action="store_true")
    a = ap.parse_args()
    leg = a.leg or leer(RAIZ / "atalaya/data/parlamento/congreso.json", {}).get("legislatura_actual") or 15
    if not a.calcular:
        guardar_votaciones(leg, None)
        cg = leer(RAIZ / "atalaya/data/parlamento/congreso.json", {})
        abierta = cg.get("legislatura_actual") == leg and not cg.get("disolucion")
        # los cargos cambian poco: con la legislatura abierta se releen los lunes (SEMANAL=1); cerrada, solo los que falten
        semanal = abierta and os.environ.get("SEMANAL") == "1"
        guardar_cargos(leg, a.refrescar_cargos or semanal)
        guardar_intervenciones(leg, not abierta)
        guardar_iniciativas(leg, semanal)
    calcular(leg)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
