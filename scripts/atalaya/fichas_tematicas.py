"""Atalaya: fichas de partido y de tema (estáticas, indexables). Las invoca build_fichas.py al final de su ejecución.

  /atalaya/fichas/partido/<siglas>/   encuestas, escaños 2023, posiciones por tema con cita, clima de prensa
  /atalaya/fichas/tema/<tema>/        qué posición tiene cada partido en ese tema (con cita y fuente) y cuánta prensa genera

Solo usa datos reales del repositorio (programas.json, escanos.json, noticias.json, sentimiento.json, encuestas medias).
Las posiciones proceden de programas anteriores, votaciones y declaraciones citadas: no son los programas de 2026.
"""
import json, re
from collections import Counter
from datetime import datetime

POS = {"favor": "A favor", "contra": "En contra", "matizada": "Matizada", "sin_posicion": "Sin posición"}
# Tema de programas.json -> tema del clasificador de prensa (solo los que coinciden con claridad)
TEMA_PRENSA = {"Vivienda": "vivienda", "Sanidad": "sanidad", "Empleo": "empleo", "Inmigración": "inmigración",
               "Modelo territorial": "modelo territorial", "Justicia": "corrupción y justicia"}
CSS_EXTRA = "<style>table.pos td,table.pos th{text-align:left;vertical-align:top}table.pos td:first-child{white-space:nowrap;font-weight:600}.chip{display:inline-block;padding:1px 8px;border-radius:10px;border:1px solid #d9e0ea;font-size:13px;white-space:nowrap}</style>"


