"""Atalaya: bloque «Resultado del 29N» para las fichas de provincia y la nacional (lo invoca build_fichas.py).

Tras las elecciones del 29-11-2026 las fichas dejan de ser una previa: abren con el resultado y conservan debajo
el análisis previo, contrastado con lo que pasó. Solo usa datos del repositorio:
  - resultados provisionales por provincia: atalaya/data/resultados/congreso-2026-11/circunscripciones.json
  - resultado nacional: atalaya/data/resultados-29n.json
  - votos oficiales de julio de 2023: atalaya/data/resultados/congreso-2023-07/circunscripciones.json (Interior)
Cuando se carguen los datos oficiales del escrutinio general (Interior), basta con sustituir esos ficheros.
"""
NOM = {"PP": "PP", "PSOE": "PSOE", "VOX": "Vox", "SUMAR": "Sumar / Frente Amplio", "EH Bildu": "EH Bildu", "EAJ-PNV": "PNV",
       "B.N.G.": "BNG", "CCa": "Coalición Canaria", "JxCAT - JUNTS": "Junts", "ERC": "ERC", "U.P.N.": "UPN-PP",
       "ADELANTE ANDALUCÍA": "Adelante Andalucía", "COMPROMÍS": "Compromís", "SALF": "Se Acabó La Fiesta", "PODEMOS": "Podemos",
       "SY": "Soria ¡Ya!", "EXISTE": "Teruel Existe", "GBAI": "Geroa Bai", "Otros": "Otros"}
c1 = lambda x: f"{x:.1f}".replace(".", ",")
nes = lambda x: f"{x:,}".replace(",", ".")


def nom(k): return NOM.get(k, k)


def art(p):
    n = nom(p)
    return ("el " + n) if n in ("PP", "PSOE", "BNG", "PNV") else n


def _orden(v): return sorted(v.items(), key=lambda kv: (-kv[1][1], -kv[1][0]))


