"""Atalaya: fichas del Congreso (estáticas, indexables). Las invoca build_fichas.py antes de generar las provincias.

  /atalaya/fichas/diputado/<nombre>/     una por cada diputado vigente de la legislatura actual (350)
  /atalaya/fichas/diputado/<nombre>/     y por cada uno de la legislatura anterior que no repite («fue diputado/a»)
  /atalaya/fichas/legislatura/<num>/     composición, grupos y renovación de la legislatura actual y de la anterior
  /atalaya/fichas/legislatura/           todas las legislaturas desde 1977: duración y renovación

El Senado queda fuera mientras su histórico esté incompleto (ver senado.json: historico_completo).
No se usa el campo «bio» de congreso.json: puede incluir datos personales (familia, etc.).
"""
import json, re
from collections import Counter
from datetime import datetime


def parlamento(c):
    """Devuelve (html para el índice de fichas, urls, {código de provincia: [(nombre, ruta, partido)]})."""
    E, BASE, FECHA, fecha_es, slug, pagina, J, D = (c[k] for k in ("E", "BASE", "FECHA", "fecha_es", "slug", "pagina", "J", "D"))
    prov_slug = c["prov_slug"]                                   # código INE -> (nombre, ruta de su ficha)
    cg = J(D / "parlamento" / "congreso.json")
    legs = cg["legislaturas"]; act = str(cg["legislatura_actual"]); disol = cg.get("disolucion")
    ident = lambda t: re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")
    nombre_leg = lambda l: legs[str(l)]["nombre"] if str(l) != "0" else "Legislatura Constituyente"
    rleg = lambda l: "legislatura/" + ("constituyente" if str(l) == "0" else ident(legs[str(l)]["nombre"].replace(" Legislatura", ""))) + "/"
    anios = lambda l: f"{legs[str(l)]['inicio'][:4]}–{(legs[str(l)]['fin'] or disol or '')[:4]}"
    nombres = {k: v["n"] for k, v in cg["personas"].items()}
    por_persona = {}
    for m in cg["mandatos"]: por_persona.setdefault(m["p"], []).append(m)
    vig = [m for m in cg["mandatos"] if str(m["l"]) == act and m.get("vig")]
    sigla = lambda pt: "pp" if pt == "PP" else "psoe" if "PSOE" in pt else "vox" if pt == "VOX" else "sumar" if pt == "SUMAR" else None
    grupo_de = lambda m: (m.get("g") or "").replace("Grupo Parlamentario ", "")
    bajas = [m for m in cg["mandatos"] if str(m["l"]) == act and not m.get("vig")]   # dejaron el escaño antes de la disolución
    ant = str(int(act) - 1); en_act = {m["p"] for m in vig + bajas}
    disol_ant = legs[ant].get("disolucion") or legs[ant]["fin"]
    vig_ant = [m for m in cg["mandatos"] if str(m["l"]) == ant and m.get("vig") and m.get("alta")]   # solo si se guardó el detalle de esa legislatura
    bajas_ant = [m for m in cg["mandatos"] if str(m["l"]) == ant and m.get("vig") is False and m.get("alta")]
    salen = [m for m in vig_ant + bajas_ant if m["p"] not in en_act]   # no siguen en la actual: su ficha se conserva en pasado
    por_grupo = lambda m: f", Grupo Parlamentario {grupo_de(m)}" if grupo_de(m) else ""   # al empezar la legislatura aún no hay grupos
    usados, rutas = set(), {}
    for m in sorted(vig, key=lambda m: m["p"]) + sorted(bajas, key=lambda m: m["p"]) + sorted(salen, key=lambda m: m["p"]):   # vigentes primero: sus rutas no cambian
        s = slug(nombres[m["p"]]); k = s; i = 2
        while k in usados: k = f"{s}-{i}"; i += 1
        usados.add(k); rutas[m["p"]] = f"diputado/{k}/"
    por_prov, urls = {}, []
    (D / "parlamento" / "fichas_diputados.json").write_text(json.dumps({k: f"/atalaya/fichas/{v}" for k, v in sorted(rutas.items())}, ensure_ascii=False), encoding="utf8")  # para /atalaya/actividad-parlamentaria/
    fuente = "<a href='https://www.congreso.es/es/opendata/diputados'>datos abiertos del Congreso de los Diputados</a>"

    def ld(titulo, desc, ruta, nivel):
        return [{"@context": "https://schema.org", "@type": "Article", "headline": titulo, "description": desc, "inLanguage": "es", "datePublished": FECHA, "dateModified": FECHA,
                 "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}, "mainEntityOfPage": f"{BASE}/atalaya/fichas/{ruta}"},
                {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"},
                    {"@type": "ListItem", "position": 2, "name": "Fichas", "item": f"{BASE}/atalaya/fichas/"},
                    {"@type": "ListItem", "position": 3, "name": nivel, "item": f"{BASE}/atalaya/fichas/{ruta}"}]}]

    # ---- actividad parlamentaria (build_actividad_congreso.py) ----
    ACS = sorted((J(f) for f in (D / "parlamento").glob("actividad_congreso_[0-9]*.json")), key=lambda a: -a["legislatura"])  # la más reciente primero
    num = lambda x, d=0: f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    eur = lambda x: num(x, 2) + " €"
    def mediana(xs):
        xs = sorted(x for x in xs if x is not None); n = len(xs)
        return None if not n else xs[n // 2] if n % 2 else (xs[n // 2 - 1] + xs[n // 2]) / 2
    grupo_corto = lambda a: a.get("g") or ""
    VOTO = {"S": "Sí", "N": "No", "A": "Abstención"}
    ROMANO = {14: "XIV", 15: "XV", 16: "XVI", 17: "XVII"}
    for ac in ACS:
        adip = ac["diputados"]; gs = {grupo_corto(a) for a in adip.values()}
        ac["_mp"] = {g: mediana(a["participacion"] for a in adip.values() if grupo_corto(a) == g and a["votaciones"] >= 50) for g in gs}
        ac["_md"] = {g: mediana(a["con_grupo"] for a in adip.values() if grupo_corto(a) == g and a["votaciones"] >= 50) for g in gs}
        ac["_mt"] = mediana(a["participacion"] for a in adip.values() if a["votaciones"] >= 50)
        larga = lambda a: a["votaciones"] >= 50 and not (a.get("intervenciones") or {}).get("gobierno")   # mandatos completos, sin ministros
        ac["_mi"] = {g: mediana((a.get("intervenciones") or {}).get("n") for a in adip.values() if grupo_corto(a) == g and larga(a)) for g in gs}
        ac["_mn"] = {g: mediana((a.get("iniciativas") or {}).get("total") for a in adip.values() if grupo_corto(a) == g and larga(a)) for g in gs}

    def actividad(p):
        return "".join(actividad_leg(p, ac) for ac in ACS)

    def actividad_leg(p, ac):
        a = ac["diputados"].get(p)
        if not a: return ""
        med_part, med_disc, med_part_all = ac["_mp"], ac["_md"], ac["_mt"]
        leg_n = nombre_leg(ac["legislatura"]); g = grupo_corto(a)
        h = f"<h2>Actividad en el Pleno ({E(leg_n)})</h2>"
        if a["votaciones"]:
            mp, md = med_part.get(g), med_disc.get(g)
            h += ("<ul>"
                  f"<li><b>Participación en votaciones: {num(a['participacion'], 1)} %</b>. Votó en {num(a['vota'])} de las {num(a['votaciones'])} votaciones nominales "
                  f"del Pleno celebradas mientras ocupaba escaño (incluye voto telemático). Mediana de su grupo: {num(mp, 1) if mp is not None else '–'} %; de la Cámara: {num(med_part_all, 1)} %.</li>"
                  f"<li>Sentido de sus votos: {num(a['si'])} a favor, {num(a['no'])} en contra y {num(a['abst'])} abstenciones.</li>")
            if a["con_grupo"] is not None:
                h += (f"<li><b>Votó con la mayoría de su grupo en el {num(a['con_grupo'], 1)} %</b> de las votaciones en que participó "
                      f"(mediana del grupo: {num(md, 1) if md is not None else '–'} %). Votó distinto en {num(a['rupturas'])} ocasiones.</li>")
            h += "</ul>"
            if a["rupturas_det"]:
                filas = "".join(f"<tr><td>{fecha_es(r['f'])}</td><td>{E(r['x'] or r['t'])}</td><td>{VOTO.get(r['voto'], r['voto'])}</td><td>{VOTO.get(r['grupo'], r['grupo'])}</td></tr>"
                                for r in a["rupturas_det"][-15:][::-1])
                extra = f" Se muestran las 15 más recientes de {num(a['rupturas'])}." if a["rupturas"] > 15 else ""
                h += (f"<details><summary>Votaciones en las que no siguió a su grupo</summary><table class='cal'><thead><tr><th>Fecha</th><th>Asunto</th><th>Su voto</th>"
                      f"<th>Mayoría del grupo</th></tr></thead><tbody>{filas}</tbody></table><p class='src'>{extra} Incluye errores de voto que luego se corrigieron en el acta, "
                      "votos de diputados que cambiaron de grupo y votaciones en que el grupo se dividió.</p></details>")
        else:
            h += "<p>No figura en ninguna votación nominal del Pleno de esta legislatura.</p>"
        iv, ini = a.get("intervenciones"), a.get("iniciativas")
        if iv or ini:
            h += f"<h2>Intervenciones e iniciativas ({E(leg_n)})</h2>"
        if iv:
            mi = ac["_mi"].get(g)
            if iv["n"]:
                h += (f"<p><b>Intervino {num(iv['n'])} veces como diputado/a</b>: {num(iv['pleno'])} en el Pleno y {num(iv['comision'])} en comisiones, "
                      f"en {num(iv['organos'])} órganos distintos, unos {num(iv['minutos'])} minutos en total. {num(iv['preguntas'])} fueron preguntas al Gobierno. "
                      f"Mediana de su grupo: {num(mi) if mi is not None else '–'} intervenciones.</p>")
            else:
                h += "<p>No consta ninguna intervención suya como diputado/a en el registro del Congreso.</p>"
            if iv["gobierno"]:
                h += (f"<p>Además intervino {num(iv['gobierno'])} veces como miembro del Gobierno (unos {num(iv['minutos_gobierno'])} minutos), "
                      "que no se suman a las anteriores.</p>")
        if ini and ini.get("total"):
            mn = ac["_mn"].get(g)
            filas = "".join(f"<tr><td>{E(n_)}</td><td>{num(ini[k])}</td></tr>" for k, n_ in (
                ("preguntas_escritas", "Preguntas escritas"), ("preguntas_orales", "Preguntas orales"), ("sol_informes", "Solicitudes de informe"),
                ("sol_comparecencia", "Solicitudes de comparecencia"), ("sol_comisiones", "Solicitudes de creación de comisiones")) if ini.get(k))
            h += (f"<p><b>Firmó {num(ini['total'])} iniciativa{'' if ini['total'] == 1 else 's'}</b> (mediana de su grupo: {num(mn) if mn is not None else '–'}), sin contar las declaraciones de bienes e intereses, que son obligatorias.</p>"
                  f"<table><thead><tr><th>Tipo</th><th>Firmadas</th></tr></thead><tbody>{filas}</tbody></table>")
            if ini.get("firmantes_mediana") and ini.get("muestra_n", 0) >= 5:
                h += (f"<p class='src'>Firmar no es lo mismo que redactar: los grupos presentan muchas preguntas en bloque con varios firmantes. "
                      f"En sus {ini['muestra_n']} iniciativas más recientes, la mediana es de {num(ini['firmantes_mediana'])} firmante(s) por iniciativa "
                      f"y firmó en solitario el {num(ini['solo_pct'])} %.</p>")
            if ini.get("recientes"):
                url_ini = lambda i: ("https://www.congreso.es/es/busqueda-de-iniciativas?p_p_id=iniciativas&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view"
                                     f"&_iniciativas_mode=mostrarDetalle&_iniciativas_legislatura={ROMANO.get(ac['legislatura'], '')}&_iniciativas_id={i}")
                h += ("<details><summary>Sus iniciativas más recientes</summary><ul>" + "".join(
                    f"<li>{E(r['tipo']) + ': ' if r.get('tipo') else ''}<a href='{E(url_ini(r['id']))}' rel='nofollow'>{E(r['titulo'][:220])}</a>"
                    f" <span class='meta'>({E(r.get('presentada') or '')}; {num(r['firmantes'])} firmante(s))</span></li>" for r in ini["recientes"]) + "</ul></details>")
        if a["cargos"]:
            filas = "".join(f"<tr><td>{E(c['cargo'])}</td><td>{E(c['organo'])}</td><td>{fecha_es(c['desde']) if c.get('desde') else '–'}</td>"
                            f"<td>{fecha_es(c['hasta']) if c.get('hasta') else 'actualidad'}</td></tr>"
                            for c in sorted(a["cargos"], key=lambda c: (c.get("desde") or ""), reverse=True))
            h += (f"<h2>Responsabilidades en la Cámara ({E(leg_n)})</h2><table class='cal'><thead><tr><th>Cargo</th><th>Órgano</th><th>Desde</th><th>Hasta</th></tr></thead>"
                  f"<tbody>{filas}</tbody></table>")
        r = a.get("retribucion")
        if r and ac.get("retribuciones"):
            filas = "".join(f"<tr><td>{E(l['concepto'])}</td><td>{eur(l['euros'])}</td></tr>" for l in r["lineas"])
            h += (f"<h2>Retribución oficial (estimación)</h2><p>Según las cuantías mensuales que publica el Congreso para {ac['retribuciones']['anio']} y los cargos que tenía "
                  f"el {fecha_es(a['retribucion_dia'])}:</p><table><thead><tr><th>Concepto</th><th>Euros al mes</th></tr></thead><tbody>{filas}"
                  f"<tr><th>Total mensual bruto</th><th>{eur(r['total'])}</th></tr></tbody></table>"
                  "<p class='src'>Es un cálculo con las tablas oficiales, no la nómina de esta persona. No incluye transporte, dietas de viajes oficiales ni la tarjeta de taxi, "
                  "que se pagan contra gasto. Quien es a la vez miembro del Gobierno cobra según el régimen de los altos cargos. Fuente: "
                  f"<a href='{E(ac['fuentes']['retribuciones'])}'>Congreso de los Diputados, régimen económico</a>.</p>")
        if a["declaraciones"]:
            h += f"<h2>Declaraciones de bienes e intereses ({E(leg_n)})</h2><ul>" + "".join(
                f"<li><a href='{E(d['url'])}' rel='nofollow'>Declaración de {'bienes y rentas' if d['tipo'] == 'bienes' else 'intereses económicos'}</a>"
                f"{' (' + fecha_es(d['fecha']) + ')' if d.get('fecha') else ''}</li>" for d in a["declaraciones"]) + "</ul>"
        h += ("<p class='warn'>Estas cifras miden lo que se puede contar, no la calidad del trabajo. Votar, intervenir o firmar mucho no equivale a trabajar mejor: un portavoz habla por su cargo y una pregunta firmada en bloque no dice quién la escribió. Los miembros del Gobierno, "
              "las bajas por enfermedad o maternidad y las suspensiones reducen la participación, y la disciplina de voto alta es la norma en el Congreso. "
              f"<a href='/atalaya/actividad-parlamentaria/'>Compara la actividad por grupo y provincia</a>.</p>"
              f"<p class='src'>Fuente: votaciones y fichas de <a href='https://www.congreso.es/es/opendata/votaciones'>datos abiertos del Congreso</a>"
              + (f", <a href='{E(a['url_congreso'])}' rel='nofollow'>ficha oficial</a>" if a.get("url_congreso") else "") + f". Datos hasta el {fecha_es(ac['periodo']['hasta'])}.</p>")
        return h

    bc = lambda t: f"<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › {E(t)}"
    f_disol = fecha_es(disol) if disol else None
    con_ficha = {act, ant} if vig_ant else {act}

    # ---- diputados ----
    for m in vig + bajas + salen:
        es_baja = not m.get("vig"); l_m = str(m["l"]); sale = l_m != act
        nom = nombres[m["p"]]; ruta = rutas[m["p"]]; pv = prov_slug.get(m["c"])
        carrera = sorted({x["l"] for x in por_persona[m["p"]]}); n = len(carrera)
        sg = sigla(m["pt"] or "")
        ppt = f"<a href='/atalaya/fichas/partido/{sg}/'>{E(m['pt'])}</a>" if sg else E(m["pt"] or "")
        lugar = pv[0] if pv else (m.get("cn") or "")
        terr = f"<a href='/atalaya/fichas/{pv[1]}'>{E(pv[0])}</a>" if pv else E(lugar)
        grupo = grupo_de(m)
        if es_baja:
            resp = (f"{nom} fue diputado/a del Congreso por {lugar} ({m['pt']}{por_grupo(m)}) en la {nombre_leg(l_m)}, "
                    f"del {fecha_es(m['alta'])} al {fecha_es(m['baja'])}, cuando dejó el escaño antes del final de la legislatura. "
                    f"Fue su {'primera' if n == 1 else f'{n}.ª'} legislatura en el Congreso.")
        elif sale:
            resp = (f"{nom} fue diputado/a del Congreso por {lugar} ({m['pt']}{por_grupo(m)}) en la {nombre_leg(l_m)}, "
                    f"hasta la disolución de las Cortes el {fecha_es(disol_ant)}. No ocupa escaño en la {nombre_leg(act)}. "
                    f"Fue su {'primera' if n == 1 else f'{n}.ª'} legislatura en el Congreso.")
        else:
            resp = (f"{nom} es diputado/a del Congreso por {lugar} ({m['pt']}{por_grupo(m)}) en la {nombre_leg(act)}. "
                    f"Es su {'primera' if n == 1 else f'{n}.ª'} legislatura en el Congreso.")
        filas = ""
        for l in carrera:
            nl = f"<a href='/atalaya/fichas/{rleg(l)}'>{E(nombre_leg(l))}</a>" if str(l) in con_ficha else E(nombre_leg(l))
            filas += f"<tr><td>{nl}</td><td>{anios(l)}</td></tr>"
        cuerpo = (f"<p class='meta'>Actualizado el {fecha_es(FECHA)}</p><p class='ans'>{E(resp)}</p>"
                  f"<h2>Datos del mandato</h2><ul><li>Partido: {ppt}</li><li>Grupo parlamentario: {E(grupo or 'todavía sin publicar')}</li><li>Circunscripción: {terr}</li>"
                  f"<li>Alta en la {E(nombre_leg(l_m))}: {fecha_es(m['alta'])}</li>"
                  + (f"<li>Baja: {fecha_es(m['baja'])}. El Congreso no publica el motivo en sus datos abiertos (renuncia, nombramiento incompatible, fallecimiento...); "
                     "su escaño pasó al siguiente de la lista.</li>" if es_baja else "")
                  + (f"<li>Las Cortes se disolvieron el {fecha_es(disol_ant) if sale else f_disol}.</li>" if (sale or f_disol) and not es_baja else "") + "</ul>"
                  + actividad(m["p"]) +
                  f"<h2>Legislaturas en el Congreso</h2><table><thead><tr><th>Legislatura</th><th>Años</th></tr></thead><tbody>{filas}</tbody></table>"
                  f"<p>Fuente: {fuente}. Solo se publican cargo, grupo y circunscripción: datos públicos del mandato, sin información personal.</p>"
                  f"<h2>Más fichas</h2><ul><li><a href='/atalaya/fichas/{rleg(l_m)}'>Todos los diputados de la {E(nombre_leg(l_m))}</a></li><li><a href='/atalaya/actividad-parlamentaria/'>Actividad parlamentaria por grupo y provincia</a></li>"
                  + (f"<li><a href='/atalaya/fichas/{pv[1]}'>Elecciones en {E(pv[0])}</a></li>" if pv else "") + "</ul>")
        # título distinto para las bajas: congreso_hub.py solo lista «…, diputado/a por …» (los 350 vigentes)
        cargo_t = "exdiputado/a" if es_baja or sale else "diputado/a"
        pagina(ruta, f"{nom}, {cargo_t} por {lugar} ({m['pt']}) | Atalaya", resp[:155], f"{nom}: {cargo_t} del Congreso", cuerpo, ld(nom, resp, ruta, nom), bc(nom))
        urls.append(f"{BASE}/atalaya/fichas/{ruta}")
        if not es_baja and not sale: por_prov.setdefault(m["c"], []).append((nom, ruta, m["pt"]))

    # ---- legislatura actual y anterior ----
    SIN = "Grupo todavía sin publicar"

    def ficha_legislatura(act, vig, bajas, disol):
        cerrada = bool(legs[act]["fin"]); f_disol = fecha_es(disol) if disol else None
        ruta = rleg(act); gr = Counter(grupo_de(m) or SIN for m in vig)
        veter = Counter(len({x["l"] for x in por_persona[m["p"]] if x["l"] <= int(act)}) for m in vig)
        nuevos = veter[1]; med = sum(k * v for k, v in veter.items()) / len(vig)
        med_s = f"{med:.1f}".replace(".", ",")
        resp = (f"La {nombre_leg(act)} del Congreso comenzó el {fecha_es(legs[act]['inicio'])}" + (f" y las Cortes se disolvieron el {f_disol}" if f_disol else "")
                + f". {'Terminó con' if cerrada else 'Tiene'} {len(vig)} diputados{'' if cerrada else ' vigentes'}; {nuevos} ({round(100 * nuevos / len(vig))} %) {'estaban' if cerrada else 'están'} en su primera legislatura y la media {'era' if cerrada else 'es'} de {med_s} legislaturas por diputado.")
        por_g = {}
        for m in sorted(vig, key=lambda m: nombres[m["p"]]): por_g.setdefault(grupo_de(m) or SIN, []).append(m)
        det = "".join(
            f"<details><summary>{E(g)} ({len(ms)})</summary><ul>"
            + "".join(f"<li><a href='/atalaya/fichas/{rutas[x['p']]}'>{E(nombres[x['p']])}</a> <span class='meta'>({E(x['pt'])}, {E((prov_slug.get(x['c']) or (x.get('cn'), ''))[0])})</span></li>" for x in ms)
            + "</ul></details>" for g, ms in sorted(por_g.items(), key=lambda kv: -len(kv[1])))
        tg = "".join(f"<tr><td>{E(g)}</td><td>{n}</td></tr>" for g, n in gr.most_common())
        cuerpo = (f"<p class='meta'>Actualizado el {fecha_es(FECHA)}</p><p class='ans'>{E(resp)}</p>"
                  f"<h2>Diputados por grupo parlamentario</h2><table><thead><tr><th>Grupo</th><th>Diputados</th></tr></thead><tbody>{tg}</tbody></table>"
                  f"<h2>Todos los diputados</h2>{det}"
                  + (f"<h2>Dejaron el escaño durante la legislatura ({len(bajas)})</h2><p>Renuncias, nombramientos incompatibles con el escaño y otras bajas; "
                     "a cada uno le sustituyó el siguiente de su lista.</p><ul>"
                     + "".join(f"<li><a href='/atalaya/fichas/{rutas[x['p']]}'>{E(nombres[x['p']])}</a> <span class='meta'>({E(x['pt'])}, "
                               f"{E((prov_slug.get(x['c']) or (x.get('cn'), ''))[0])}; baja el {fecha_es(x['baja'])})</span></li>"
                               for x in sorted(bajas, key=lambda x: (x.get("baja") or "", nombres[x["p"]])))
                     + "</ul>" if bajas else "")
                  + f"<p>Fuente: {fuente}. <a href='/atalaya/fichas/legislatura/'>Ver todas las legislaturas</a>.</p>")
        pagina(ruta, f"{nombre_leg(act)} del Congreso: diputados y grupos | Atalaya", resp[:155], f"{nombre_leg(act)}: diputados y grupos", cuerpo,
               ld(nombre_leg(act), resp, ruta, nombre_leg(act)), bc(nombre_leg(act)))
        urls.append(f"{BASE}/atalaya/fichas/{ruta}")

    ficha_legislatura(act, vig, bajas, disol)
    if vig_ant: ficha_legislatura(ant, vig_ant, bajas_ant, disol_ant)

    # ---- índice de legislaturas ----
    prev, filas = set(), ""
    for l in sorted(legs, key=int):
        ps = {m["p"] for m in cg["mandatos"] if str(m["l"]) == l}
        rep = f"{round(100 * len(ps & prev) / len(ps))} %" if prev and ps else "–"
        nom = f"<a href='/atalaya/fichas/{rleg(l)}'>{E(nombre_leg(l))}</a>" if l in con_ficha else E(nombre_leg(l))
        fin = legs[l].get("disolucion") or legs[l]["fin"] or disol
        dur = f"{(datetime.fromisoformat(fin) - datetime.fromisoformat(legs[l]['inicio'])).days / 365.25:.1f}".replace(".", ",") if fin else "–"
        filas += f"<tr><td>{nom}</td><td>{anios(l)}</td><td>{dur}</td><td>{len(ps)}</td><td>{rep}</td></tr>"
        prev = ps
    resp = (f"Desde 1977 ha habido {len(legs)} legislaturas del Congreso de los Diputados (la Constituyente y {len(legs) - 1} más). La tabla muestra la duración de cada una, "
            "cuántas personas ocuparon escaño y qué parte ya había estado en la anterior.")
    cuerpo = (f"<p class='meta'>Actualizado el {fecha_es(FECHA)}</p><p class='ans'>{E(resp)}</p>"
              f"<table><thead><tr><th>Legislatura</th><th>Años</th><th>Duración (años)</th><th>Personas con escaño</th><th>Ya estaban en la anterior</th></tr></thead><tbody>{filas}</tbody></table>"
              "<p class='warn'>«Personas con escaño» incluye a quienes entraron por sustitución durante la legislatura, por eso supera los 350 escaños. "
              "La XV Legislatura y las posteriores se miden hasta la disolución de las Cortes; la que está en curso no tiene duración.</p>"
              f"<p>Fuente: {fuente}.</p>")
    pagina("legislatura/", "Legislaturas del Congreso desde 1977: duración y renovación | Atalaya", resp[:155], "Legislaturas del Congreso de los Diputados desde 1977", cuerpo,
           ld("Legislaturas del Congreso", resp, "legislatura/", "Legislaturas"), bc("Legislaturas"))
    urls.append(f"{BASE}/atalaya/fichas/legislatura/")

    hub = (f"<h2>Congreso de los Diputados</h2><ul><li><a href='/atalaya/fichas/{rleg(act)}'>{E(nombre_leg(act))}: {len(vig)} diputados y grupos</a></li>"
           "<li><a href='/atalaya/fichas/legislatura/'>Legislaturas desde 1977</a></li><li>Cada ficha de provincia lista a sus diputados.</li></ul>")
    return hub, urls, por_prov
