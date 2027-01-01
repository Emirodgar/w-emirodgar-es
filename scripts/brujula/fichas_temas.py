"""Brújula: fichas de vivienda, energía, cuentas públicas, salarios, sociedad y comparación internacional. Las usa build_fichas.py (--solo temas).

Cada función recibe «b» (el módulo build_fichas, con sus utilidades) y llama a b.ficha_demografica con la respuesta
directa, las tablas, las preguntas y la fuente. Todas las cifras salen de brujula/data/*.json; aquí no se escribe ninguna.
"""
VIV, CUE, EMP, SOC = ("Vivienda y energía", "vivienda"), ("Cuentas públicas", "cuentas"), ("Empleo", "empleo"), ("Sociedad y empresas", "sociedad")
UEG = ("España, la UE y el G7", "comparativas")
# slug, pregunta (h1), grupo del índice, texto para llms.txt, datos
FICHAS = [
    ("precio-vivienda", "¿Cuánto cuesta una vivienda en España?", VIV, "precio por metro cuadrado, años de renta, compraventas, hipotecas y alquiler (Ministerio de Vivienda, Banco de España e INE)", "vivienda.json"),
    ("precio-luz", "¿Cuánto cuesta la luz en España?", VIV, "precio de la luz y el gas en los hogares, mercado mayorista, origen de la electricidad y dependencia exterior (Eurostat y Ember)", "energia.json"),
    ("deuda-publica", "¿Cuánta deuda pública tiene España?", CUE, "deuda en euros y en % del PIB, déficit, intereses, quién la tiene y comparación europea (Eurostat)", "presupuestos.json"),
    ("presupuestos-generales", "¿Qué Presupuestos Generales del Estado están en vigor?", CUE, "presupuesto que rige cada año, reparto por políticas y prórrogas (BOE)", "presupuestos.json"),
    ("ayudas-publicas", "¿Cuánto dinero reparte el Estado en ayudas y subvenciones?", CUE, "convocatorias del Estado, concesión directa, ayudas a hogares y a empresas (BDNS y Eurostat)", "ayudas.json"),
    ("deuda-comunidades", "¿Qué comunidad autónoma tiene más deuda?", CUE, "deuda, déficit, gasto y PIB por habitante de cada comunidad (Banco de España, IGAE y Eurostat)", "territorios.json"),
    ("pension-media", "¿Cuál es la pensión media en España?", CUE, "pensión media, número de pensiones, gasto, Fondo de Reserva y comunidades (Seguridad Social y Eurostat)", "pensiones.json"),
    ("economia-sumergida", "¿Cuánta economía sumergida hay en España?", CUE, "cifra oficial y otras estimaciones, IVA que no se ingresa, trabajo no declarado y comunidades", "economia-sumergida.json"),
    ("smi", "¿Cuánto es el salario mínimo en España?", EMP, "SMI de cada año desde 2000, relación con el salario medio y comparación europea (BOE, INE y Eurostat)", "salarios.json"),
    ("salario-medio", "¿Cuál es el salario medio en España?", EMP, "salario medio y mediano desde 2008 (INE)", "salarios.json"),
    ("empleados-publicos", "¿Cuántos funcionarios hay en España?", EMP, "empleados públicos por tipo de trabajo y de contrato, y su coste (Registro Central de Personal y Eurostat)", "funcionarios.json"),
    ("sindicatos", "¿Cuánto dinero público reciben los sindicatos?", EMP, "subvención estatal y reparto, delegados, afiliación, huelgas y convenios (BDNS, OCDE y Ministerio de Trabajo)", "sindicatos.json"),
    ("inmigracion", "¿Cuántos inmigrantes hay en España?", SOC, "población extranjera y nacida fuera, nacionalidades, trabajadores y comunidades (INE y Seguridad Social)", "inmigracion.json"),
    ("abandono-escolar", "¿Cuál es la tasa de abandono escolar en España?", SOC, "abandono, nivel de estudios, PISA, paro juvenil y jóvenes que ni estudian ni trabajan (Eurostat)", "educacion.json"),
    ("sedes-empresas", "¿Dónde tienen su sede las grandes empresas de España?", SOC, "domicilio social de las grandes empresas, y empresas por provincia y comunidad (registro LEI e INE)", "sedes.json"),
    ("pib-per-capita", "¿Cuál es el PIB per cápita de España?", UEG, "PIB por habitante en euros y comparado con la media europea, los 27 países y el G7 (Eurostat y Banco Mundial)", "comparativas.json"),
    ("espana-union-europea", "¿Cómo está España en comparación con la Unión Europea?", UEG, "18 indicadores económicos y sociales, con la media europea y el puesto de España entre los 27 (Eurostat)", "comparativas.json"),
]
PREGUNTAS = [(f[0], f[1]) for f in FICHAS]
SIN_IPC = "Los importes no descuentan la inflación."


def lista(xs):
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + (" e " if xs[-1].lower().startswith(("i", "hi")) else " y ") + xs[-1]


def la(c):
    """Nombre de la comunidad con su artículo: «la Comunidad de Madrid», «el País Vasco»."""
    return ("la " if c.startswith(("Comuni", "Región")) else "el " if c == "País Vasco" else "") + c


def del_(c):
    return ("de " + la(c)).replace("de el ", "del ")


def May(s):
    return s[0].upper() + s[1:]


class U:
    """Formatos comunes."""

    def __init__(s, b):
        s.b, s.n, s.sg = b, b.nf, b.sg
        s.t = b.tabla_html

    def n0(s, x): return s.n(x, 0)
    def p(s, x, d=1): return "–" if x is None else f"{s.n(x, d)} %"
    def pc(s, a, c, d=1): return f"{s.n(a / c * 100, d)} %"
    def vp(s, a, c): return f"{s.sg((a / c - 1) * 100, 1)} %"
    def mes(s, m): return f"{s.b.MESES[int(m[5:7]) - 1]} de {m[:4]}"
    def tri(s, q): return f"{q[-1]}.º trimestre de {q[:4]}"
    def mas(s, a, c, d=0): return f"{s.n(abs(a - c), d)} {'más' if a >= c else 'menos'}"
    def frente(s, a, c): return "por encima" if a > c else "por debajo" if a < c else "igual que"

    def ficha(s, slug, titulo, desc, meta, resp, secciones, pares, fuente, panel, fecha, tema):
        f = next(x for x in FICHAS if x[0] == slug)
        s.b.ficha_demografica(slug, titulo + " | Brújula", desc, meta, resp, secciones, pares, fuente, f"/brujula/{panel}/", f[4], fecha, tema, f[2])