def provincia(c, pc, nombre, previa=None):
    """Devuelve (html, respuesta, faqs, lider) o None si no hay datos de 2026 para la provincia.
    `previa` = (partido que la ficha daba como primero, nivel de confianza) antes del 29N."""
    J, D, E = c["J"], c["D"], c["E"]
    R = J(D / "resultados/congreso-2026-11/circunscripciones.json")
    p = R["prov"].get(pc)
    if not p or not p.get("validos"): return None
    rc = ((J(D / "resultados/congreso-2023-07/circunscripciones.json") or {}).get("prov") or {}).get(pc)
    val = p["validos"]; tot = sum(s for _, s in p["v"].values())
    orden = _orden(p["v"])
    L, (lv, ls) = orden[0]
    seg = [x for x in sorted(p["v"].items(), key=lambda kv: -kv[1][0]) if x[0] != L and x[0] != "Otros"]
    por_votos = sorted(p["v"].items(), key=lambda kv: -kv[1][0])
    Lv = por_votos[0][0]
    margen = 100 * (por_votos[0][1][0] - por_votos[1][1][0]) / val if len(por_votos) > 1 else None
    part = 100 * p["votantes"] / p["censo"] if p.get("censo") else None
    # comparación con 2023
    filas, cambios = "", []
    for k, (vv, ss) in sorted(p["v"].items(), key=lambda kv: -kv[1][0]):
        v23 = (rc or {}).get("v", {}).get(k) if rc else None
        pct = 100 * vv / val
        if v23 and rc.get("validos"):
            p23 = 100 * v23[0] / rc["validos"]; d = pct - p23; ds = ss - v23[1]
            dtxt = "=" if abs(d) < 0.05 else f"{d:+.1f}".replace(".", ",").replace("-", "−") + " pts"
            dstxt = (f"{ds:+d}".replace("-", "−")) if ds else "="
            if ds: cambios.append(f"{nom(k)} {dstxt}")
        else:
            dtxt, dstxt = ("nueva lista" if k != "Otros" else "–"), (f"+{ss}" if ss else "–")
            if ss: cambios.append(f"{nom(k)} +{ss}")
        filas += f"<tr><td>{E(nom(k))}</td><td>{nes(vv)}</td><td>{c1(pct)} %</td><td><b>{ss}</b></td><td>{dtxt}</td><td>{dstxt}</td></tr>"
    if rc:  # escaños que tenía en 2023 una lista que ahora no los conserva ni aparece
        for k, (vv, ss) in rc["v"].items():
            if ss and k not in p["v"]: cambios.append(f"{nom(k)} −{ss}")
    l23 = None
    if rc:
        l23 = max(rc["v"].items(), key=lambda kv: kv[1][0])[0]
    esc_txt = f"{ls} de {tot} escaños"
    resp = (f"{art(L)[0].upper() + art(L)[1:]} ganó las elecciones generales del 29 de noviembre de 2026 en {nombre}"
            + (f" con {esc_txt}" if L == Lv else f" en escaños ({esc_txt}), aunque {art(Lv)} fue la lista más votada")
            + (f" y el {c1(100 * lv / val)} % de los votos válidos" if L == Lv else "") + ". "
            + (("Repite como partido más votado, como en 2023. " if l23 == Lv else f"En 2023 había ganado {art(l23)}: es un cambio de partido más votado. ") if l23 else "")
            + (f"Reparto de escaños: {', '.join(f'{nom(k)} {s}' for k, (_, s) in orden if s)}. " if tot else "")
            + (f"Participación: {c1(part)} %. " if part else "")
            + f"Votos del recuento provisional ({c1(p['escrutado'])} % escrutado), sin el voto exterior; escaños tras el escrutinio general, según la prensa.")
    if previa and previa[0]:
        pv = {"Vox": "VOX", "Sumar": "SUMAR", "Podemos": "PODEMOS"}.get(previa[0], previa[0])
        ok = pv == Lv
        prev_txt = (f"Antes de la votación, esta ficha situaba {('al ' + art(pv)[3:]) if art(pv).startswith('el ') else 'a ' + art(pv)} como primera fuerza (pronóstico: {previa[1]}): "
                    + ("el resultado lo confirma." if ok else f"no se cumplió, ganó {art(Lv)}."))
    else:
        prev_txt = ""
    h = (f"<h2>Resultado del 29N en {E(nombre)}</h2>"
         f"<p class='warn'>Recuento provisional ({c1(p['escrutado'])} % escrutado; captura de {E(R.get('capturado', ''))}). No incluye votos en blanco ni nulos y puede diferir en décimas del escrutinio oficial de las juntas electorales y del voto CERA. "
         f"Fuente: <a href='{E(R['fuente'])}' rel='nofollow noopener'>The Objective</a>.</p>"
         "<table><thead><tr><th>Lista</th><th>Votos</th><th>% válidos</th><th>Escaños</th><th>vs. 2023 (voto)</th><th>vs. 2023 (escaños)</th></tr></thead>"
         f"<tbody>{filas}</tbody></table>"
         + (f"<p>Movimiento de escaños respecto a julio de 2023: {E(', '.join(cambios))}.</p>" if cambios else (f"<p>El reparto de escaños es el mismo que en julio de 2023.</p>" if rc else ""))
         + (f"<p>Votaron {nes(p['votantes'])} de {nes(p['censo'])} electores (participación del {c1(part)} % sobre el censo de residentes en España).</p>" if part else "")
         + (f"<p>Diferencia entre la primera y la segunda lista: {c1(margen)} puntos.</p>" if margen is not None else "")
         + (f"<p>{E(prev_txt)}</p>" if prev_txt else ""))
    rn = J(D / "resultados-29n.json") if (D / "resultados-29n.json").exists() else {}
    cambio = next((x for x in rn.get("cambios_cera", []) if x["pc"] == pc), None)
    previo = next((x for x in rn.get("escanos_en_juego_cera_previo", []) if x["pc"] == pc), None)
    if cambio:
        h += f"<p class='warn'><b>El voto exterior cambió un escaño.</b> {E(cambio['t'])}. <a href='{E(cambio['fuente'])}' rel='nofollow noopener'>Fuente</a>.</p>"
        resp += f" {cambio['t']}."
    elif previo:
        h += (f"<p>El {E(previo['t'])} se decidió por {nes(previo['margen'])} votos en el recuento provisional. El voto exterior no lo movió, según los balances de prensa del escrutinio general. "
              f"<a href='{E(rn.get('escanos_en_juego_cera_fuente', ''))}' rel='nofollow noopener'>Fuente del margen</a>.</p>")
    faqs = [(f"¿Quién ganó las elecciones generales del 29N en {nombre}?", resp)]
    if tot: faqs.append((f"¿Cuántos diputados ha sacado cada partido en {nombre} el 29N?", f"{', '.join(f'{nom(k)}: {s}' for k, (_, s) in orden if s)} (de {tot}). Datos provisionales."))
    return h, resp, faqs, Lv


