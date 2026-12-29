"""Atalaya: ficha «¿Quién es el presidente de España y cómo se elige?» (la invoca build_fichas.py).

Responde a la demanda real de los asistentes de IA (prompts «quién es el presidente de España», «gobierno de España»,
«cómo se elige al presidente y cuánto dura su mandato»). Usa solo:
  - candidatos y convocatoria (elecciones-espana/data/2026-11-29): candidatos, hitos y fecha de disolución
  - legislatura vigente (atalaya/data/parlamento/congreso.json)
  - la investidura (atalaya/data/investidura.json): fechas, votos anunciados y cronología
  - artículos de la Constitución Española (98, 99, 101, 113, 115), citados como norma, no como opinión
Los datos históricos (presidentes desde 1977) son hechos públicos con fuente.
"""
from datetime import datetime

CE = "https://www.boe.es/buscar/act.php?id=BOE-A-1978-31229"
# (nombre, partido, desde, hasta). Años de toma de posesión y cese; hechos públicos (La Moncloa / Wikipedia).
PRESIDENTES = [
    ("Adolfo Suárez", "UCD", "1976", "1981"), ("Leopoldo Calvo-Sotelo", "UCD", "1981", "1982"),
    ("Felipe González", "PSOE", "1982", "1996"), ("José María Aznar", "PP", "1996", "2004"),
    ("José Luis Rodríguez Zapatero", "PSOE", "2004", "2011"), ("Mariano Rajoy", "PP", "2011", "2018"),
    ("Pedro Sánchez", "PSOE", "2018", "actualidad (en funciones desde el 1-12-2026)"),
]
# Los hechos posteriores al 29N y la investidura están en atalaya/data/investidura.json (a mano, con fuente).
POS = [("si", "Ha anunciado que votará a favor"), ("no", "Ha anunciado que votará en contra"), ("sin_decidir", "No ha decidido su voto"),
       ("sin_audiencia", "No acudió a las consultas del Rey")]