def vivienda(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    P, I, C, H, O, A = D["precio"], D["ipv"]["serie"], D["compraventas"]["serie"], D["hipotecas"], D["iniciadas"]["serie"], D["alquiler"]
    p, p1, p10, i, c, c1, o, h = P["serie"][-1], P["serie"][-5], P["serie"][-41], I[-1], C[-1], C[-13], O[-1], H["serie"][-1]
    t, mx = u.tri(p[0]), max((x for x in P["serie"] if x[0] < "2012"), key=lambda x: x[1])
    cc = sorted(D["ccaa"], key=lambda x: -x["ipv"])
    resp = (f"El metro cuadrado de la vivienda libre costaba <b>{n0(p[1])} € de media</b> en España en el {t}, un {n(abs(p[1] / p1[1] - 1) * 100, 1)} % {'más' if p[1] > p1[1] else 'menos'} que un año antes. "
            f"Un piso de 80 m² sale a ese precio por unos {n0(round(p[1] * 80, -3))} €. Comprar una vivienda media equivale a {n(p[2], 1)} años de ingresos brutos de un hogar. Fuentes: Ministerio de Vivienda y Banco de España.")
    u.ficha("precio-vivienda", "Precio de la vivienda en España: €/m², hipotecas y ventas",
        f"La vivienda libre cuesta {n0(p[1])} €/m² de media en España ({t}). Evolución desde 1995, compraventas, hipotecas, alquiler y comunidades.", f"Datos del {t}", resp,
        [("Datos clave", u.t(["Dato", "Valor", "Fecha"], [("Precio medio de la vivienda libre", f"{n0(p[1])} €/m²", t), ("Precio en años de renta bruta de un hogar", n(p[2], 1), t),
            ("Índice de precios del INE, en 1 año", f"{b.sg(i[1], 1)} %", u.tri(i[0])), ("Compraventas en 12 meses", f"{n0(c[1] + c[2])} ({u.vp(c[1] + c[2], c1[1] + c1[2])})", u.mes(c[0])),
            ("Hipotecas sobre viviendas en 12 meses", n0(h[1]), u.mes(h[0])), ("Importe medio de la hipoteca", f"{n0(H['importe_medio'])} €", u.mes(H["fecha"])), ("Tipo de interés medio", u.p(H["tipo"][1], 2), u.mes(H["tipo"][0])),
            ("Viviendas iniciadas en 12 meses", n0(o[1] + o[2]), u.mes(o[0])), ("Precio del alquiler, en 1 año", f"{b.sg(A['ipc'][1], 1)} %", u.mes(A["ipc"][0]))])),
         ("Precio por metro cuadrado, por zonas", u.t(["Zona", "€/m²", "En 1 año"], [(x[0], n0(x[1]), u.vp(x[1], x[2])) for x in P["zonas"]] + [("España", n0(p[1]), u.vp(p[1], p1[1]))])),
         ("Precios por comunidad autónoma", u.t(["Comunidad", "Subida en 1 año", "Desde 2015", "Compraventas en 12 meses"], [(x["n"], f"{b.sg(x['ipv'], 1)} %", f"{b.sg(x['ipv_acum'], 1)} %", n0(x["ventas"])) for x in cc])
            + "<p>Índice de Precios de Vivienda del INE: mide cuánto suben, no cuánto cuesta el metro cuadrado en cada comunidad.</p>"),
         (f"Evolución del precio ({p[0][-1]}.º trimestre de cada año)", u.t(["Año", "€/m²", "Años de renta"], [(x[0][:4], n0(x[1]), n(x[2], 1)) for x in reversed(P["serie"]) if x[0][-1] == p[0][-1]]))],
        [("¿Cuánto ha subido la vivienda en 10 años?", f"El precio por metro cuadrado ha pasado de {n0(p10[1])} € en el {u.tri(p10[0])} a {n0(p[1])} € en el {t}: {u.vp(p[1], p10[1])}, sin descontar la inflación."),
         ("¿Está la vivienda más cara que en la burbuja?", f"{'Sí' if p[1] > mx[1] else 'No'}, si no se descuenta la inflación: el máximo de aquellos años fue de {n0(mx[1])} €/m² ({u.tri(mx[0])}) y ahora son {n0(p[1])} €/m². Los precios de todo lo demás también han subido desde entonces."),
         ("¿En qué comunidad sube más la vivienda?", f"En {cc[0]['n']}, un {n(cc[0]['ipv'], 1)} % en un año, seguida de {cc[1]['n']} ({n(cc[1]['ipv'], 1)} %) y {cc[2]['n']} ({n(cc[2]['ipv'], 1)} %), según el INE ({u.tri(D['ipv']['fecha'])}).")],
        "El precio por metro cuadrado es el valor tasado de la vivienda libre del Ministerio de Vivienda, que difunde el Banco de España, autor también del cálculo de los años de renta. El índice de precios, las compraventas y las hipotecas son del INE. "
        "El valor tasado sale de tasaciones y el índice, de compraventas ante notario: por eso no suben igual. Las compraventas y las hipotecas se cuentan al inscribirse en el Registro. El precio del alquiler incluye los contratos ya vigentes, así que sube menos que los anuncios. " + SIN_IPC,
        "vivienda", t, "Precio de la vivienda")


def energia(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    L, G, M, E = D["hogares"]["luz"], D["hogares"]["gas"], D["mayorista"]["serie"], D["electricidad"]
    l, l1, g, g1, m, m1, dep, r = L[-1], L[-3], G[-1], G[-3], M[-1], M[-13], D["dependencia"][-1], D["renovables"]["serie"][-1]
    sem = lambda x: f"{'primer' if x[-1] == '1' else 'segundo'} semestre de {x[:4]}"
    cts = lambda x: f"{n(x * 100, 1)} céntimos"
    nom = E["campos"][1:]
    s12 = [sum(x[k] for x in E["serie"][-12:]) for k in range(1, len(nom) + 1)]
    tot, ren = sum(s12), sum(s12[:E["renovables"]])
    mix = sorted(zip(nom, s12), key=lambda x: -x[1])
    fin = u.mes(E["serie"][-1][0])
    T = D["hogares"]["tramos"]["datos"]
    hogar = "un hogar que gasta entre 2.500 y 4.999 kWh al año"
    dif = lambda x: round((x[1] - x[2]) * 100, 2)
    caros = [x for x in T if dif(x) > 0]
    frase = lambda x: f"{x[0][0].lower() + x[0][1:]} al año ({n(x[1] * 100, 2)} céntimos frente a {n(x[2] * 100, 2)})"
    por_tramo = ("España es más cara que la media europea en todos los tramos de consumo." if len(caros) == len(T) else
                 f"España es más cara que la media europea en los hogares que gastan {lista([frase(x) for x in caros])}, y no lo es en los demás tramos." if caros else
                 "España no supera la media europea en ningún tramo de consumo.")
    resp = (f"En España, {hogar} pagaba la luz a <b>{cts(l[1])} por kWh</b>, impuestos incluidos, en el {sem(l[0])}: un {n(abs(l[1] / l1[1] - 1) * 100, 1)} % {'más' if l[1] > l1[1] else 'menos'} que un año antes. "
            f"La media de la Unión Europea para ese consumo era de {cts(l[2])}. En el mercado mayorista, el precio medio de {u.mes(m[0])} fue de {n(m[1], 1)} €/MWh. Fuentes: Eurostat y Ember.")
    u.ficha("precio-luz", "Precio de la luz en España: hogares, mayorista y renovables",
        f"Un hogar de consumo medio paga la luz a {cts(l[1])} por kWh en España ({sem(l[0])}). Precio según el consumo, comparación con Europa, mercado mayorista y gas.", f"Datos del {sem(l[0])}", resp,
        [("Datos clave", u.t(["Dato", "España", "Un año antes", "Fecha"], [("Luz en los hogares (2.500 a 4.999 kWh al año), con impuestos", f"{cts(l[1])}/kWh", cts(l1[1]), sem(l[0])), ("Gas en los hogares, con impuestos", f"{cts(g[1])}/kWh", cts(g1[1]), sem(g[0])),
            ("Precio mayorista de la luz", f"{n(m[1], 1)} €/MWh", n(m1[1], 1), u.mes(m[0])), ("Energía que se importa", u.p(dep[1]), u.p(D["dependencia"][-2][1]), str(dep[0]))])),
         ("Precio de la luz según el consumo del hogar", u.t(["Consumo al año", "España, cts/kWh", "UE, cts/kWh", "Diferencia"], [(x[0], n(x[1] * 100, 2), n(x[2] * 100, 2), b.sg(dif(x), 2)) for x in T])
             + f"<p>Precios del {sem(l[0])}, con impuestos. {por_tramo} El kWh suele salir más caro cuanto menos se consume, porque los costes fijos de la factura se reparten entre menos kWh. Fuente: Eurostat, <a href=\"https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table\">nrg_pc_204</a>.</p>"),
         ("De dónde sale la electricidad", u.t(["Fuente", "GWh en 12 meses", "% del total"], [(a, n0(x), u.pc(x, tot)) for a, x in mix]) + f"<p>Generación neta en los 12 meses hasta {fin}. Las renovables suman el {u.pc(ren, tot)}; el bombeo no cuenta como renovable.</p>"),
         ("Comparación europea", u.t(["País", "Luz, €/kWh", "Gas, €/kWh", "Energía importada", "Renovables en toda la energía"], [(x[0], n(x[3], 4), n(x[4], 4), u.p(x[1]), u.p(x[2])) for x in D["paises"]["datos"]])),
         ("Evolución del precio de la luz en los hogares", u.t(["Semestre", "España, €/kWh", "UE, €/kWh"], [(sem(x[0]), n(x[1], 4), n(x[2], 4)) for x in reversed(L[-16:])]))],
        [("¿Es más cara la luz en España que en Europa?", f"{'Depende del consumo' if 0 < len(caros) < len(T) else 'Sí' if caros else 'No'}. En el {sem(l[0])}, {hogar} pagaba {cts(l[1])} por kWh en España y {cts(l[2])} de media en la Unión Europea, impuestos incluidos. {por_tramo}"),
         ("¿Cuánta electricidad renovable produce España?", f"El {u.pc(ren, tot)} de la electricidad generada en los 12 meses hasta {fin}. Las dos mayores fuentes fueron {mix[0][0].lower()} ({u.pc(mix[0][1], tot)}) y {mix[1][0].lower()} ({u.pc(mix[1][1], tot)})."),
         ("¿Cuánta energía importa España?", f"El {u.p(dep[1])} de la que usa, según Eurostat ({dep[0]}), frente al {u.p(dep[2])} de la Unión Europea. Incluye el petróleo y el gas, no solo la electricidad.")],
        "Precio de los hogares: Eurostat, con todos los impuestos. Si no se indica otra cosa, es el de los hogares que gastan entre 2.500 y 4.999 kWh de luz, o entre 20 y 200 GJ de gas, al año. Precio mayorista: Ember, con datos de ENTSO-E (licencia CC BY 4.0); es la media del mercado diario y no incluye peajes ni impuestos. Generación, dependencia y renovables: Eurostat. "
        "El precio de cada factura depende de la tarifa y la potencia contratadas. Los últimos datos de Eurostat son provisionales. " + SIN_IPC,
        "energia", sem(l[0]), "Precio de la luz")


def presupuestos(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    C, T = D["cuentas"]["serie"], D["trimestre"]["serie"]
    c, t, t1 = C[-1], T[-1], T[-5]
    qt = lambda q: f"{q[-1]}.º trimestre de {q[:4]}"
    mx = max(C, key=lambda x: x[6]); X = D["paises"]; pos = [x[0] for x in X["datos"]].index("España") + 1
    ten = D["tenedores"]; tt = sum(x[1] for x in ten["datos"])
    resp = (f"La deuda pública de España era de <b>{n0(t[1])} millones de euros</b> al cierre del {qt(t[0])}, el {u.p(t[2])} del PIB. Son {n0(abs(t[1] - t1[1]))} millones {'más' if t[1] > t1[1] else 'menos'} que un año antes. "
            f"En {c[0]} los intereses costaron {n0(c[4])} millones. Fuente: Eurostat.")
    u.ficha("deuda-publica", "Deuda pública de España: % del PIB, déficit e intereses",
        f"España debe {n0(t[1])} millones de euros, el {u.p(t[2])} del PIB ({qt(t[0])}). Evolución desde 2004, déficit, intereses y comparación europea.", f"Datos del {qt(t[0])}", resp,
        [("Datos clave", u.t(["Dato", "Valor", "Fecha"], [("Deuda pública", f"{n0(t[1])} M€", qt(t[0])), ("Deuda en % del PIB", u.p(t[2]), qt(t[0])), ("Déficit público" if c[3] < 0 else "Superávit público", f"{n0(abs(c[3]))} M€ ({u.p(abs(c[7]))} del PIB)", c[0]),
            ("Intereses", f"{n0(c[4])} M€ ({u.pc(c[4], c[1])} de los ingresos)", c[0]), ("Máximo anual desde 2004, en % del PIB", u.p(mx[6]), mx[0])])),
         ("Deuda y déficit por año", u.t(["Año", "Deuda, M€", "Deuda, % PIB", "Saldo, % PIB", "Intereses, M€"], [(x[0], n0(x[5]), u.p(x[6]), f"{b.sg(x[7], 1)} %", n0(x[4])) for x in reversed(C)]) + "<p>Un saldo negativo es déficit; uno positivo, superávit.</p>"),
         (f"Quién tiene la deuda española ({ten['anio']})", u.t(["Tenedor", "M€", "% del total"], [(x[0], n0(x[1]), u.pc(x[1], tt)) for x in ten["datos"]])),
         (f"Deuda de los países de la Unión Europea ({X['anio']})", u.t(["País", "% del PIB"], [(x[0], u.p(x[1])) for x in X["datos"]] + [("Unión Europea", u.p(X["ue"]))]))],
        [("¿Qué puesto ocupa España en deuda en Europa?", f"El {pos}.º más alto de los {len(X['datos'])} países de la Unión Europea, con el {u.p(dict(X['datos'])['España'])} del PIB en {X['anio']}. La media de la UE es del {u.p(X['ue'])}."),
         ("¿Cuánto paga España en intereses de la deuda?", f"{n0(c[4])} millones de euros en {c[0]}, el {u.pc(c[4], c[1])} de todos los ingresos públicos."),
         ("¿Cuál es el déficit público de España?" if c[3] < 0 else "¿Tiene España superávit?", f"En {c[0]} las administraciones {'gastaron' if c[3] < 0 else 'ingresaron'} {n0(abs(c[3]))} millones más de lo que {'ingresaron' if c[3] < 0 else 'gastaron'}: el {u.p(abs(c[7]))} del PIB.")],
        "Deuda de todas las administraciones públicas según el protocolo de déficit excesivo, déficit, intereses y tenedores: Eurostat (gov_10q_ggdebt, gov_10dd_edpt1, gov_10a_main y gov_10dd_ggd). Incluye Estado, comunidades, ayuntamientos y Seguridad Social, sin contar lo que se deben entre sí. " + SIN_IPC,
        "presupuestos", qt(t[0]), "Deuda pública")

    v, L = D["vigencia"]["serie"][-1], D["leyes"]
    l = next(x for x in L if x["anio"] == v[1])
    Q = sorted(l["politicas"], key=lambda x: -x[1]); ley = f"{l['ley']}"
    pro = v[0] - v[1]
    estado = "aprobados para este año" if pro == 0 else f"prorrogados en {v[0]}" if pro == 1 else f"prorrogados {pro} años seguidos"
    resp = (f"En {v[0]} rigen los <b>Presupuestos Generales del Estado de {v[1]}</b>, {estado}. Suman {n0(l['total'])} millones de euros. "
            f"La mayor partida es la de {Q[0][0].lower()}, con {n0(Q[0][1])} millones: el {u.pc(Q[0][1], l['total'])} del total. Fuente: {ley}, publicada en el BOE.")
    url = f"https://www.boe.es/buscar/act.php?id={l['ref']}"
    pror = [x[0] for x in D["vigencia"]["serie"] if x[1] != x[0]]
    u.ficha("presupuestos-generales", "Presupuestos Generales del Estado: cuáles rigen y su reparto",
        f"En {v[0]} rigen los Presupuestos Generales de {v[1]}: {n0(l['total'])} millones de euros. En qué se gastan, prórrogas y leyes de cada año.", f"Situación en {v[0]}", resp,
        [("En qué se gasta", u.t(["Política de gasto", "M€", "% del total"], [(x[0], n0(x[1]), u.pc(x[1], l["total"])) for x in Q])),
         ("Presupuesto que rige cada año", u.t(["Año", "Presupuesto en vigor", "Situación"], [(x[0], x[1], "Prorrogado" if x[1] != x[0] else f"Aprobado con el año empezado ({b.fecha_es(x[2])})" if x[2] else "Aprobado a tiempo") for x in reversed(D["vigencia"]["serie"])])),
         ("Presupuestos aprobados", u.t(["Año", "Ley", "Total, M€"], [(x["anio"], x["ley"], n0(x["total"])) for x in reversed(L)]) + f'<p>Texto de la ley en vigor: <a href="{url}" rel="noopener">{ley}</a>.</p>')],
        [("¿Qué pasa si no se aprueban los Presupuestos?", "La Constitución (artículo 134.4) prorroga de forma automática los del año anterior hasta que se aprueben los nuevos."),
         ("¿Cuándo se aprobaron los últimos Presupuestos Generales?", f"Los últimos son los de {L[-1]['anio']}: {L[-1]['ley']}, de {b.fecha_es(L[-1]['fecha'])}."),
         ("¿Qué años se han prorrogado los Presupuestos?", f"Desde 2008 no han tenido presupuesto propio: {lista([str(x) for x in pror])}."),
         ("¿Es lo mismo que el gasto público total?", f"No. Los Presupuestos Generales no incluyen lo que gastan por su cuenta comunidades y ayuntamientos. El gasto de todas las administraciones fue de {n0(c[2])} millones en {c[0]}.")],
        "Importes del artículo 2 de cada Ley de Presupuestos Generales del Estado, publicada en el BOE. Incluyen el Estado, sus organismos y la Seguridad Social, sin las transferencias entre ellos. Son lo aprobado, no lo gastado al final. " + SIN_IPC,
        "presupuestos", f"año {v[0]}", "Presupuestos Generales del Estado")


def ayudas(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    C, h, p, R = D["convocatorias"], D["hogares"]["serie"][-1], D["produccion"]["serie"][-1], D["beneficiarios"]
    d0, d1 = b.fecha_es(C["desde"]), b.fecha_es(C["hasta"])
    hog = sum(h[1:6]); O = sorted(C["objetos"], key=lambda x: -x[1])[:12]; top = R["tops"]
    resp = (f"El Estado convocó <b>{n0(C['importe'])} millones de euros</b> en ayudas y subvenciones entre el {d0} y el {d1}, en {n0(C['n'])} convocatorias. El {u.pc(C['directa'], C['importe'], 0)} del dinero va por concesión directa, sin comparar solicitudes, "
            f"y {n0(C['prestamos'])} millones son sobre todo préstamos y avales. Fuente: Base de Datos Nacional de Subvenciones.")
    u.ficha("ayudas-publicas", "Ayudas y subvenciones en España: cuánto y para qué",
        f"El Estado convocó {n0(C['importe'])} millones de euros en ayudas en 12 meses. Finalidad, concesión directa, ayudas a hogares y empresas y mayores beneficiarios.", f"Datos hasta el {d1}", resp,
        [("Datos clave", u.t(["Dato", "Valor"], [("Convocado por el Estado en 12 meses", f"{n0(C['importe'])} M€"), ("Convocatorias", n0(C["n"])), ("Por concesión directa", f"{n0(C['directa'])} M€ ({u.pc(C['directa'], C['importe'], 0)})"), ("Sobre todo préstamos y avales", f"{n0(C['prestamos'])} M€"),
            (f"Ayudas a hogares, todas las administraciones ({h[0]})", f"{n0(hog)} M€"), (f"Subvenciones a la producción ({p[0]})", f"{n0(p[1])} M€"), (f"Ayudas a la inversión ({p[0]})", f"{n0(p[2])} M€")])),
         ("Para qué son las convocatorias del Estado", u.t(["Finalidad", "M€", "Convocatorias"], [(x[0], n0(x[1]), n0(x[2])) for x in O])),
         (f"Ayudas a los hogares ({h[0]})", u.t(["Tipo", "M€", "% del total"], [(k, n0(x), u.pc(x, hog)) for k, x in zip(D["hogares"]["campos"][1:6], h[1:6])]) + f"<p>No suma las pensiones de jubilación y supervivencia: {n0(h[6])} M€.</p>"),
         (f"Empresas que más ayudas recibieron en {top['anio']}", u.t(["Empresa", "M€"], [(x[0], n(x[1], 1)) for x in top["datos"]["Empresas"][:10]]) + "<p>Nombres tal como figuran en la base oficial. Suma las ayudas de cualquier administración. En préstamos y avales cuenta la ventaja que suponen, no el importe entero.</p>")],
        [("¿Qué es la concesión directa de una subvención?", f"El dinero va a quien cumple los requisitos o a alguien ya elegido, sin comparar solicitudes. Así son {n0(C['n_directa'])} de las {n0(C['n'])} convocatorias del Estado en los últimos 12 meses."),
         ("¿Cuánto gasta España en ayudas a los hogares?", f"{n0(hog)} millones de euros en {h[0]}, sin contar las pensiones de jubilación y supervivencia. Incluye bajas e incapacidad, paro, familia y pobreza, y suma todas las administraciones (Eurostat)."),
         ("¿Dónde se consultan las ayudas abiertas?", 'En el <a href="/brujula/ayudas/">panel de Ayudas</a>, con enlace a cada convocatoria, y en la Base de Datos Nacional de Subvenciones (infosubvenciones.es).')],
        "Convocatorias y beneficiarios: Base de Datos Nacional de Subvenciones (origen de los datos: Intervención General de la Administración del Estado). El importe de una convocatoria es lo máximo que se puede repartir, no lo que acaba pagándose. Ayudas a hogares y empresas: Eurostat, gov_10a_exp. "
        "Solo se nombran empresas y entidades, nunca personas. " + SIN_IPC, "ayudas", d1, "Ayudas y subvenciones públicas")


def territorios(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    T, A, K = D["total"], D["anios"], D["ccaa"]
    dd = lambda c: c["deuda"][-1]
    pib, eur, hab = (sorted(K, key=f, reverse=True) for f in (lambda c: dd(c)[2], lambda c: dd(c)[1], lambda c: c["deuda_hab"]))
    rico = sorted(K, key=lambda c: -c["pib_hab"]); t = u.tri(A["deuda"]); de, cu = T["deuda"][-1], T["cuentas"][-1]
    resp = (f"<b>{May(la(eur[0]['n']))}</b> es la comunidad que más debe en euros, con {n0(dd(eur[0])[1])} millones, y <b>{la(pib[0]['n'])}</b>, la que más debe para el tamaño de su economía: el {u.p(dd(pib[0])[2])} de su PIB. Son datos del {t}. "
            f"Entre todas las comunidades suman {n0(de[1])} millones, el {u.p(de[2])} del PIB. Fuente: Banco de España.")
    if eur[0] is pib[0]:
        resp = (f"<b>{May(la(eur[0]['n']))}</b> es la comunidad con más deuda, tanto en euros ({n0(dd(eur[0])[1])} millones) como en proporción a su economía (el {u.p(dd(eur[0])[2])} de su PIB), en el {t}. "
                f"Entre todas suman {n0(de[1])} millones, el {u.p(de[2])} del PIB. Fuente: Banco de España.")
    sal = lambda c: c["cuentas"][-1]
    peor = min(K, key=lambda c: sal(c)[3] / sal(c)[4])
    u.ficha("deuda-comunidades", "Deuda de las comunidades autónomas: ranking y déficit",
        f"Deuda de cada comunidad en euros, por habitante y en % del PIB ({t}), con su saldo, su gasto y su PIB por habitante.", f"Datos del {t}", resp,
        [("Deuda por comunidad", u.t(["Comunidad", "M€", "% de su PIB", "€ por habitante"], [(c["n"], n0(dd(c)[1]), u.p(dd(c)[2]), n0(c["deuda_hab"])) for c in pib] + [("Total", n0(de[1]), u.p(de[2]), n0(T["deuda_hab"]))])),
         (f"Ingresos, gasto y saldo ({A['cuentas']})", u.t(["Comunidad", "Ingresos, M€", "Gasto, M€", "Saldo, M€", "Gasto por habitante, €"], [(c["n"], n0(sal(c)[1]), n0(sal(c)[2]), b.sg(sal(c)[3], 0), n0(c["gasto_hab"])) for c in sorted(K, key=lambda c: -sal(c)[2])] + [("Total", n0(cu[1]), n0(cu[2]), b.sg(cu[3], 0), n0(T["gasto_hab"]))])),
         (f"PIB por habitante ({A['pib']})", u.t(["Comunidad", "€ por habitante", "UE = 100"], [(c["n"], n0(c["pib_hab"]), c["pib_ue"]) for c in rico])),
         ("Evolución de la deuda del conjunto", u.t(["Fecha", "M€", "% del PIB"], [(u.tri(x[0]), n0(x[1]), u.p(x[2])) for x in reversed(T["deuda"])]))],
        [("¿Qué comunidad debe más por habitante?", f"{May(la(hab[0]['n']))}, con {n0(hab[0]['deuda_hab'])} € por habitante, por delante {del_(hab[1]['n'])} ({n0(hab[1]['deuda_hab'])} €). La que menos, {la(hab[-1]['n'])} ({n0(hab[-1]['deuda_hab'])} €)."),
         ("¿Cuál es la comunidad más rica de España?", f"Por PIB por habitante, {la(rico[0]['n'])}, con {n0(rico[0]['pib_hab'])} € en {A['pib']}, por delante {del_(rico[1]['n'])} ({n0(rico[1]['pib_hab'])} €). La última es {la(rico[-1]['n'])} ({n0(rico[-1]['pib_hab'])} €)."),
         ("¿Qué comunidad tiene más déficit?", f"En proporción a su PIB, {la(peor['n'])}, con un saldo de {b.sg(sal(peor)[3], 0)} millones en {A['cuentas']}, el {u.p(abs(sal(peor)[3] / sal(peor)[4] * 100))} de su PIB" + (f". Su gasto incluye {n0(peor['dana'])} millones por la dana." if peor["dana"] else "."))],
        "Deuda según el protocolo de déficit excesivo: Banco de España. Ingresos, gasto y saldo: Intervención General de la Administración del Estado. PIB y población: Eurostat. Son las cuentas de los gobiernos autonómicos, sin ayuntamientos ni gasto directo del Estado. Ceuta y Melilla no figuran. " + SIN_IPC,
        "territorios", t, "Deuda de las comunidades autónomas")


def pensiones(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    N, H, f = D["ultimo"], D["hace1"], u.mes(D["fecha"])
    S, g, F, e, P = D["jubilacion_sexo"], D["gasto"]["serie"][-1], D["fondo"]["serie"], D["edad"]["serie"][-1], D["pensionistas"]
    r, rv = D["ratio"]["serie"][-1], D["revalorizacion"]["serie"][-1]; fd = u.mes(D["fecha_detalle"])
    cc = sorted(D["ccaa"], key=lambda c: -c["med"]); mf = max(F, key=lambda x: x[1])
    resp = (f"La pensión media en España es de <b>{n(N['med'][5])} € al mes</b> en {f}, y la de jubilación, de <b>{n(N['med'][1])} €</b>, un {n(abs(N['med'][1] / H['med'][1] - 1) * 100, 1)} % {'más' if N['med'][1] > H['med'][1] else 'menos'} que un año antes. Se cobran en 14 pagas, antes de impuestos. "
            f"La Seguridad Social paga {n0(N['num'][5])} pensiones contributivas. Fuente: Seguridad Social.")
    u.ficha("pension-media", "Pensión media en España: jubilación, viudedad y comunidades",
        f"La pensión media es de {n(N['med'][5])} € al mes y la de jubilación, de {n(N['med'][1])} € ({f}). Número de pensiones, gasto, Fondo de Reserva y comunidades.", f"Datos de {f}", resp,
        [("Pensión media por tipo", u.t(["Tipo", "Pensión media", "En 1 año", "Pensiones"], [(k, f"{n(N['med'][i])} €", u.vp(N["med"][i], H["med"][i]), n0(N["num"][i])) for i, k in enumerate(D["clases"] + ["Total"])])),
         ("Jubilación media de hombres y mujeres", u.t(["Régimen", "Media", "Hombres", "Mujeres"], [(x[0], *(f"{n(y)} €" for y in x[1:])) for x in S]) + f"<p>Datos de {fd}.</p>"),
         ("Pensión media por comunidad", u.t(["Comunidad", "Pensión media", "Jubilación media", "Pensiones"], [(c["n"], f"{n(c['med'])} €", f"{n(c['jub'])} €", n0(c["num"])) for c in cc]) + f"<p>Datos de {fd}.</p>"),
         ("Evolución", u.t(["Mes", "Pensiones", "Nómina, M€", "Pensión media", "Jubilación media"], [(u.mes(x[0]), n0(x[1]), n0(x[2]), f"{n(x[3])} €", f"{n(x[4])} €") for x in reversed(D["anual"]["serie"])])),
         ("Otros datos", u.t(["Dato", "Valor"], [("Pensionistas", n0(P["total"])), (f"Gasto en pensiones ({g[0]})", f"{u.p(g[1])} del PIB (UE: {u.p(g[2])})"), (f"Fondo de Reserva (final de {F[-1][0]})", f"{n0(F[-1][1])} M€"), ("Máximo del Fondo de Reserva", f"{n0(mf[1])} M€ ({mf[0]})"),
            ("Afiliados por pensión", f"{n(r[3])} ({u.mes(r[0])})"), (f"Edad media de jubilación ({e[0]})", f"{n(e[1], 1)} años")]))],
        [(f"¿Cuánto suben las pensiones en {rv[0]}?", f"Las pensiones contributivas suben un {n(rv[1], 1)} % en {rv[0]}, según el Gobierno."),
         ("¿Cuánto se gasta al mes en pensiones?", f"La nómina de {f} fue de {n0(N['imp'][5] / 1000)} millones de euros, un {n(abs(N['imp'][5] / H['imp'][5] - 1) * 100, 1)} % {'más' if N['imp'][5] > H['imp'][5] else 'menos'} que un año antes."),
         ("¿Cobran menos pensión las mujeres?", f"Sí. Su jubilación media es de {n(S[0][3])} € al mes, un {n((1 - S[0][3] / S[0][2]) * 100, 0)} % menos que la de los hombres ({n(S[0][2])} €)." if S[0][3] < S[0][2] else f"No: su jubilación media es de {n(S[0][3])} € y la de los hombres, de {n(S[0][2])} €."),
         ("¿Dónde son más altas las pensiones?", f"En {la(cc[0]['n'])}, con {n(cc[0]['med'])} € de media, por delante {del_(cc[1]['n'])} ({n(cc[1]['med'])} €). Las más bajas, en {la(cc[-1]['n'])} ({n(cc[-1]['med'])} €).")],
        "Pensiones contributivas de la Seguridad Social (INSS). No incluyen las no contributivas ni las de clases pasivas del Estado, que Eurostat sí cuenta en el gasto en porcentaje del PIB. Una persona puede cobrar más de una pensión. Fondo de Reserva: informe a las Cortes. " + SIN_IPC,
        "pensiones", f, "Pensión media")


def sumergida(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    E, N, I, F, T, A, K = D["estimaciones"], D["no_observada"], D["iva"]["serie"], D["fraude"]["serie"], D["trabajo"]["serie"][-1], D["inspeccion"]["aflorado"], D["ccaa"]
    o, i, f, a = E[0], I[-1], F[-1], A[-1]; hi = max(E, key=lambda x: x["es"])
    cc = sorted((c for c in K["datos"] if c["v"][-1] is not None), key=lambda c: -c["v"][-1])
    resp = (f"Depende de cómo se calcule: entre el <b>{u.p(o['es'])}</b> y el <b>{u.p(hi['es'])} del PIB</b>. La cifra oficial de economía no observada es del {u.p(o['es'])} ({o['anio']}), unos {n0(round(N['meur'], -3))} millones de euros, y ya está dentro del PIB. "
            f"La estimación más alta de esta ficha, un modelo estadístico hecho para el Parlamento Europeo, la sube al {u.p(hi['es'])} ({hi['anio']}). Nadie puede medirla de forma directa.")
    u.ficha("economia-sumergida", "Economía sumergida en España: % del PIB, IVA y comunidades",
        f"La economía sumergida en España va del {u.p(o['es'])} al {u.p(hi['es'])} del PIB según el método. Cifra oficial, IVA que no se ingresa y comunidades.", f"Estimaciones de {o['anio']} y posteriores", resp,
        [("Estimaciones según el método", u.t(["Estimación", "Autor", "Año", "España, % PIB", "UE, % PIB"], [(x["n"], x["quien"], x["anio"], u.p(x["es"]), u.p(x["ue"])) for x in E])),
         (f"Qué incluye la cifra oficial ({o['anio']})", u.t(["Parte", "% del PIB"], [(x[0], u.p(x[1])) for x in N["partes"]]) + f"<p>Sectores con más actividad oculta: {lista([f'{x[0].lower()} ({u.p(x[1])} de lo que produce)' for x in N['sectores']])}.</p>"),
         ("IVA que no se ingresa", u.t(["Año", "España, % del total", "UE, % del total", "España, M€"], [(x[0], u.p(x[1]), u.p(x[2]), n0(x[3])) for x in reversed(I)])),
         (f"Por comunidad autónoma ({K['anios'][-1]})", u.t(["Comunidad", "% de su PIB"], [(c["n"], u.p(c["v"][-1])) for c in cc]) + "<p>Estimación de la Universidad de Murcia. No cubre Ceuta ni Melilla.</p>"),
         ("Lucha contra el fraude", u.t(["Dato", "Valor", "Año"], [("Recuperado por la Agencia Tributaria", f"{n0(f[1])} M€", f[0]), ("Empleos aflorados por la Inspección de Trabajo", n0(a[1]), a[0]), ("Trabajo no declarado en el sector privado", f"{u.p(T[1])} (UE: {u.p(T[2])})", T[0])]))],
        [("¿Hay más economía sumergida en España que en Europa?", " ".join([f"Según la cifra oficial, España está {u.frente(o['es'], o['ue'])} de la media de la Unión Europea: {u.p(o['es'])} del PIB frente al {u.p(o['ue'])} ({o['anio']}).", f"En la estimación más alta también queda {u.frente(hi['es'], hi['ue'])}: {u.p(hi['es'])} frente al {u.p(hi['ue'])}." if (hi['es'] < hi['ue']) == (o['es'] < o['ue']) else f"En la estimación más alta queda {u.frente(hi['es'], hi['ue'])}: {u.p(hi['es'])} frente al {u.p(hi['ue'])}."])),
         ("¿Cuánto IVA se deja de ingresar en España?", f"{n0(i[3])} millones de euros en {i[0]}, el {u.p(i[1])} del que debería ingresarse. Incluye fraude, pero también impagos, quiebras y errores."),
         ("¿Qué comunidad tiene más economía sumergida?", f"{May(la(cc[0]['n']))}, con el {u.p(cc[0]['v'][-1])} de su PIB en {K['anios'][-1]}, según la Universidad de Murcia. La que menos, {la(cc[-1]['n'])} ({u.p(cc[-1]['v'][-1])}).")],
        f'Estimaciones y cifra oficial: Comisión Europea, <a href="{b.E(N["url"])}" rel="nofollow noopener">ficha de España de «Mind the Gap 2026»</a>. IVA: Comisión Europea. Fraude: Agencia Tributaria. Trabajo: Autoridad Laboral Europea e Inspección de Trabajo. '
        f'Comunidades: Universidad de Murcia, según la <a href="{b.E(K["url"])}" rel="nofollow noopener">tabla que reproduce Ángel Martínez</a>. Lo que se expresa en porcentaje del PIB es una estimación. Hay cálculos más altos, como el de Pappadà y Rogoff (24 % del PIB). ' + SIN_IPC,
        "economia-sumergida", f"año {o['anio']}", "Economía sumergida")


def salarios(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    por = {x["anio"]: x for x in D["serie"]}; hoy = b.HOY.year
    y = max(a for a in por if a <= hoy); s, a, sig = por[y], por[y - 1], por.get(y + 1)
    M = [x for x in D["serie"] if x.get("media")]; m, m0 = M[-1], M[0]
    X = D["europa"]["paises"]; pe = [x["pais"] for x in X].index("España") + 1; es = X[pe - 1]["eur_mes_12"]; per = D["europa"]["periodo"]
    dc = lambda x: n0(x) if x == int(x) else n(x)
    prox = f"Para {y + 1} está aprobado un SMI de {dc(sig['smi_mes'])} € ({u.vp(sig['smi_mes'], s['smi_mes'])}). " if sig else ""
    resp = (f"El salario mínimo interprofesional (SMI) es de <b>{dc(s['smi_mes'])} € brutos al mes en 14 pagas</b> en {y}: {dc(s['smi_anual'])} € al año, o {n(s['smi_anual'] / 12)} € al mes en 12 pagas. Subió un {n((s['smi_mes'] / a['smi_mes'] - 1) * 100, 1)} % respecto a {y - 1}. {prox}Fuente: BOE.")
    u.ficha("smi", f"SMI {y} en España: salario mínimo al mes, al año y evolución",
        f"El SMI de {y} es de {dc(s['smi_mes'])} € al mes en 14 pagas ({dc(s['smi_anual'])} € al año). Evolución desde 2000, relación con el salario medio y Europa.", f"SMI vigente en {y}", resp,
        [("Datos clave", u.t(["Dato", "Valor"], [(f"SMI {y}, 14 pagas", f"{dc(s['smi_mes'])} €/mes"), (f"SMI {y}, 12 pagas", f"{n(s['smi_anual'] / 12)} €/mes"), (f"SMI {y} al año", f"{dc(s['smi_anual'])} €")] + ([(f"SMI {y + 1}, 14 pagas (aprobado)", f"{dc(sig['smi_mes'])} €/mes"), (f"SMI {y + 1} al año (aprobado)", f"{dc(sig['smi_anual'])} €")] if sig else [])
            + [(f"SMI frente al salario medio ({m['anio']})", u.p(m["smi_pct_media"])), (f"SMI frente al salario mediano ({m['anio']})", u.p(m["smi_pct_mediana"]))])),
         ("SMI por año", u.t(["Año", "€/mes en 14 pagas", "€ al año", "Subida"], [(x["anio"], dc(x["smi_mes"]), dc(x["smi_anual"]), u.vp(x["smi_mes"], por[x["anio"] - 1]["smi_mes"]) if x["anio"] - 1 in por else "–") for x in reversed(D["serie"])]) + "<p>Importe vigente a 31 de diciembre de cada año.</p>"),
         ("Salario mínimo en Europa", u.t(["País", "€/mes en 12 pagas"], [(x["pais"], n0(x["eur_mes_12"])) for x in X]) + f"<p>{per[-1]}.º semestre de {per[:4]}. Sin ajustar por el coste de la vida. Italia, Austria, Dinamarca, Finlandia y Suecia no tienen salario mínimo legal.</p>")],
        [("¿El SMI es bruto o neto?", "Bruto: es lo que se cobra antes de descontar las cotizaciones a la Seguridad Social y, si corresponde, el IRPF. Es para la jornada completa; a tiempo parcial se cobra la parte proporcional."),
         *([(f"¿Cuánto será el SMI en {y + 1}?", f"{dc(sig['smi_mes'])} € brutos al mes en 14 pagas, {dc(sig['smi_anual'])} € al año: {n0(sig['smi_mes'] - s['smi_mes'])} € más al mes que en {y}. {b.E(sig.get('nota', ''))}.")] if sig else []),
         ("¿Cuánto ha subido el SMI en 10 años?", f"De {dc(por[y - 10]['smi_mes'])} € en {y - 10} a {dc(s['smi_mes'])} € en {y}: {u.vp(s['smi_mes'], por[y - 10]['smi_mes'])}, sin descontar la inflación."),
         ("¿Qué puesto ocupa el SMI español en Europa?", f"El {pe}.º más alto de los {len(X)} países de la Unión Europea con salario mínimo legal: {n0(es)} € al mes en 12 pagas ({per[-1]}.º semestre de {per[:4]}).")],
        "Reales decretos anuales del SMI, publicados en el BOE. Comparación europea: Eurostat (earn_mw_cur), en 12 pagas. Salario medio y mediano: INE, Encuesta Anual de Estructura Salarial. " + SIN_IPC, "smi", f"año {y}", "Salario mínimo interprofesional")

    v = m["media"] / por[m["anio"] - 1]["media"] - 1
    resp = (f"El salario medio en España era de <b>{n0(m['media'])} € brutos al año</b> en {m['anio']}, último dato del INE: unos {n0(m['media'] / 14)} € al mes en 14 pagas. El salario mediano, el que deja a la mitad de los trabajadores por debajo, era de <b>{n0(m['mediana'])} €</b>. "
            f"El medio subió un {n(v * 100, 1)} % en un año. Fuente: INE, Encuesta Anual de Estructura Salarial.")
    u.ficha("salario-medio", "Salario medio en España: media, mediana y evolución",
        f"El salario medio es de {n0(m['media'])} € brutos al año y el mediano, de {n0(m['mediana'])} € ({m['anio']}). Evolución desde {m0['anio']} con datos del INE.", f"Datos de {m['anio']}", resp,
        [("Datos clave", u.t(["Dato", f"€ brutos al año ({m['anio']})", "Al mes, 14 pagas"], [(k, n0(m[c]), n0(m[c] / 14)) for k, c in (("Salario medio", "media"), ("Salario mediano", "mediana"), ("El 10 % que menos gana cobra menos de", "p10"), ("El 10 % que más gana cobra más de", "p90"), ("Salario mínimo (SMI)", "smi_anual"))])),
         ("Evolución", u.t(["Año", "Salario medio", "Salario mediano", "SMI anual", "Inflación media"], [(x["anio"], f"{n0(x['media'])} €", f"{n0(x['mediana'])} €", f"{n0(x['smi_anual'])} €", u.p(x["ipca"])) for x in reversed(M)]))],
        [("¿Por qué el salario mediano es más bajo que el medio?", "Porque unos pocos sueldos muy altos suben la media. El mediano deja a la mitad de los trabajadores por encima y a la otra mitad por debajo, así que describe mejor el sueldo de una persona corriente."),
         ("¿Cuánto ha subido el salario medio?", f"De {n0(m0['media'])} € en {m0['anio']} a {n0(m['media'])} € en {m['anio']}: {u.vp(m['media'], m0['media'])}, sin descontar la inflación."),
         ("¿Cuánto cobra el 10 % que más gana?", f"Más de {n0(m['p90'])} € brutos al año en {m['anio']}. El 10 % que menos gana cobra menos de {n0(m['p10'])} €, en buena parte por trabajar a tiempo parcial.")],
        f'INE, <a href="{b.E(D["fuente"]["salario_url"])}" rel="noopener">Encuesta Anual de Estructura Salarial</a>: ganancia bruta anual por trabajador. Incluye a quienes trabajan a tiempo parcial y se publica con año y medio de retraso. SMI: BOE. Inflación: Eurostat (IPCA). ' + SIN_IPC, "smi", f"año {m['anio']}", "Salario medio")


def funcionarios(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    E, K, C = D["efectivos"], D["ultimo"]["tipo_personal"], D["categorias"]
    x, a, x0, c = E[-1], E[-2], E[0], D["coste"][-1]
    car = next(k["n"] for k in K if k["tipo"] == "Funcionarios de carrera"); inte = next(k["n"] for k in K if k["tipo"] == "Funcionarios interinos")
    cs = sorted(C, key=lambda k: -x[k["id"]]); fd = f"1 de enero de {x['anio']}"
    pol = {d["parte"]: d["n"] for d in D["ultimo"]["detalle"] if d["grupo"] == "Policías"}
    resp = (f"En España hay <b>{n0(car)} funcionarios de carrera</b> y {n0(inte)} interinos. En total, las administraciones tienen <b>{n0(x['total'])} empleados públicos</b> contando también al personal laboral, a {fd}: {u.mas(x['total'], a['total'])} que un año antes. Fuente: Registro Central de Personal.")
    u.ficha("empleados-publicos", "Funcionarios en España: cuántos hay, por tipo y coste",
        f"España tiene {n0(x['total'])} empleados públicos, de ellos {n0(car)} funcionarios de carrera ({fd}). Sanidad, docentes, policías, evolución y coste.", f"Datos a {fd}", resp,
        [("Por tipo de trabajo", u.t(["Colectivo", "Empleados", "% del total", "En 1 año"], [(k["nombre"], n0(x[k["id"]]), u.pc(x[k["id"]], x["total"]), u.vp(x[k["id"]], a[k["id"]])) for k in cs]) + "<p>La Policía Local está dentro de «Ayuntamientos y diputaciones». El dato de universidades es anterior al del resto.</p>"),
         ("Por tipo de contrato", u.t(["Tipo", "Empleados", "% del total"], [(k["tipo"], n0(k["n"]), u.pc(k["n"], x["total"])) for k in K])),
         ("Evolución (1 de enero)", u.t(["Año", "Empleados públicos"], [(k["anio"], n0(k["total"])) for k in reversed(E)]) + "<p>" + " ".join(f"{r['anio']}: {b.E(r['texto'])}" for r in D["rupturas"]) + "</p>"),
         ("Coste de personal", u.t(["Año", "M€", "% del PIB"], [(k["anio"], n0(k["total"]), u.p(k["pct_pib"])) for k in reversed(D["coste"][-10:])]) + "<p>Sueldos y cotizaciones de todas las administraciones.</p>")],
        [("¿Todos los empleados públicos son funcionarios?", f"No. Los funcionarios de carrera son el {u.pc(car, x['total'])}. El resto son interinos ({u.pc(inte, x['total'])}), personal laboral y otros, como quienes están en prácticas."),
         ("¿Cuántos policías y guardias civiles hay?", f"{n0(pol['Policía Nacional'])} policías nacionales, {n0(pol['Guardia Civil'])} guardias civiles y {n0(pol['Policías autonómicas'])} policías autonómicos a {fd}. No incluye la Policía Local, que el registro no separa."),
         ("¿Cuánto cuestan los empleados públicos?", f"{n0(c['total'])} millones de euros en {c['anio']}, el {u.p(c['pct_pib'])} del PIB, entre sueldos y cotizaciones (Eurostat).")],
        f'<a href="{b.E(D["fuente"]["efectivos_url"])}" rel="noopener">Registro Central de Personal</a>, estadística del personal al servicio de las administraciones públicas. Cuenta a todo el personal, no solo a los funcionarios. Coste: Eurostat (gov_10a_exp), remuneración de asalariados.',
        "funcionarios", fd, "Empleados públicos")


def sindicatos(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    S, H, V, f, af = D["subvenciones"]["serie"], D["huelgas"], D["convenios"]["serie"], D["irpf"]["serie"][-1], D["afiliacion"]["serie"][-1]
    s, h = S[-1], H["serie"][-1]; a = max(D["subvenciones"]["repartos"], key=int); R = D["subvenciones"]["repartos"][a]
    W = sorted(R["datos"], key=lambda x: -x[2]); v = V[-1]; pos = [x[0] for x in D["afiliacion"]["paises"]].index("España") + 1
    resp = (f"El Estado reparte <b>{n(s[1] / 1e6, 1 if s[1] % 1e6 else 0)} millones de euros</b> entre los sindicatos en {s[0]}, en su principal subvención anual. En el reparto de {a}, {W[0][1]} recibió {n0(W[0][3])} € y {W[1][1]}, {n0(W[1][3])} €. "
            f"No incluye las ayudas de comunidades y ayuntamientos ni el dinero para formación. Fuente: Base de Datos Nacional de Subvenciones.")
    u.ficha("sindicatos", "Subvenciones a los sindicatos: reparto, delegados y afiliados",
        f"Los sindicatos reciben {n(s[1] / 1e6, 1 if s[1] % 1e6 else 0)} millones de euros del Estado en {s[0]}. Reparto por sindicato, delegados, afiliación, huelgas y convenios.", f"Datos de {s[0]}", resp,
        [(f"Reparto de la subvención de {a}", u.t(["Sindicato", "Euros", "Delegados", "% de los delegados"], [(x[1], n0(x[3]), n0(x[2]), u.pc(x[2], R["delegados"])) for x in W[:12]]) + f"<p>El dinero se divide a partes iguales entre los delegados: {n(R['por_delegado'])} € por cada uno. El número de delegados se deduce de ese reparto y solo cubre a los {len(W)} sindicatos que cobraron.</p>"),
         ("Subvención por año", u.t(["Año", "Euros"], [(x[0], n0(x[1])) for x in reversed(S)])),
         ("Huelgas por año", u.t(["Año", "Huelgas", "Participantes", "Jornadas no trabajadas"], [(x[0], n0(x[1]), n0(x[2]), n0(x[3])) for x in reversed(H["serie"][-10:])])),
         ("Subida salarial de los convenios", u.t(["Año", "Trabajadores", "Subida pactada"], [(f"{x[0]}{' (provisional)' if x[5] else ''}", n0(x[2]), u.p(x[3], 2)) for x in reversed(V)]))],
        [("¿Cuántos afiliados tienen los sindicatos en España?", f"El {u.p(af[1])} de los asalariados pertenece a un sindicato ({af[0]}), según la OCDE; la media de la organización es del {u.p(af[2])}. Los sindicatos publican su número de afiliados, pero ninguna fuente oficial lo comprueba."),
         ("¿Qué sindicato tiene más delegados?", f"{W[0][1]}, con {n0(W[0][2])} delegados, seguido de {W[1][1]} ({n0(W[1][2])}) y {W[2][1]} ({n0(W[2][2])}), según el reparto de {a}."),
         ("¿Cuántas huelgas hay al año en España?", f"{n0(h[1])} en {h[0]}, con {n0(h[2])} participantes y {n0(h[3])} jornadas no trabajadas, según el Ministerio de Trabajo.")],
        "Subvención: convocatoria del Ministerio de Trabajo en proporción a la representatividad, en la Base de Datos Nacional de Subvenciones (origen de los datos: Intervención General de la Administración del Estado). El número de delegados es un cálculo propio a partir del reparto oficial. "
        "Huelgas y convenios: Ministerio de Trabajo. Afiliación: OCDE. " + SIN_IPC, "sindicatos", f"año {s[0]}", "Sindicatos")


def inmigracion(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    P, A, e = D["poblacion"]["serie"], D["afiliacion"], D["epa"]["serie"][-1]
    x, x1, x10 = P[-1], P[-2], P[-11]; fd = b.fecha_es(D["poblacion"]["fecha"]); f, f1 = A["serie"][-1], A["serie"][-13]
    pa = D["paises"]; cc = sorted(D["ccaa"], key=lambda c: -c["ext"] / c["pob"]); se = sorted(A["sectores"], key=lambda q: -q[1])
    resp = (f"En España viven <b>{n0(x[3])} personas nacidas en el extranjero</b>, el {u.pc(x[3], x[1])} de la población, a {fd}. De nacionalidad extranjera son <b>{n0(x[2])}</b> ({u.pc(x[2], x[1])}), {u.mas(x[2], x1[2])} que un año antes. Entre los nacidos fuera, {n0(x[4])} ya tienen la nacionalidad española. Fuente: INE.")
    u.ficha("inmigracion", "Inmigrantes en España: cuántos hay, países y comunidades",
        f"En España viven {n0(x[3])} personas nacidas en el extranjero y {n0(x[2])} con nacionalidad extranjera ({fd}). Países, comunidades y empleo.", f"Datos a {fd}", resp,
        [("Datos clave", u.t(["Dato", "Valor", "% del total"], [("Nacidos en el extranjero", n0(x[3]), u.pc(x[3], x[1])), ("Con nacionalidad extranjera", n0(x[2]), u.pc(x[2], x[1])), ("Nacidos fuera con nacionalidad española", n0(x[4]), u.pc(x[4], x[1])),
            (f"Trabajadores extranjeros afiliados ({u.mes(f[0])})", n0(f[1]), u.pc(f[1], A["total"]) + " de los afiliados")])),
         ("Nacionalidades más numerosas", u.t(["Nacionalidad", "Personas", "En 1 año"], [(c["n"], n0(c["pob"]), u.vp(c["pob"], c["pob_hace1"])) for c in pa])),
         ("Por comunidad autónoma", u.t(["Comunidad", "Extranjeros", "% de su población", "Nacidos fuera", "% de su población"], [(c["n"], n0(c["ext"]), u.pc(c["ext"], c["pob"]), n0(c["nacidos"]), u.pc(c["nacidos"], c["pob"])) for c in cc])),
         (f"Sectores donde más trabajan ({u.mes(f[0])})", u.t(["Sector", "Afiliados extranjeros", "% del sector"], [(q[0], n0(q[1]), u.p(q[2])) for q in se[:10]]) + "<p>Régimen General y autónomos; no incluye los sistemas especiales del campo y del hogar.</p>"),
         ("Evolución (1 de enero)", u.t(["Año", "Nacionalidad extranjera", "Nacidos en el extranjero", "% nacidos fuera"], [(q[0], n0(q[2]), n0(q[3]), u.pc(q[3], q[1])) for q in reversed(P)]))],
        [("¿Es lo mismo extranjero que inmigrante?", f"No. Extranjero es quien no tiene la nacionalidad española; inmigrante, en sentido amplio, quien nació fuera. Hay {n0(x[4])} personas nacidas en el extranjero que ya son españolas, y también extranjeros nacidos en España."),
         ("¿De qué países vienen los extranjeros que viven en España?", f"Las nacionalidades más numerosas son {pa[0]['n']} ({n0(pa[0]['pob'])}), {pa[1]['n']} ({n0(pa[1]['pob'])}) y {pa[2]['n']} ({n0(pa[2]['pob'])}), a {fd}."),
         ("¿Cuántos extranjeros trabajan en España?", f"{n0(f[1])} afiliados a la Seguridad Social de media en {u.mes(f[0])}, el {u.pc(f[1], A['total'])} del total y {u.mas(f[1], f1[1])} que un año antes."),
         ("¿Tienen más paro los extranjeros?", f"{'Sí' if e[2] > e[1] else 'No'}: su tasa de paro es del {u.p(e[2])} y la de los españoles, del {u.p(e[1])} ({u.tri(e[0])}, EPA)."),
         ("¿Cuánto ha crecido la población extranjera en 10 años?", f"De {n0(x10[2])} personas en {x10[0]} a {n0(x[2])} en {x[0]}: {u.vp(x[2], x10[2])}.")],
        "INE, Estadística Continua de Población y Encuesta de Población Activa; Tesorería General de la Seguridad Social, afiliados medios de cada mes. Cuenta a la población residente. La población y los afiliados son de fechas distintas, así que no deben dividirse entre sí.",
        "inmigracion", fd, "Inmigración")


def educacion(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    A, V, N, J, Q, Z = D["abandono"]["serie"], D["nivel"]["serie"][-1], D["ninis"]["serie"][-1], D["paro_juvenil"]["serie"][-1], D["pisa"]["espana"][-1], D["gasto"]["serie"][-1]
    a, a10, W = A[-1], A[-11], D["comunidades"]; ue = {x[0]: x for x in D["pisa"]["ue"]}.get(Q[0]); pf = [set(x) for x in W["poco_fiables"]]
    cc = sorted((c for c in W["datos"] if c[0] != "España"), key=lambda c: -(c[1] if c[1] is not None else -1)); fi = [c for c in cc if c[1] is not None and c[0] not in pf[0]]
    ast = lambda c, k: u.p(c[k]) + ("*" if c[k] is not None and c[0] in pf[k - 1] else "")
    resp = (f"La tasa de abandono escolar temprano en España fue del <b>{u.p(a[1])}</b> en {a[0]}, frente al {u.p(a[2])} de la Unión Europea. Mide a los jóvenes de 18 a 24 años que tienen como mucho la ESO y no siguen estudiando. Es del {u.p(a[3])} en los hombres y del {u.p(a[5])} en las mujeres. Fuente: Eurostat.")
    u.ficha("abandono-escolar", "Abandono escolar en España: tasa, comunidades y PISA",
        f"El abandono escolar temprano es del {u.p(a[1])} en España y del {u.p(a[2])} en la UE ({a[0]}). Evolución, comunidades, PISA, paro juvenil y ninis.", f"Datos de {a[0]}", resp,
        [("Datos clave", u.t(["Dato", "España", "Unión Europea", "Año"], [("Abandono escolar temprano", u.p(a[1]), u.p(a[2]), a[0]), ("Jóvenes de 15 a 29 que ni estudian ni trabajan", u.p(N[1]), u.p(N[2]), N[0]), ("Paro juvenil (menores de 25 años)", u.p(J[1]), u.p(J[2]), J[0]),
            ("Bajo nivel en matemáticas (PISA)", u.p(Q[1]), u.p(ue[1]) if ue else "–", Q[0]), ("Gasto público en educación, % del PIB", u.p(Z[2]), u.p(D["paises"]["datos"][1][7]), Z[0])])),
         ("Evolución del abandono escolar", u.t(["Año", "España", "UE", "Hombres, España", "Mujeres, España"], [(x[0], u.p(x[1]), u.p(x[2]), u.p(x[3]), u.p(x[5])) for x in reversed(A)]) + f"<p>La forma de medirlo cambió en {lista([str(r) for r in D['abandono']['rupturas']])}: las cifras de antes y de después no son del todo comparables.</p>"),
         (f"Por comunidad autónoma ({W['fechas'][0]})", u.t(["Comunidad", "Abandono", "Estudios superiores (25-34)", "Paro juvenil", "Ni estudian ni trabajan"], [(c[0], *(ast(c, k) for k in range(1, 5))) for c in cc]) + "<p>* Dato poco fiable según Eurostat, por la muestra pequeña. El guion indica que no se publica.</p>"),
         ("Resultados de PISA: alumnos por debajo del nivel básico", u.t(["Año", "Matemáticas", "Lectura", "Ciencias"], [(x[0], *(u.p(y) for y in x[1:])) for x in reversed(D["pisa"]["espana"])]) + "<p>Alumnos de 15 años que no llegan al nivel 2. Cuanto más bajo, mejor.</p>")],
        [("¿Qué comunidad tiene más abandono escolar?", f"Entre las que tienen datos fiables, {la(fi[0][0])} ({u.p(fi[0][1])}), por delante {del_(fi[1][0])} ({u.p(fi[1][1])}). La que menos, {la(fi[-1][0])} ({u.p(fi[-1][1])}), en {W['fechas'][0]}."),
         ("¿Ha bajado el abandono escolar en España?", f"{'Sí' if a[1] < a10[1] else 'No'}: era del {u.p(a10[1])} en {a10[0]} y fue del {u.p(a[1])} en {a[0]}, aunque la forma de medirlo cambió entre medias."),
         ("¿Cuántos jóvenes tienen estudios superiores?", f"El {u.p(V[3])} de los jóvenes de 25 a 34 años terminó FP superior o la universidad ({V[0]})."),
         ("¿Cuántos jóvenes ni estudian ni trabajan en España?", f"El {u.p(N[1])} de los jóvenes de 15 a 29 años en {N[0]}, frente al {u.p(N[2])} de la Unión Europea.")],
        "Eurostat, que reúne los datos oficiales de cada país: abandono (edat_lfse_14), nivel de estudios, jóvenes que ni estudian ni trabajan, paro juvenil, gasto público y PISA (OCDE). El paro juvenil se calcula sobre los jóvenes que trabajan o buscan trabajo, no sobre todos.",
        "educacion", f"año {a[0]}", "Abandono escolar")


def sedes(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    G = D["empresas"]; es = [x for x in G if x.get("pais") == "ES"]; cc, mu = {}, {}
    for x in es:
        cc[x["ccaa"]] = cc.get(x["ccaa"], 0) + 1; mu[x["municipio"]] = mu.get(x["municipio"], 0) + 1
    oc, om = (sorted(d.items(), key=lambda k: (-k[1], k[0])) for d in (cc, mu)); an = D["anios"][-1]; P = D["provincias"]; S = D["sociedades"]
    comp = {c: [sum(P[p][k][-1] for p in ps) for k in (0, 1)] for c, ps in D["ccaa"].items()}; T = [P["ES"][k][-1] for k in (0, 1)]
    fuera = [x for x in G if x.get("pais") and x["pais"] != "ES"]; no = [x["n"] for x in G if not x["lei"]]
    lug = lambda x: "Ámsterdam" if x == "Amsterdam" else x
    fd = b.fecha_es(D["generado"]); mes = u.mes(D["fechas"]["sociedades"]); B = D["asalariadas"][-1]
    resp = (f"<b>{oc[0][1]} de las {len(G)} grandes empresas</b> del ranking de Brújula tienen su domicilio social en {la(oc[0][0])}, {mu.get('Madrid', 0)} de ellas en la ciudad de Madrid. Les siguen {lista([f'{la(c)} ({k})' for c, k in oc[1:4]])}. "
            f"El ranking no es exhaustivo. De todas las empresas con 250 empleados o más, el {u.pc(comp[oc[0][0]][1], T[1])} está en {la(oc[0][0])}. Fuentes: registro LEI e INE.") if oc[0][0] == "Comunidad de Madrid" else (
            f"<b>{May(la(oc[0][0]))}</b> reúne el domicilio social de {oc[0][1]} de las {len(G)} grandes empresas del ranking de Brújula. Les siguen {lista([f'{la(c)} ({k})' for c, k in oc[1:4]])}. El ranking no es exhaustivo. Fuentes: registro LEI e INE.")
    ver = [x["n"] for x in es if not x["vigente"]]
    notas = (f"<p>* Registro sin renovar: el domicilio puede haber cambiado.</p>" if ver else "") + (f"<p>Sin registro LEI: {b.E(lista(no))}.</p>" if no else "")
    u.ficha("sedes-empresas", "Sedes de las grandes empresas de España por ciudad y comunidad",
        f"Domicilio social de {len(G)} grandes empresas de España: {oc[0][1]} están en {la(oc[0][0])}. Empresas por comunidad, sociedades creadas y disueltas.", f"Sedes consultadas el {fd}", resp,
        [("Domicilio social de cada empresa", u.t(["Empresa", "Municipio", "Comunidad"], [(x["n"] + ("" if x.get("vigente", True) else "*"), lug(x["municipio"]) + ("" if x["pais"] == "ES" else " (fuera de España)"), x.get("ccaa", "–")) for x in G if x["lei"]]) + notas),
         (f"Empresas por comunidad ({an})", u.t(["Comunidad", "Empresas", "Con 250 empleados o más", "% de las grandes"], [(c, n0(v[0]), n0(v[1]), u.pc(v[1], T[1])) for c, v in sorted(comp.items(), key=lambda k: -k[1][1])] + [("España", n0(T[0]), n0(T[1]), "100 %")]) + "<p>Datos a 1 de enero. El INE sitúa cada empresa en la provincia de su sede.</p>"),
         (f"Sociedades creadas y disueltas (12 meses hasta {mes})", u.t(["Comunidad", "Creadas", "Disueltas"], [(c, n0(S[c][0]), n0(S[c][1])) for c in sorted((k for k in S if k != "ES"), key=lambda k: -S[k][0])] + [("España", n0(S["ES"][0]), n0(S["ES"][1]))]))],
        [("¿Cuántas empresas hay en España?", f"{n0(T[0])} a 1 de enero de {an}, según el INE. Con asalariados son {n0(B[1])}, y con 250 empleados o más, {n0(T[1])}."),
         ("¿Qué ciudades tienen más sedes de grandes empresas?", f"De las {len(G)} del ranking: {lista([f'{c} ({k})' for c, k in om[:3]])}."),
         *([("¿Qué empresas españolas tienen la sede fuera de España?", f"De las del ranking, {lista([x['n'] + ', en ' + lug(x['municipio']) for x in fuera])}.")] if fuera else []),
         ("¿Se crean más empresas de las que cierran?", f"{'Sí' if S['ES'][0] > S['ES'][1] else 'No'}: en los 12 meses hasta {mes} se crearon {n0(S['ES'][0])} sociedades mercantiles y se disolvieron {n0(S['ES'][1])}. No incluye a los autónomos.")],
        "Domicilio social: registro mundial LEI (GLEIF), que se contrasta con el Registro Mercantil. Es la dirección legal y puede no coincidir con las oficinas centrales. Empresas por provincia y tamaño: INE, Directorio Central de Empresas. Sociedades: INE, Sociedades Mercantiles. "
        'Las grandes empresas son las del <a href="/brujula/fichas/#empresas">ranking por facturación</a>.', "mapa-sedes", fd, "Sedes de grandes empresas")


def comparativas(b, D):
    u, n, n0 = U(b), b.nf, lambda x: b.nf(x, 0)
    I, W, e, C, M = {x["id"]: x for x in D["indicadores"]}, {x["id"]: x for x in D["g7"]["indicadores"]}, D["euros"]["serie"], D["convergencia"], D["mensual"]
    v = lambda x, y: "–" if y is None else n(y, x["dec"])
    ult = lambda i: I[i]["serie"][-1]
    uni = {"%": " %", "% del PIB": " % del PIB", "años": " años", "UE = 100": ""}
    val = lambda i, k=1: v(I[i], ult(i)[k]) + uni[I[i]["unidad"]]
    p, a, mx = I["pib"], I["pib"]["anio"], max(I["pib"]["serie"], key=lambda x: x[1])
    R = [x[0] for x in p["ranking"]]
    k = R.index("España")
    G = sorted(W["pib"]["datos"].items(), key=lambda x: -x[1])
    e0 = next(x for x in e if x[0] == e[-1][0] - 10)
    resp = (f"El PIB per cápita de España fue de <b>{n0(e[-1][1])} € en {e[-1][0]}</b>, frente a {n0(e[-1][2])} € de media en la Unión Europea. Si se descuenta que los precios son distintos en cada país, España está en el {n0(ult('pib')[1])} % de la media europea. "
            f"Es el puesto {p['puesto']} de los 27, de más a menos. Fuente: Eurostat.")
    u.ficha("pib-per-capita", "PIB per cápita de España: comparación con la UE y el G7",
        f"El PIB per cápita de España fue de {n0(e[-1][1])} € en {e[-1][0]}, el {n0(ult('pib')[1])} % de la media de la UE con los precios igualados. Evolución, 27 países y G7.", f"Datos de {a}", resp,
        [("Datos clave", u.t(["Dato", "España", "Unión Europea", "Año"], [("PIB por habitante, en euros", n0(e[-1][1]), n0(e[-1][2]), str(e[-1][0]))] + [(I[i]["nombre"] + " (UE = 100)", val(i), "100", str(I[i]["anio"])) for i in ("pib", "consumo", "productividad", "precios")])),
         (f"PIB por habitante en los 27 países ({a})", u.t(["Puesto", "País", "UE = 100"], [(str(1 + sum(y[1] > x[1] for y in p["ranking"])), x[0], n0(x[1])) for x in p["ranking"]]) + f"<p>{p['que']}</p>"),
         (f"España y el G7 ({W['pib']['periodo']})", u.t(["País", "PIB por habitante", "PIB por trabajador"], [(c, f"{n0(y)} $", f"{n0(W['trabajador']['datos'][c])} $") for c, y in G]) + "<p>Dólares de 2021, descontada la diferencia de precios entre países. Fuente: Banco Mundial. España no es miembro del G7.</p>"),
         ("Evolución", u.t(["Año", "España, €", "UE, €", "España (UE = 100)"], [(x[0], n0(x[1]), n0(x[2]), n0(y[1])) for x, y in zip(reversed(e), reversed(p["serie"]))]))],
        [("¿Se acerca España a la media europea?", f"En {a} estaba en el {n0(ult('pib')[1])} % de la media de los 27, y diez años antes, en el {n0(p['antes'][1])} %. El máximo fue el {n0(mx[1])} % de {mx[0]}, con los precios igualados entre países."),
         ("¿Cuánto ha crecido el PIB per cápita en 10 años?", f"Ha pasado de {n0(e0[1])} € en {e0[0]} a {n0(e[-1][1])} € en {e[-1][0]}: {u.vp(e[-1][1], e0[1])}, sin descontar la inflación."),
         ("¿Qué países de la UE tienen un PIB per cápita parecido al de España?", f"Con los precios igualados, los más cercanos son {lista([f'{x[0]} ({n0(x[1])})' for x in p['ranking'][max(0, k - 2):k] + p['ranking'][k + 1:k + 3]])}; España tiene un {n0(ult('pib')[1])} sobre 100."),
         ("¿Es lo mismo el PIB per cápita que el sueldo medio?", "No. El PIB per cápita reparte todo lo que produce el país entre todos sus habitantes, trabajen o no, e incluye los beneficios de las empresas y los impuestos.")],
        "PIB por habitante en euros y comparación europea: Eurostat, contabilidad nacional anual; los últimos años son provisionales. «Con los precios igualados» quiere decir en paridad de poder adquisitivo: se descuenta que la misma cesta cuesta distinto en cada país. La comparación con el G7 es del Banco Mundial.",
        "comparativas", str(a), "PIB per cápita")

    con = [x for x in D["indicadores"] if x["mejor"]]
    dd = {x["id"]: round(x["serie"][-1][1] - x["serie"][-1][2], x["dec"]) * x["mejor"] for x in con}
    nom = lambda x: x["nombre"].replace("Déficit (−) o superávit", "Saldo público").replace("Inversión en I+D", "inversión en I+D")
    baja = lambda x: nom(x) if nom(x)[:3] == "PIB" else nom(x)[0].lower() + nom(x)[1:]
    mej, peo, igu = [x for x in con if dd[x["id"]] > 0], [x for x in con if dd[x["id"]] < 0], [x for x in con if dd[x["id"]] == 0]
    par, inf = M["paro"], M["inflacion"]
    f0 = f"{min(x['anio'] for x in D['indicadores'])}-{max(x['anio'] for x in D['indicadores'])}"
    resp = (f"España está <b>mejor que la media europea en {len(mej)} de {len(con)} indicadores y peor en {len(peo)}</b>. Va por delante en {lista([baja(x) for x in mej])}. Va por detrás en {lista([baja(x) for x in peo])}. "
            + (f"Está igual en {lista([baja(x) for x in igu])}. " if igu else "") + f"Fuente: Eurostat, último año disponible de cada indicador ({f0}).")
    u.ficha("espana-union-europea", "España frente a la Unión Europea: 18 indicadores comparados",
        f"España frente a la media de la UE en {len(D['indicadores'])} indicadores: PIB, paro, deuda, inflación, educación, pobreza y esperanza de vida, con su puesto entre los 27.", f"Datos de {f0}", resp,
        [("España y la media europea", u.t(["Indicador", "España", "UE", "Puesto de 27", "Año"], [(f"{x['nombre']} ({x['unidad']})", v(x, x["serie"][-1][1]), v(x, x["serie"][-1][2]), f"{x['puesto']}.º", str(x["anio"])) for x in D["indicadores"]])
            + "<p>El puesto va de la cifra más alta a la más baja: ser el 1.º en paro significa tener la tasa más alta.</p>"),
         ("Hace diez años", u.t(["Indicador", "España", "UE", "Puesto de 27", "Año"], [(f"{x['nombre']} ({x['unidad']})", v(x, x["antes"][1]), v(x, x["antes"][2]), f"{x['antes'][3]}.º", str(x["antes"][0])) for x in D["indicadores"] if x["antes"]])),
         ("El país con la cifra más alta y el de la más baja", u.t(["Indicador", "Más alta", "Más baja"], [(x["nombre"], *(f"{y[0]} ({v(x, y[1])})" for y in (x["ranking"][0], x["ranking"][-1]))) for x in D["indicadores"]])),
         ("Qué mide cada indicador", "<ul>" + "".join(f"<li><b>{b.E(x['nombre'])}</b>: {b.E(x['que'])}</li>" for x in D["indicadores"]) + "</ul>")],
        [("¿Tiene España más paro que la media europea?", f"{'Sí' if par['espana'] > par['ue'] else 'No'}: el {u.p(par['espana'])} en {u.mes(par['mes'])}, frente al {u.p(par['ue'])} de la Unión Europea, según Eurostat. La media de {I['paro']['anio']} fue del {val('paro')}, {'la más alta' if I['paro']['puesto'] == 1 else 'la ' + str(I['paro']['puesto']) + '.ª más alta'} de los 27."),
         ("¿Suben más los precios en España que en Europa?", f"{'Sí' if inf['espana'] > inf['ue'] else 'No'}: en {u.mes(inf['mes'])} la inflación armonizada era del {u.p(inf['espana'])} en España y del {u.p(inf['ue'])} en la Unión Europea."),
         ("¿Debe España más que la media europea?", f"{'Sí' if ult('deuda')[1] > ult('deuda')[2] else 'No'}: la deuda pública era del {val('deuda')} en {I['deuda']['anio']}, frente al {val('deuda', 2)} de media. En el déficit, el saldo fue del {val('saldo')} en España y del {val('saldo', 2)} en la UE."),
         ("¿Se pagan más impuestos en España que en Europa?", f"En conjunto, {'más' if ult('impuestos')[1] > ult('impuestos')[2] else 'menos'}: los impuestos y las cotizaciones sumaron el {val('impuestos')} en {I['impuestos']['anio']}, frente al {val('impuestos', 2)} de la UE. Es la recaudación total, no lo que paga cada persona."),
         ("¿Es más barato vivir en España que en la media de Europa?", f"{'Sí' if ult('precios')[1] < 100 else 'No'}: la misma cesta de bienes y servicios de los hogares cuesta {val('precios')} € en España por cada 100 € de media en la UE ({I['precios']['anio']}). No quiere decir que se viva mejor: los ingresos también son distintos en cada país.")],
        "Todos los indicadores son de Eurostat, que recoge los datos oficiales de cada país con los mismos criterios. «Mejor» y «peor» comparan la cifra redondeada con la media de la UE en los indicadores donde más o menos es claramente mejor; quedan fuera el nivel de precios, los impuestos, el gasto en educación y la energía renovable. "
        "Los últimos años pueden ser provisionales. En Irlanda y Luxemburgo, el PIB está inflado por las multinacionales y los trabajadores que viven al otro lado de la frontera.",
        "comparativas", f0, "Comparación con la Unión Europea")


GENERA = {"vivienda": vivienda, "energia": energia, "presupuestos": presupuestos, "ayudas": ayudas, "territorios": territorios, "pensiones": pensiones, "economia-sumergida": sumergida,
          "salarios": salarios, "funcionarios": funcionarios, "sindicatos": sindicatos, "inmigracion": inmigracion, "educacion": educacion, "sedes": sedes, "comparativas": comparativas}


def todas(b):
    for datos, f in GENERA.items():
        f(b, b.J(b.D / f"{datos}.json"))