def nacional(c):
    """Bloque nacional del 29N para la ficha de España: (html, respuesta, faqs)."""
    J, D, E = c["J"], c["D"], c["E"]
    r = J(D / "resultados-29n.json")
    cg = r["congreso"]
    orden = sorted(cg.items(), key=lambda kv: (-kv[1]["escanos"], -kv[1]["votos"]))
    L, Ld = orden[0]; S, Sd = orden[1]
    bd = r.get("bloque_derecha") or {}
    N = {"PP": "PP", "PSOE": "PSOE", "VOX": "Vox", "SUMAR": "Frente Amplio (Sumar)", "BILDU": "EH Bildu", "JUNTS": "Junts", "ADELANTE": "Adelante Andalucía",
         "COMPROMIS": "Compromís", "PNV": "PNV", "CC": "Coalición Canaria", "UPN": "UPN-PP", "SALF": "Se Acabó La Fiesta", "PODEMOS": "Podemos"}
    filas = "".join(f"<tr><td>{E(N.get(k, k))}</td><td>{nes(v['votos'])}</td><td>{c1(v['pct'])} %</td><td><b>{v['escanos']}</b></td></tr>" for k, v in orden)
    resp = (f"El {N[L]} ganó las elecciones generales del 29 de noviembre de 2026 con {Ld['escanos']} escaños y el {c1(Ld['pct'])} % de los votos, "
            f"por delante del {N[S]} ({Sd['escanos']} escaños, {c1(Sd['pct'])} %) y de Vox ({cg['VOX']['escanos']}). "
            + (f"PP, Vox y UPN suman {bd['total']} escaños, por encima de la mayoría absoluta de {r['mayoria_absoluta']}. " if bd.get("total") else "")
            + f"La participación fue del {c1(r['participacion'])} % ({c1(r['participacion_2023'])} % en 2023). "
            "Escaños tras el voto exterior, según la prensa; votos del recuento provisional.")
    esc_pct = f"{r['escrutado_pct']:.2f}".replace(".", ",")
    h = (f"<h2>Resultado del 29N</h2><p class='warn'>Recuento provisional al {esc_pct} % escrutado para los votos, sin el voto exterior. {E(r.get('escanos_nota', ''))} "
         "Los votos y porcentajes pueden diferir en centésimas entre fuentes.</p>"
         "<table><thead><tr><th>Lista</th><th>Votos</th><th>%</th><th>Escaños</th></tr></thead>"
         f"<tbody>{filas}</tbody></table>"
         f"<p>Fuentes: " + ", ".join(f"<a href='{E(u)}' rel='nofollow noopener'>{E(u.split('/')[2])}</a>" for u in r["fuentes"]) + ".</p>")
    pr = J(D / "precision_29n.json") if (D / "precision_29n.json").exists() else None
    if pr and pr.get("mejor"):
        m = pr["mejor"]; cis = pr.get("cis") or {}
        rk = pr.get("ranking_ultima_por_empresa") or []
        siguen = ", ".join(f"{x['empresa']} ({c1(x['error_medio'])})" for x in rk[1:4])
        h += (f"<h2>¿Qué encuesta acertó más?</h2><p>Comparando el último sondeo de cada empresa con el resultado ({E(pr['criterio'])}), la más cercana fue {E(m['empresa'])} "
              f"({E(m['fecha'])}, muestra de {nes(m['muestra'])}), con un error medio de {c1(m['error_medio'])} puntos. "
              + (f"Le siguen {E(siguen)}. " if siguen else "")
              + "Más detalle en el <a href='/atalaya/encuestas/'>panel de encuestas</a>.</p>")
    sp = r.get("senado_provisional")
    if sp:
        h += ("<h2>Senado</h2><p>Senadores de elección directa en el recuento provisional (" + c1(sp["escrutado_pct"]) + " % escrutado): "
              + ", ".join(f"{E(k)} {v}" for k, v in sp["senadores"].items()) + f". {E(sp['nota'])} <a href='{E(sp['fuente'])}' rel='nofollow noopener'>Fuente</a>.</p>")
    pd = r.get("participacion_detalle")
    if pd:
        h += (f"<p>Votaron {nes(pd['votantes'])} de {nes(pd['electores_cere'])} electores residentes en España; hubo {nes(pd['blanco'])} votos en blanco y {nes(pd['nulos'])} nulos. {E(pd['nota'])}</p>")
    if r.get("cambios_cera"):
        h += ("<h2>Qué cambió con el voto exterior</h2><ul>" + "".join(f"<li>{E(x['t'])} (<a href='{E(x['fuente'])}' rel='nofollow noopener'>fuente</a>).</li>" for x in r["cambios_cera"])
              + "</ul><p>Es el único cambio que recoge la prensa. Otros escaños ajustados en el recuento provisional no se movieron:</p><ul>"
              + "".join(f"<li>{E(x['provincia'])}: {E(x['t'])} ({nes(x['margen'])} votos)</li>" for x in r.get("escanos_en_juego_cera_previo", []) if x["pc"] not in {y["pc"] for y in r["cambios_cera"]})
              + "</ul>")
    if r.get("calendario"):
        h += ("<h2>Calendario tras las elecciones</h2><table><thead><tr><th>Fecha</th><th>Hito</th></tr></thead><tbody>"
              + "".join(f"<tr><td>{E(x['fecha'])}</td><td>{E(x['t'])}" + (f" <a href='{E(x['fuente'])}' rel='nofollow noopener'>BOE</a>" if x.get('fuente') else "") + "</td></tr>" for x in r["calendario"])
              + "</tbody></table>")
    faqs = [("¿Quién ganó las elecciones generales del 29 de noviembre de 2026?", resp),
            ("¿Suman mayoría absoluta PP y Vox?", f"Sí: PP ({cg['PP']['escanos']}), Vox ({cg['VOX']['escanos']}) y UPN ({cg['UPN']['escanos']}) suman {bd.get('total')} escaños; la mayoría absoluta son {r['mayoria_absoluta']}.")]
    return h, resp, faqs