def construir(c, nac):
    E, FECHA, fecha_es, J, RAIZ, D = (c[k] for k in ("E", "FECHA", "fecha_es", "J", "RAIZ", "D"))
    conv = J(RAIZ / "elecciones-espana/data/2026-11-29/convocatoria.json")
    cands = J(RAIZ / "elecciones-espana/data/2026-11-29/candidatos.json")["candidatos"]
    parl = J(D / "parlamento/congreso.json")
    leg = parl["legislaturas"][str(parl["legislatura_actual"])]
    hitos = {h["titulo"]: h for h in conv["hitos"]}
    disol = fecha_es(hitos["Publicación en el BOE"]["fecha"])   # de la convocatoria: congreso.json la pierde al empezar otra legislatura
    principales = [x for x in cands if x["partidoId"] in ("PSOE", "PP", "VOX", "SUMAR", "PODEMOS") and x["nombre"]]

    inv = J(D / "investidura.json")
    enl = lambda fs: ", ".join(f"<a href='{E(u)}'{'' if u.startswith('/') else ' rel=nofollow'}>{E(t)}</a>" for t, u in fs)
    si = sum(v["escanos"] for v in inv["votos"] if v["posicion"] == "si")
    d1, d2, jura = (fecha_es(inv[k]) for k in ("debate_inicio", "debate_fin", "jura_prevista"))
    resp = (f"El presidente del Gobierno de España es Pedro Sánchez (PSOE), en funciones desde el 1 de diciembre de 2026. Alberto Núñez Feijóo (PP) todavía no es presidente: "
            f"el Rey lo propuso como candidato el {fecha_es(inv['propuesta'])} y el Congreso debatirá su investidura el {d1.split(' de ')[0]} y el {d2}. "
            f"Tiene {si} votos anunciados (PP, Vox y UPN) y necesita 176. Si es elegido, la prensa sitúa su toma de posesión el {jura}; hasta entonces, Sánchez sigue en funciones.")
    post = ("<style>td,th{text-align:left!important}</style><h2>Investidura de Feijóo: fechas y votos</h2><table><thead><tr><th>Fecha</th><th>Qué pasa</th><th>Estado</th></tr></thead><tbody>"
            f"<tr><td>{d1}</td><td>Empieza el debate con el discurso de Feijóo, previsto a las 12:00</td><td>Convocado; hora prevista</td></tr>"
            f"<tr><td>{d2}</td><td>Sigue el debate y se vota, en torno al mediodía. Necesita 176 síes</td><td>Convocado; hora prevista</td></tr>"
            f"<tr><td>{jura}</td><td>Jura o promesa ante el Rey, si gana la votación</td><td>Previsión de prensa, no oficial</td></tr></tbody></table>"
            "<p>Si no llegara a 176 en la primera votación, habría otra 48 horas después, en la que basta con más síes que noes.</p>"
            "<table><thead><tr><th>Posición</th><th>Partidos</th><th>Escaños</th></tr></thead><tbody>"
            + "".join(f"<tr><td>{t}</td><td>" + ", ".join(f"{E(v['partido'])} ({v['escanos']})" for v in inv["votos"] if v["posicion"] == k)
                      + f"</td><td>{sum(v['escanos'] for v in inv['votos'] if v['posicion'] == k)}</td></tr>" for k, t in POS)
            + f"</tbody></table><p class='src'>{E(inv['votos_nota'])} Fuentes: {enl(inv['votos_fuentes'])}.</p>"
            f"<h3>¿Entrará Vox en el Gobierno?</h3><p>{E(inv['coalicion']['texto'])} Fuentes: {enl(inv['coalicion']['fuentes'])}.</p>"
            "<h2>Quién es quién en el relevo</h2><ul><li><a href='/atalaya/fichas/politico/feijoo/'>Alberto Núñez Feijóo</a>: candidato a la Presidencia, trayectoria y qué cumplió en Galicia.</li>"
            "<li><a href='/atalaya/fichas/politico/sanchez/'>Pedro Sánchez</a>: presidente en funciones, trayectoria y salida.</li></ul>"
            "<h2>Qué ha pasado desde el 29N</h2><table><thead><tr><th>Fecha</th><th>Hecho</th></tr></thead><tbody>"
            + "".join(f"<tr><td>{fecha_es(h['fecha'])}</td><td>{E(h['texto'])} ({enl(h['fuentes'])})</td></tr>" for h in reversed(inv["cronologia"]))
            + "</tbody></table>")
    tab_pres = "".join(f"<tr><td>{E(n)}</td><td>{p}</td><td>{a}–{b}</td></tr>" for n, p, a, b in PRESIDENTES)
    PN = {"PP": "PP", "PSOE": "PSOE", "VOX": "Vox", "SUMAR": "Sumar / Frente Amplio", "PODEMOS": "Podemos"}
    tab_cand = "".join(f"<tr><td>{E(x['nombre'])}</td><td>{PN[x['partidoId']]}</td><td>{E(x['cargo'] or '')}</td></tr>" for x in principales)

    hr = ""
    for t in ("Jornada de votación", "Escrutinio general", "Constitución de las Cortes"):
        h = hitos.get(t)
        if h:
            f = fecha_es(h["fecha"]) + (f" al {fecha_es(h['fechaFin'])}" if h.get("fechaFin") else "")
            hr += f"<tr><td>{f}</td><td>{E(h['titulo'])}</td><td>{E(h['detalle'])}</td></tr>"
    hr += f"<tr><td>{d1} al {d2}</td><td>Debate de investidura</td><td>Desde la primera votación hay dos meses para lograr la confianza.</td></tr>"

    cuerpo = (
        f"<p class='meta'>Actualizado el {fecha_es(FECHA)} · Elecciones generales del 29 de noviembre de 2026</p><p class='ans'>{E(resp)}</p>"
        + post +
        "<h2>1. Presidente del Gobierno, jefe del Estado y presidente del Congreso: no son lo mismo</h2>"
        "<ul><li><b>Jefe del Estado:</b> el Rey Felipe VI. Es un cargo hereditario, representa al Estado y no gobierna.</li>"
        "<li><b>Presidente del Gobierno:</b> Pedro Sánchez, en funciones. Lo elige el Congreso de los Diputados y dirige el Gobierno. En el lenguaje corriente es «el presidente de España»; España es una monarquía parlamentaria y no tiene presidente de la República.</li>"
        "<li><b>Presidenta del Congreso:</b> Cayetana Álvarez de Toledo (PP). Preside la cámara y convoca los debates de investidura; es un cargo distinto.</li></ul>"
        "<h2>2. Qué hace el presidente del Gobierno</h2>"
        f"<p>Según el <a href='{CE}'>artículo 98 de la Constitución</a>, el Gobierno dirige la política interior y exterior, la Administración civil y militar y la defensa del Estado, y ejerce la función ejecutiva y la potestad reglamentaria. "
        "El presidente dirige y coordina la acción del Gobierno y propone al Rey el nombramiento y cese de los ministros. También puede proponer al Rey la disolución de las Cortes (<a href='" + CE + "'>art. 115</a>), como ocurrió en octubre de 2026. "
        "Trabaja y reside en el <a href='https://www.lamoncloa.gob.es/presidente/Paginas/index.aspx'>Palacio de la Moncloa</a>, en Madrid.</p>"
        "<h2>3. Cómo se elige y cuánto dura el mandato</h2>"
        f"<p>El presidente no se vota directamente: lo elige el Congreso en una votación de investidura (<a href='{CE}'>art. 99</a>).</p>"
        "<ol><li>Tras las elecciones, el Rey consulta a los grupos políticos y propone un candidato.</li>"
        "<li>El candidato presenta su programa y necesita <b>mayoría absoluta (176 de 350 votos)</b> en la primera votación.</li>"
        "<li>Si no la logra, hay una segunda votación 48 horas después en la que basta la <b>mayoría simple</b> (más votos a favor que en contra).</li>"
        "<li>Si pasados dos meses desde la primera votación nadie obtiene la confianza, el Rey disuelve las Cortes y convoca elecciones.</li></ol>"
        "<p>La Constitución no fija un límite de mandatos: la legislatura dura como máximo cuatro años y el presidente puede repetir mientras conserve la confianza del Congreso. "
        f"Puede perderla con una moción de censura, que debe ser constructiva: exige mayoría absoluta y proponer a un candidato alternativo (<a href='{CE}'>art. 113</a>). "
        f"La legislatura actual, la {leg['nombre']}, empezó el {fecha_es(leg['inicio'])}.</p>"
        "<h2>4. El Gobierno en funciones</h2>"
        f"<p>Las Cortes se disolvieron el {disol} y las nuevas se constituyeron el {fecha_es(leg['inicio'])}. El Gobierno cesó tras las elecciones y continúa <b>en funciones</b> hasta que tome posesión el nuevo (<a href='{CE}'>art. 101</a>), con las facultades limitadas que fija la Ley del Gobierno. Calendario relevante:</p>"
        f"<table><thead><tr><th>Fecha</th><th>Hito</th><th>Detalle</th></tr></thead><tbody>{hr}</tbody></table>"
        "<h2>5. Los candidatos del 29N</h2>"
        "<p>Estos son los candidatos de los principales partidos que figuran como anunciados en nuestros datos (en las generales se vota por listas de partido, no por la persona):</p>"
        f"<table><thead><tr><th>Candidato</th><th>Partido</th><th>Cargo al presentarse</th></tr></thead><tbody>{tab_cand}</tbody></table>"
        "<h2>6. Los siete presidentes desde 1977</h2>"
        "<p>Presidentes del Gobierno desde las primeras elecciones democráticas (años de toma de posesión y cese; hubo dos de la UCD, tres del PSOE y dos del PP):</p>"
        f"<table><thead><tr><th>Presidente</th><th>Partido</th><th>Años</th></tr></thead><tbody>{tab_pres}</tbody></table>"
        "<p>Fuente: <a href='https://www.lamoncloa.gob.es/presidente/Paginas/index.aspx'>La Moncloa</a> y <a href='https://es.wikipedia.org/wiki/Presidente_del_Gobierno_de_Espa%C3%B1a'>Wikipedia</a>.</p>"
        "<h2>Más información</h2><ul><li><a href='/atalaya/fichas/espana/'>Resultados de las elecciones generales del 29N</a></li>"
        "<li><a href='/atalaya/fichas/legislatura/'>Legislaturas y diputados del Congreso</a></li><li><a href='/como-votar-por-correo/'>Cómo votar por correo</a></li></ul>"
    )
    faqs = [
        ("¿Quién es el presidente de España?", resp),
        ("¿Es Feijóo presidente del Gobierno?", f"Todavía no. Es el candidato propuesto por el Rey. Será presidente si el Congreso lo elige en la votación prevista para el {d2} y toma posesión ante el Rey."),
        ("¿Cuándo es la investidura de Feijóo?", f"El debate está convocado para el {d1} y el {d2}. La votación se espera el segundo día, en torno al mediodía."),
        ("¿Cuántos votos tiene Feijóo para la investidura?", f"{si} anunciados: 133 del PP, 52 de Vox y 1 de UPN. La mayoría absoluta es 176."),
        ("¿Hasta cuándo es presidente Pedro Sánchez?", f"Hasta que tome posesión su sucesor. Si Feijóo gana la votación, la prensa sitúa el relevo el {jura}."),
        ("¿Ha dimitido Pedro Sánchez?", "Sí, como secretario general del PSOE: lo anunció el 30 de noviembre de 2026 y renunció a su acta de diputado. Como presidente del Gobierno sigue en funciones hasta el relevo, por mandato del artículo 101 de la Constitución."),
        ("¿Cómo se llama el presidente del Gobierno de España?", "Pedro Sánchez Pérez-Castejón, del PSOE, presidente del Gobierno desde el 2 de junio de 2018; desde el 1 de diciembre de 2026, en funciones."),
        ("¿Quién es el jefe del Estado de España?", "El Rey Felipe VI. España es una monarquía parlamentaria: el Rey es jefe del Estado y el presidente del Gobierno dirige el poder ejecutivo."),
        ("¿Cómo se elige al presidente de España?", "Lo elige el Congreso de los Diputados en una votación de investidura: necesita 176 votos en la primera votación o más síes que noes en una segunda votación 48 horas después (art. 99 de la Constitución)."),
        ("¿Cuánto dura el mandato del presidente del Gobierno?", "La legislatura dura como máximo cuatro años. La Constitución no limita el número de mandatos, así que puede repetir mientras cuente con la confianza del Congreso."),
        ("¿Cuáles son las funciones del presidente del Gobierno?", "Dirige y coordina la acción del Gobierno, propone el nombramiento y cese de los ministros y puede proponer al Rey la disolución de las Cortes."),
        ("¿Dónde vive el presidente del Gobierno?", "Trabaja y reside en el Palacio de la Moncloa, en Madrid. Por eso se habla de «la Moncloa» para referirse a la Presidencia del Gobierno."),
        ("¿Quién será el próximo presidente del Gobierno?", f"El candidato es Alberto Núñez Feijóo (PP), con {si} votos anunciados. No será presidente hasta que el Congreso lo invista y tome posesión."),
    ]
    faq_html = "<h2>Preguntas frecuentes</h2>" + "".join(f"<details><summary>{E(a)}</summary><p>{E(b)}</p></details>" for a, b in faqs)
    desc = f"Pedro Sánchez es presidente en funciones. Feijóo, candidato del Rey, afronta la investidura el {d1.split(' de ')[0]} y el {d2}: votos, fechas y qué falta."
    return cuerpo + faq_html, faqs, resp, desc