def generar(c):
    E, BASE, FECHA, fecha_es, slug, nes, pagina, J, D = (c[k] for k in ("E", "BASE", "FECHA", "fecha_es", "slug", "nes", "pagina", "J", "D"))
    prog = J(D / "programas.json")
    partidos = prog["partidos"]; afs = prog["afirmaciones"]
    esc = J(D / "escanos.json")
    noticias = J(D / "noticias.json")["noticias"]
    sj = J(D / "sentimiento.json")["items"] if (D / "sentimiento.json").exists() else {}
    pinfo = {x["id"]: x for x in J(c["RAIZ"] / "elecciones-espana/data/2026-11-29/partidos.json")["partidos"]}
    cand = {x["partidoId"]: x for x in J(c["RAIZ"] / "elecciones-espana/data/2026-11-29/candidatos.json")["candidatos"]}
    # cargo vigente (politicos.json recoge cambios posteriores a la candidatura, p. ej. la dimisión de Sánchez el 30-11-2026)
    ORG = (J(c["D"] / "organos_partidos.json")["partidos"] if (c["D"] / "organos_partidos.json").exists() else {})
    CARGO = {x["nombre"]: x["cargo"] for x in J(c["D"] / "politicos.json")["politicos"] if x.get("nombre") and x.get("cargo")} if (c["D"] / "politicos.json").exists() else {}
    nacional, nsond, fsond = c["nacional"], c["nsond"], c["fsond"]
    orden = sorted(nacional, key=lambda p: -nacional[p])
    urls, hub_p, hub_t = [], [], []
    pidx = c.get("promesas_idx") or {}   # (siglas, tema) -> promesas; ver ficha_promesas.py
    seguro = lambda u: u if re.match(r"https?://", u or "") else "#"

    clas = []   # noticias con clasificación: (noticia, clasificación)
    for n in noticias:
        s = sj.get(n.get("i"))
        if s: clas.append((n, s))

    def prensa(filtro, n_min=15):
        """Resumen de prensa para las noticias clasificadas que cumplan el filtro; None si la muestra es demasiado corta."""
        sel = [(n, s) for n, s in clas if filtro(s)]
        if len(sel) < n_min: return None
        pos = sum(s["tono"] > 0 for _, s in sel); neg = sum(s["tono"] < 0 for _, s in sel); N = len(sel)
        return {"n": N, "pos": round(100 * pos / N), "neg": round(100 * neg / N), "neu": 100 - round(100 * pos / N) - round(100 * neg / N),
                "temas": [t for t, _ in Counter(s["tema"] for _, s in sel if s["tema"] != "otros").most_common(3)],
                "medios": Counter(n["m"] for n, _ in sel).most_common(5),
                "recientes": sorted(sel, key=lambda x: x[0]["f"], reverse=True)[:5]}

    def bloque_prensa(p, sujeto, con_temas=True):
        if not p: return f"<p>Todavía hay pocas noticias clasificadas sobre {E(sujeto)} para hacer una lectura fiable. Se actualizará cuando la muestra crezca.</p>"
        med = ", ".join(f"{E(m)} ({k})" for m, k in p["medios"])
        rec = "".join(f"<li><a href='{E(seguro(n['u']))}' rel='nofollow noopener'>{E(re.sub(chr(32)+'-'+chr(32)+'[^-]{3,60}$', '', n['t']))}</a> <span class='meta'>({E(n['m'])}, {fecha_es(n['f'])})</span></li>" for n, _ in p["recientes"])
        return (f"<p>De {p['n']} titulares recientes clasificados sobre {E(sujeto)}, un {p['neg']} % tiene tono negativo, un {p['neu']} % neutro y un {p['pos']} % positivo. "
                + (f"Temas más frecuentes: {E(', '.join(p['temas']) or 'sin un tema dominante')}. " if con_temas else "") + f"Medios que más lo recogen: {med}.</p>"
                f"<ul>{rec}</ul><p class='warn'>Clasificación automática hecha solo a partir del titular: es orientativa y mide el tono de la noticia, no la línea editorial del medio ni la opinión de la ciudadanía.</p>")

    def tabla_pos(a, columnas=None):
        filas = ""
        for pt in partidos:
            x = a["posiciones"].get(pt["id"]) or a["posiciones"].get(pt["siglas"])
            if not x: continue
            fu = f" <a href='{E(seguro(x['fuente']))}' rel='nofollow noopener'>fuente</a>" if x.get("fuente") else ""
            filas += f"<tr><td>{E(pt['siglas'])}</td><td><span class='chip'>{POS.get(x['posicion'], x['posicion'])}</span></td><td>{E(x.get('cita') or '')}{fu} <span class='meta'>{E(x.get('fecha') or '')}</span></td></tr>"
        return f"<table class='pos'><thead><tr><th>Partido</th><th>Posición</th><th>Cita y fuente</th></tr></thead><tbody>{filas}</tbody></table>"

    def ld_base(titulo, desc, ruta, nivel2, faqs):
        return [{"@context": "https://schema.org", "@type": "Article", "headline": titulo, "description": desc, "inLanguage": "es", "datePublished": FECHA, "dateModified": FECHA,
                 "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "publisher": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"},
                 "mainEntityOfPage": f"{BASE}/atalaya/fichas/{ruta}"},
                {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": a, "acceptedAnswer": {"@type": "Answer", "text": b}} for a, b in faqs]},
                {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"},
                    {"@type": "ListItem", "position": 2, "name": "Fichas", "item": f"{BASE}/atalaya/fichas/"},
                    {"@type": "ListItem", "position": 3, "name": nivel2, "item": f"{BASE}/atalaya/fichas/{ruta}"}]}]

    def fq(faqs):
        """FAQ visible (espejo exacto del FAQPage JSON-LD)."""
        return "<h2>Preguntas frecuentes</h2>" + "".join(f"<details><summary>{E(a)}</summary><p>{E(b)}</p></details>" for a, b in faqs)

    def lista_pos(a):
        """«PP a favor, PSOE en contra…» para una afirmación."""
        g = {}
        for pt in partidos:
            x = a["posiciones"].get(pt["id"]) or a["posiciones"].get(pt["siglas"])
            if x and x["posicion"] in POS and x["posicion"] != "sin_posicion": g.setdefault(POS[x["posicion"]].lower(), []).append(pt["siglas"])
        return "; ".join(f"{', '.join(v)} {k}" for k, v in g.items()) or "ningún partido tiene una posición clara documentada"

    aviso = ("<p class='warn'>Las posiciones proceden de programas anteriores, votaciones y declaraciones públicas recientes, cada una con su fuente. "
             "Los programas electorales de 2026 aún no se han publicado y pueden cambiarlas. Si no hay evidencia clara, figura «Sin posición».</p>")

    # ---------- partidos ----------
    # Partidos sin programa analizado pero con encuestas (SALF): ficha propia sin bloque de posiciones, con su canal de Telegram
    sin_prog = [{"id": x["id"], "siglas": x["siglas"], "nombre": x["nombre"]} for x in pinfo.values()
                if x["siglas"] == "SALF" and x["siglas"] not in {p["siglas"] for p in partidos}]
    canales = {k["partido"]: k for k in J(D / "mensajeria.json")["canales"]} if (D / "mensajeria.json").exists() else {}
    # eurodiputados en activo por partido (europarlamento.json) y enlace a su ficha (europarlamento_fichas.json)
    PT_EU = {"PP": ("PP",), "PSOE": ("PSOE", "PSC-PSOE"), "VOX": ("VOX",), "PODEMOS": ("PODEMOS",), "SALF": ("SALF",), "SUMAR": ("SMR",)}
    try:
        eu = J(D / "parlamento/europarlamento.json"); eu_sl = J(D / "parlamento/europarlamento_fichas.json")
        eu_act = [m for m in eu["mandatos"] if m["l"] == eu["legislatura_actual"] and m.get("vig")]
    except (OSError, KeyError, ValueError): eu, eu_sl, eu_act = None, {}, []
    try: cera_esc = J(D / "cera.json")["escanos"]   # escaños que el recuento CERA cambió de un partido a otro (con fuente)
    except (OSError, KeyError, ValueError): cera_esc = []
    def media_reciente(clave):
        """Media ponderada (raíz de la muestra) de los sondeos de ámbito estatal sin CIS, 30 días hasta el último que incluye al partido, de atalaya/data/encuestas.json."""
        s_ = [x for x in J(D / "encuestas.json")["encuestas"] if x.get("convocatoria") == "2026-11-29" and x.get("ambito") == "ES" and "cis" not in x["empresa"].lower() and clave in x["voto"]]
        if not s_: return None, 0, None
        ult = max(x["fecha"] for x in s_)
        r_ = [x for x in s_ if (datetime.fromisoformat(ult) - datetime.fromisoformat(x["fecha"])).days <= 30]
        w_ = [(x["voto"][clave], (x.get("muestra") or 1000) ** 0.5) for x in r_]
        return sum(v * w for v, w in w_) / sum(w for _, w in w_), len(r_), ult

    for pt in partidos + sin_prog:
        sin_pos = pt in sin_prog
        sig = pt["siglas"]; ruta = f"partido/{slug(sig)}/"
        esc_act = (pinfo.get(pt["id"]) or {}).get("escanosActuales")
        prov_primero = sum(1 for v in esc.values() if v["partidos"].get(sig) and v["partidos"][sig][-1] == max(s[-1] for s in v["partidos"].values()) and v["partidos"][sig][-1] > 0)
        pos_enc = orden.index(sig) + 1 if sig in nacional else None
        enc = f"{nacional[sig]:.1f}".replace(".", ",") if sig in nacional else None
        n_enc, f_enc = nsond, fsond
        if sin_pos:
            m_, n_enc, f_enc = media_reciente(sig); enc = f"{m_:.1f}".replace(".", ",") if m_ is not None else None
        cd = cand.get(pt["id"]) or {}
        # órgano de dirección entre congresos («comité federal») y sus reuniones (atalaya/data/organos_partidos.json)
        og = ORG.get(pt["id"]); org_html = ""; org_faq = None
        if og and og.get("reuniones"):
            g_ = og["organo"]; rs_ = og["reuniones"]; cv_ = [r for r in rs_ if r["estado"] == "convocado"]
            ult = [r for r in rs_ if r["estado"] == "celebrado"][:12]
            TIPO_ = {'consulta': 'consulta a la militancia', 'acuerdo': 'firma de acuerdo'}
            def _f(r): return fecha_es(r["fecha"]) if len(r["fecha"]) == 10 else r["fecha"]
            org_html = (f"<h2>{E(g_['nombre'])}: el órgano de dirección de {E(sig)}</h2><p>{E(g_.get('descripcion', ''))}"
                        + (f" Composición: {E(g_['miembros'].rstrip('.'))}." if g_.get("miembros") else "") + (f" Preside: {E(g_['preside'].rstrip('.'))}." if g_.get("preside") else "")
                        + f" <a href='{E(g_['fuente'])}' rel='nofollow noopener'>Fuente</a>.</p>"
                        + ("<p class='warn'>Convocado: " + "; ".join(f"{_f(r)}, {E(r['organo'])}: {E(r['motivo'])}" for r in cv_) + "</p>" if cv_ else "")
                        + f"<h3>Últimas reuniones y congresos</h3><ul>"
                        + "".join(f"<li><b>{_f(r)}</b> · {E(r['organo'])} ({E(TIPO_.get(r['tipo'], r['tipo']))}): {E(r['motivo'])}" + (f" {E(r['acuerdos'])}" if r.get("acuerdos") else "")
                                  + f" <a href='{E(r['fuente'])}' rel='nofollow noopener'>Fuente</a></li>" for r in ult)
                        + f"</ul><p class='meta'>Historial completo ({len(rs_)} reuniones documentadas) en la <a href='/atalaya/partidos/#{E(pt['id'])}'>pestaña Partidos de Atalaya</a>.</p>")
            org_faq = (f"¿Qué es el {g_['nombre']} de {sig}?", f"{g_.get('descripcion', '')}" + (f" Su última reunión documentada fue el {_f(ult[0])}: {ult[0]['motivo']}" if ult else "")
                       + (f" Hay una convocada el {_f(cv_[-1])}." if cv_ else ""))
        pos_cnt = Counter((a["posiciones"].get(pt["id"]) or a["posiciones"].get(sig) or {}).get("posicion") for a in afs)
        # respuesta
        partes = []
        if enc: partes.append(f"la media de encuestas le da un {enc} %" + (f" ({pos_enc}.º puesto)" if pos_enc and not sin_pos else ""))
        if esc_act: partes.append(f"tiene {esc_act} escaños en el Congreso disuelto")
        resp = f"{pt['nombre']}: " + ("; ".join(partes) if partes else "sin datos de encuesta suficientes") + "."
        if cd.get("nombre"): resp += f" Su candidato anunciado es {cd['nombre']}."
        # posiciones agrupadas por tema
        pos_html = ""
        for t in sorted({a["tema"] for a in afs}):
            filas = ""
            for a in (x for x in afs if x["tema"] == t):
                x = a["posiciones"].get(pt["id"]) or a["posiciones"].get(sig)
                if not x: continue
                fu = f" <a href='{E(seguro(x['fuente']))}' rel='nofollow noopener'>fuente</a>" if x.get("fuente") else ""
                filas += f"<tr><td>{E(a['texto'])}</td><td><span class='chip'>{POS.get(x['posicion'], x['posicion'])}</span></td><td>{E(x.get('cita') or '')}{fu} <span class='meta'>{E(x.get('fecha') or '')}</span></td></tr>"
            if filas: pos_html += f"<h3><a href='/atalaya/fichas/tema/{slug(t)}/'>{E(t)}</a></h3><table class='pos'><thead><tr><th>Afirmación</th><th>Posición</th><th>Cita y fuente</th></tr></thead><tbody>{filas}</tbody></table>"
        pr = prensa(lambda s, sig=sig: s["partido"] == sig)
        prop = sorted((tm, len(v)) for (s_, tm), v in pidx.items() if s_ == sig)
        prop_html = ("<h2>5. Propuestas de su programa electoral, por tema</h2><ul>" + "".join(
            f"<li><a href='/atalaya/fichas/partido/{slug(sig)}/{slug(tm)}/'>{E(tm)}</a> <span class='meta'>({n} propuestas con cita y página)</span></li>" for tm, n in prop) + "</ul>") if prop else ""
        tg = canales.get(sig)
        tg_html = (f"<h2>Canal de Telegram</h2><p>Su comunicación se concentra en <a href='{E(seguro(tg['url']))}' rel='nofollow noopener'>{E(tg['nombre'])}</a>, un canal público con {nes(tg['seguidores'])} seguidores. "
                   f"Atalaya archiva sus mensajes ({nes(tg.get('mensajes_archivados', 0))} desde el {fecha_es(tg['primero'])}); más datos en <a href='/atalaya/mensajeria/'>mensajería de los partidos</a>.</p>") if tg and tg.get("primero") else ""
        eur_html = ""
        if eu and PT_EU.get(sig.upper()):
            ms_ = sorted((m for m in eu_act if m.get("pt") in PT_EU[sig.upper()]), key=lambda m: eu["personas"][m["p"]]["n"])
            if ms_:
                gr_ = ", ".join(sorted({m.get("g") for m in ms_ if m.get("g")}))
                li_ = "".join(f"<li><a href='/atalaya/fichas/eurodiputado/{eu_sl[m['p']]}/'>{E(eu['personas'][m['p']]['n'])}</a>" + (f" <span class='meta'>({E(m['g'])})</span>" if m.get("g") else "") + "</li>" for m in ms_ if m["p"] in eu_sl)
                eur_html = (f"<h2>Eurodiputados de {E(sig)}</h2><p>{E(sig)} tiene {len(ms_)} {'eurodiputado' if len(ms_) == 1 else 'eurodiputados'} en activo en el Parlamento Europeo (X legislatura)"
                            + (f", en {'el grupo' if ',' not in gr_ else 'los grupos'} {E(gr_)}" if gr_ else "") + f".</p><ul>{li_}</ul>"
                            "<p class='meta'>Fuente: <a href='https://data.europarl.europa.eu/'>Parlamento Europeo</a>, datos capturados el " + fecha_es(eu["capturado"]) + ". Más en el <a href='/atalaya/europarlamento/'>panel del Parlamento Europeo</a>.</p>")
        cera_html = ""
        if cera_esc:
            gan = [e for e in cera_esc if e["a"] == sig]; per = [e for e in cera_esc if e["de"] == sig]
            frase = lambda e: f"en las generales de {e['eleccion'].replace('Generales ', '').replace(' 2', ' de 2')} en {e['provincia']}" + (" (una sola fuente consultada)" if 'sola fuente' in (e.get('nota') or '') else '')
            if gan or per:
                det = ""
                if gan: det += f"{E(sig)} ganó un escaño con el recuento CERA " + "; ".join(E(frase(e)) + (f" (a costa de {E(e['de'])})") for e in gan) + ". "
                if per: det += f"{E(sig)} perdió un escaño con el recuento CERA " + "; ".join(E(frase(e)) + (f" (a favor de {E(e['a'])})") for e in per) + ". "
            else:
                det = f"Ninguno de esos tres casos afecta a {E(sig)}. "
            cera_html = ("<h2>El voto CERA y " + E(sig) + "</h2><p>El voto CERA es el de los españoles que viven en el extranjero y su recuento llega unos días después de la noche electoral. "
                         "Según las fuentes consultadas, solo en tres elecciones generales (1993, 2019 y 2023) el recuento CERA ha cambiado el reparto de escaños de una provincia. " + det +
                         "Más datos en el <a href='/atalaya/cera/'>panel del voto CERA</a>.</p>")
        cuerpo = (f"{CSS_EXTRA}<p class='meta'>Actualizado el {fecha_es(FECHA)} · Elecciones generales del 29 de noviembre de 2026</p><p class='ans'>{E(resp)}</p>"
                  f"<h2>1. Encuestas</h2><p>" + (f"Media ponderada de {n_enc} sondeos de los 30 días previos al {fecha_es(f_enc)} (sin CIS): {E(sig)} {enc} %. " if enc else "No hay media de encuestas disponible para este partido. ") +
                  "Detalle en <a href='/elecciones-espana/'>Elecciones en España</a>.</p>"
                  f"<h2>2. Escaños en el Congreso</h2><p>" + (f"{E(sig)} cuenta con {esc_act} escaños en el Congreso disuelto (Congreso de los Diputados). " if esc_act else "") +
                  (f"{E(sig)} no tiene escaños en el Congreso disuelto: es un partido extraparlamentario. " if not esc_act else "") +
                  (f"En las generales de 2023 fue el partido con más escaños en {prov_primero} provincias (datos por provincia de <a href='https://es.wikipedia.org/wiki/Elecciones_generales_de_Espa%C3%B1a_de_2023'>Wikipedia</a>; las coaliciones pueden no atribuirse al partido)." if prov_primero else "") + "</p>"
                  + ("<h2>3. Qué posición tiene en cada tema</h2><p>Todavía no hay posiciones por tema de este partido: no ha publicado programa y no está entre los partidos analizados. Se añadirán cuando haya programa o declaraciones citables.</p>" if sin_pos else
                  f"<h2>3. Qué posición tiene en cada tema</h2>{aviso}"
                  f"<p>De {len(afs)} afirmaciones analizadas: a favor en {pos_cnt.get('favor', 0)}, en contra en {pos_cnt.get('contra', 0)}, matizada en {pos_cnt.get('matizada', 0)} y sin posición clara en {pos_cnt.get('sin_posicion', 0)}.</p>{pos_html}") +
                  f"<h2>4. Clima de prensa</h2>{bloque_prensa(pr, sig)}"
                  + prop_html + tg_html + eur_html + cera_html + org_html +
                  "<h2>Qué no incluye</h2><p class='warn'>No es un test de voto ni una recomendación. No usa todavía encuestas provinciales.</p>")
        faqs = [(f"¿Qué dicen las encuestas sobre {sig}?", (f"La media de encuestas le da un {enc} %." if enc else "No hay media de encuestas disponible para este partido.")),
                (f"¿Quién es el candidato de {sig} en 2026?", (f"{cd['nombre']} ({CARGO.get(cd['nombre']) or cd.get('cargo') or 'cabeza de lista anunciado'})." if cd.get("nombre") else "Aún no hay un candidato anunciado con los datos disponibles.")),
                (f"¿Cuántos escaños tiene {sig} en el Congreso?", (f"{esc_act} escaños en el Congreso disuelto." if esc_act else "No tiene representación en el Congreso disuelto según los datos cargados."))]
        if org_faq: faqs.append(org_faq)
        for tm in ([] if sin_pos else sorted({a["tema"] for a in afs})):
            sub_ = [a for a in afs if a["tema"] == tm]
            cn_ = Counter((a["posiciones"].get(pt["id"]) or a["posiciones"].get(sig) or {}).get("posicion") for a in sub_)
            det_ = ", ".join(f"{POS[k].lower()} en {v}" for k, v in cn_.items() if k in POS and k != "sin_posicion")
            faqs.append((f"¿Qué posición tiene {sig} sobre {tm.lower()}?",
                         (f"De {len(sub_)} {'afirmaciones analizadas' if len(sub_) != 1 else 'afirmación analizada'} sobre {tm.lower()}, {sig} está {det_}. " if det_ else f"No hay una posición clara documentada de {sig} sobre {tm.lower()} en las {len(sub_)} afirmaciones analizadas. ")
                         + "Cada posición se publica con su cita y su fuente."))
        cuerpo += fq(faqs) + "<p class='meta'>Cómo se obtienen estos datos: <a href='/atalaya/fichas/metodologia/'>metodología y fuentes</a>.</p>"
        titulo = f"{sig}: encuestas, escaños y posiciones por tema (elecciones 2026)"
        pagina(ruta, titulo, resp[:155], f"{pt['nombre']} ({sig}): encuestas, posiciones y prensa", cuerpo, ld_base(f"{pt['nombre']} ({sig})", resp, ruta, sig, faqs),
               f"<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › {E(sig)}")
        urls.append(f"{BASE}/atalaya/fichas/{ruta}"); hub_p.append((pt["nombre"], sig, ruta))

    # ---------- temas ----------
    # propuestas de los programas sobre voto exterior / CERA (promesas.json, con cita y página), agrupadas por tema
    import re as _re
    RX_CERA = _re.compile(r"voto exterior|voto CERA|residentes ausentes|voto rogado|votar desde el extranjero|voto (?:de|desde)[^.]{0,30}extranjero", _re.I)
    cera_prom = {}
    try:
        for x in J(D / "promesas.json")["promesas"]:
            if RX_CERA.search((x.get("enunciado") or "") + " " + (x.get("cita") or "")): cera_prom.setdefault(x["tema"], []).append(x)
    except (OSError, KeyError, ValueError): pass
    for t in sorted({a["tema"] for a in afs}):
        ruta = f"tema/{slug(t)}/"; sub = [a for a in afs if a["tema"] == t]
        cnt = {pt["siglas"]: (Counter((a["posiciones"].get(pt["id"]) or a["posiciones"].get(pt["siglas"]) or {}).get("posicion") for a in sub)) for pt in partidos}
        resumen = " ".join(f"{s}: {', '.join(f'{POS[k].lower()} en {v}' for k, v in cn.items() if k in POS and k != 'sin_posicion') or 'sin posición clara'}." for s, cn in cnt.items())
        resp = f"Posiciones de los partidos sobre {t.lower()} según {len(sub)} {'afirmaciones analizadas' if len(sub) != 1 else 'afirmación analizada'}. {resumen}"
        cuerpo = f"{CSS_EXTRA}<p class='meta'>Actualizado el {fecha_es(FECHA)} · Elecciones generales del 29 de noviembre de 2026</p><p class='ans'>{E(resp)}</p><h2>1. Posición de cada partido</h2>{aviso}"
        for a in sub: cuerpo += f"<h3>{E(a['texto'])}</h3>{tabla_pos(a)}"
        k = TEMA_PRENSA.get(t)
        if k:
            pr = prensa(lambda s, k=k: s["tema"] == k, n_min=10)
            cuerpo += f"<h2>2. Presencia en prensa</h2>{bloque_prensa(pr, t.lower(), False)}"
        if cera_prom.get(t):
            li = "".join(f"<li><b>{E(x['partido'])}</b> ({x['anio']}, p. {x['pagina']}): {E(x['enunciado'] if len(x['enunciado']) < 240 else x['enunciado'].rsplit(' ', 1)[0] + '…')}"
                         + (f" <a href='{E(seguro(x['url_documento']))}' rel='nofollow noopener'>programa</a>" if x.get("url_documento") else "") + "</li>" for x in cera_prom[t])
            cuerpo += ("<h2>Voto exterior (CERA) en los programas</h2><p>Propuestas de los programas sobre el voto de los españoles que viven en el extranjero (CERA), con su página de origen:</p>"
                       f"<ul>{li}</ul><p class='meta'>Datos del voto CERA y su peso en elecciones anteriores en el <a href='/atalaya/cera/'>panel del voto CERA</a>.</p>")
        pt_ = sorted((s_, len(v)) for (s_, tm), v in pidx.items() if tm == t)
        if pt_:
            cuerpo += (f"<h2>Propuestas de los programas electorales</h2><ul>" + "".join(
                f"<li><a href='/atalaya/fichas/partido/{slug(s_)}/{slug(t)}/'>Qué propone {E(s_)} sobre {E(t.lower())}</a> <span class='meta'>({n} propuestas con cita y página)</span></li>" for s_, n in pt_) + "</ul>")
        cuerpo += ("<h2>Otros temas</h2><ul>" + "".join(f"<li><a href='/atalaya/fichas/tema/{slug(x)}/'>{E(x)}</a></li>" for x in sorted({a['tema'] for a in afs}) if x != t) + "</ul>"
                   "<h2>Partidos</h2><ul>" + "".join(f"<li><a href='/atalaya/fichas/partido/{slug(p['siglas'])}/'>{E(p['nombre'])}</a></li>" for p in partidos) + "</ul>"
                   "<h2>Qué no incluye</h2><p class='warn'>No es un test de voto ni una recomendación, y no sustituye a los programas electorales de 2026, que aún no se han publicado.</p>")
        faqs = [(f"¿Qué propone cada partido sobre {t.lower()}?", resp)]
        for a in sub: faqs.append((f"¿Qué partidos defienden esto: {a['texto'].rstrip('.')}?", f"Según las fuentes citadas: {lista_pos(a)}."))
        cuerpo += fq(faqs) + "<p class='meta'>Cómo se obtienen estos datos: <a href='/atalaya/fichas/metodologia/'>metodología y fuentes</a>.</p>"
        pagina(ruta, f"{t}: qué propone cada partido (elecciones 2026)", resp[:155], f"{t}: ¿qué posición tiene cada partido?", cuerpo, ld_base(f"{t}: posición de cada partido", resp, ruta, t, faqs),
               f"<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › {E(t)}")
        urls.append(f"{BASE}/atalaya/fichas/{ruta}"); hub_t.append((t, ruta))

    # ---------- metodología y pruebas (página citable: de dónde sale cada dato y qué límites tiene) ----------
    npos = sum(1 for a in afs for x in a["posiciones"].values()); nfu = sum(1 for a in afs for x in a["posiciones"].values() if x.get("fuente"))
    ruta = "metodologia/"
    faqs = [("¿De dónde salen las posiciones de los partidos?", f"De programas electorales anteriores, votaciones parlamentarias y declaraciones públicas. Hay {npos} posiciones sobre {len(afs)} afirmaciones y {nfu} llevan enlace a su fuente."),
            ("¿Cómo se calcula la media de encuestas?", f"Es una media ponderada de {nsond} sondeos de los 30 días previos al {fecha_es(fsond)}, sin incluir el CIS."),
            ("¿Cómo se mide el clima de prensa?", f"Una clasificación automática del titular de {len(clas)} noticias recientes, que mide el tono de la noticia, no la línea editorial del medio."),
            ("¿Es una recomendación de voto?", "No. Atalaya documenta posiciones, encuestas y prensa con su fuente; no recomienda un partido ni predice resultados."),
            ("¿Se conservan las versiones anteriores de los datos?", "Sí. Los titulares, las clasificaciones y los cambios de cargos y escaños se archivan y no se borran.")]
    cuerpo = (f"{CSS_EXTRA}<p class='meta'>Actualizado el {fecha_es(FECHA)}</p>"
              "<p class='ans'>Atalaya publica solo datos con fuente citada y explica qué incluye y qué no. Esta página resume de dónde sale cada dato y cuáles son sus límites.</p>"
              "<h2>1. Posiciones de los partidos</h2>"
              f"<p>{npos} posiciones sobre {len(afs)} afirmaciones, de las que {nfu} tienen cita y enlace a la fuente. Proceden de programas anteriores, votaciones y declaraciones públicas; los programas electorales de 2026 pueden cambiarlas. Si no hay evidencia clara figura «Sin posición». Se consultan en las <a href='/atalaya/fichas/'>fichas por tema y por partido</a> y en el <a href='/programas-electorales/'>comparador de programas</a>.</p>"
              "<h2>2. Encuestas</h2>"
              f"<p>Media ponderada de {nsond} sondeos de los 30 días previos al {fecha_es(fsond)}, sin incluir el CIS. Detalle en <a href='/encuestas-elecciones-generales/'>Encuestas de las elecciones generales</a>.</p>"
              "<h2>3. Escaños</h2><p>Escaños por provincia desde 1977 a partir de Wikipedia y datos oficiales del Ministerio del Interior; las coaliciones pueden no atribuirse a un único partido.</p>"
              "<h2>4. Clima de prensa</h2>"
              f"<p>Titulares de medios nacionales, locales y de opinión recogidos por RSS y clasificados automáticamente (tono, tema y partido) a partir del titular. De {len(noticias)} noticias recientes, {len(clas)} están clasificadas. La clasificación es orientativa: no mide la línea editorial del medio, ni la opinión de la ciudadanía, ni propaganda encubierta.</p>"
              "<h2>5. Archivo</h2><p>Nada se borra: cada titular, cada clasificación y cada cambio en cargos y escaños se conserva con su fecha, de modo que cualquier cifra publicada puede contrastarse con su versión anterior.</p>"
              "<h2>Qué no es Atalaya</h2><p class='warn'>No es una encuesta, no predice resultados y no recomienda voto. Si detectas un error, escríbelo en <a href='https://emirodgar.es/sobre-mi'>la página de contacto</a> y se corrige con su fecha.</p>"
              "<h2>Cómo citar</h2><p>Atalaya (emirodgar.es/atalaya), «título de la ficha», fecha de actualización indicada en la página.</p>"
              + fq(faqs) + "<p class='meta'>Catálogo completo de fuentes: <a href='/atalaya/fuentes/'>Fuentes de datos</a>.</p>")
    pagina(ruta, "Metodología y fuentes de Atalaya: de dónde sale cada dato", "Cómo obtiene Atalaya las posiciones de los partidos, la media de encuestas, los escaños y el clima de prensa, con sus límites y su fuente.",
           "Metodología y fuentes de Atalaya", cuerpo, ld_base("Metodología y fuentes de Atalaya", "De dónde sale cada dato de Atalaya y qué límites tiene.", ruta, "Metodología", faqs),
           "<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › Metodología")
    urls.append(f"{BASE}/atalaya/fichas/{ruta}")

    hub = ("<h2>Por partido</h2><ul>" + "".join(f"<li><a href='/atalaya/fichas/{r}'>{E(n)}</a></li>" for n, _, r in hub_p) + "</ul>"
           "<h2>Por tema</h2><ul>" + "".join(f"<li><a href='/atalaya/fichas/{r}'>{E(n)}: ¿qué propone cada partido?</a></li>" for n, r in hub_t) + "</ul>" + "<p><a href='/atalaya/fichas/metodologia/'>Metodología y fuentes de Atalaya</a></p>")
    return hub, urls