def comunidad(c, pcs, nombre, en_, ps):
    """Suma de las provincias de una comunidad: (html, respuesta, faqs) o None. `ps` = {pc: (nombre, ruta)}."""
    J, D, E = c["J"], c["D"], c["E"]
    R = J(D / "resultados/congreso-2026-11/circunscripciones.json")["prov"]
    if not all(R.get(pc, {}).get("validos") for pc in pcs): return None
    v, s = {}, {}
    for pc in pcs:
        for k, (vv, ss) in R[pc]["v"].items():
            v[k] = v.get(k, 0) + vv; s[k] = s.get(k, 0) + ss
    val = sum(R[pc]["validos"] for pc in pcs); N = sum(s.values())
    pv = sorted(v, key=lambda k: -v[k]); Lv = pv[0]
    reparto = ", ".join(f"{nom(k)} {s[k]}" for k in sorted(s, key=lambda k: (-s[k], -v[k])) if s[k])
    gan = {}
    for pc in pcs:
        g = max(R[pc]["v"].items(), key=lambda kv: kv[1][0])[0]; gan.setdefault(g, []).append(pc)
    resp = (f"{art(Lv)[0].upper() + art(Lv)[1:]} fue la lista más votada {en_} en las elecciones generales del 29 de noviembre de 2026, con el {c1(100 * v[Lv] / val)} % de los votos válidos. "
            f"Reparto de los {N} diputados: {reparto}. "
            + ("Ganó en todas sus provincias. " if len(gan) == 1 and len(pcs) > 1 else
               ("" if len(pcs) == 1 else "Por provincias: " + "; ".join(f"{nom(k)} en {', '.join(ps[x][0] for x in xs)}" for k, xs in gan.items()) + ". "))
            + "Votos del recuento provisional; escaños tras el voto exterior, según la prensa.")
    filas = "".join(f"<tr><td>{E(nom(k))}</td><td>{nes(v[k])}</td><td>{c1(100 * v[k] / val)} %</td><td><b>{s[k]}</b></td></tr>" for k in pv)
    h = (f"<h2>Resultado del 29N {E(en_)}</h2><p class='warn'>Suma de los recuentos provisionales de cada provincia (sin votos en blanco ni nulos ni voto CERA). "
         f"El detalle y la comparación con 2023 están en cada provincia: " + ", ".join(f"<a href='/atalaya/fichas/{ps[pc][1]}'>{E(ps[pc][0])}</a>" for pc in pcs) + ".</p>"
         f"<table><thead><tr><th>Lista</th><th>Votos</th><th>% válidos</th><th>Escaños</th></tr></thead><tbody>{filas}</tbody></table>")
    return h, resp, [(f"¿Quién ganó las elecciones generales del 29N {en_}?", resp)]
