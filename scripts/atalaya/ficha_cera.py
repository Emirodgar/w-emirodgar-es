"""Atalaya: bloques del voto CERA para las fichas nacionales (los usan ficha_nacional.py y ficha_escrutinio.py).

Solo cifras de atalaya/data/cera.json (ministerio de Inclusión, INE, Maldita, El Orden Mundial: cada una con su fuente en el panel atalaya/cera).
Devuelve cadenas vacías si el fichero no existe, para no romper la generación de fichas.
"""


def _datos(J, D):
    try:
        cj = J(D / "cera.json")
        S = {x["id"]: x for x in cj["serie"]}
        return S["2023"], S["2019n"], cj["escanos"]
    except (OSError, KeyError, ValueError):
        return None


def _n(x):
    return f"{int(x):,}".replace(",", ".")


def _p(x):
    return f"{x:.2f}".replace(".", ",")


def _cambios(esc):
    return "; ".join(f"{e['provincia']} en {e['eleccion'].replace('Generales ', '').replace(' 2', ' de 2')} (de {e['de']} a {e['a']})" for e in esc)


def nacional(c):
    """Sección y pregunta frecuente de la ficha de España. Devuelve (html, faq|None)."""
    d = _datos(c["J"], c["D"])
    if not d: return "", None
    s23, s19, esc = d
    html = ("<h2>El voto CERA, lo último en contarse</h2>"
            "<p>El voto CERA es el de los españoles que viven en el extranjero. Su recuento llega unos días después de la noche electoral y puede mover el último escaño de una provincia ajustada. "
            f"En julio de 2023 el censo CERA era de {_n(s23['electores_cera'])} electores y votaron {_n(s23['votos_cera'])} ({_p(s23['participacion_cera_pct'])} %); "
            f"en noviembre de 2019 votaron {_n(s19['votos_cera'])} ({_p(s19['participacion_cera_pct'])} %). "
            f"Según las fuentes consultadas, solo ha cambiado el reparto de escaños en tres elecciones generales: {c['E'](_cambios(esc))}. "
            "<a href='/atalaya/cera/'>Panel del voto CERA</a>, con su evolución desde 2008 y los datos por provincia.</p>"
            "<p class='meta'>La proyección de esta ficha no modela el voto CERA por separado. Fuentes: "
            f"<a href='{c['E'](s23['fuente'])}'>Ministerio de Inclusión</a> y el resto, enlazadas en el panel.</p>")
    faq = ("¿Puede el voto de los españoles en el extranjero cambiar el resultado?",
           f"Rara vez, pero ha ocurrido. El recuento del voto CERA llega unos días después de la noche electoral y, según las fuentes consultadas, ha cambiado el reparto de escaños en tres elecciones generales: {_cambios(esc)}. "
           f"En 2023 votaron {_n(s23['votos_cera'])} de {_n(s23['electores_cera'])} electores CERA ({_p(s23['participacion_cera_pct'])} %).")
    return html, faq


def escrutinio(c, esc_fecha, esc_fin):
    """Sección de la ficha de escrutinio. Devuelve (html, faq|None). esc_fecha/esc_fin ya vienen formateadas."""
    d = _datos(c["J"], c["D"])
    if not d: return "", None
    s23, s19, esc = d
    html = ("<h2>6. El voto CERA: por qué llega después</h2>"
            "<p>El voto CERA es el de los españoles residentes en el extranjero. No entra en el avance de la noche electoral: se cuenta en el escrutinio general. "
            f"En 2023 el recuento CERA empezó el viernes 28 de julio, cinco días después de la votación; cinco días después del 29N es el {esc_fecha}, primer día del escrutinio general del calendario oficial ({esc_fecha} al {esc_fin}). "
            f"En 2023 votaron {_n(s23['votos_cera'])} de {_n(s23['electores_cera'])} electores CERA ({_p(s23['participacion_cera_pct'])} %) y el recuento cambió un escaño: Madrid, de PSOE a PP. "
            "<a href='/atalaya/cera/'>Panel del voto CERA</a>.</p>"
            "<p class='meta'>Fuente: <a href='" + c["E"](s23["fuente"]) + "'>Ministerio de Inclusión</a>.</p>")
    faq = ("¿Cuándo se cuenta el voto de los españoles en el extranjero?",
           f"En el escrutinio general, no la noche electoral. En 2023 empezó cinco días después de la votación; cinco días después del 29N es el {esc_fecha}, primer día del escrutinio general fijado en el calendario oficial.")
    return html, faq
