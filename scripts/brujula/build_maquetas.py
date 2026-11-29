#!/usr/bin/env python3
"""Brújula: prepara las MAQUETAS de los paneles futuros (pensiones, sindicatos, presupuestos, ayudas, sedes, territorios).

Los datos de las maquetas son de MUESTRA (ilustrativos, inventados con coherencia interna) salvo el mapa de sedes, que reutiliza
las sedes ya recopiladas en empresas.json y patrimonios.json (sin verificar del todo). Nada de esto es información real publicable:
las páginas llevan un aviso visible y no se indexan.

Salida: brujula/data/maquetas/espana.geojson, muestra.json y sedes.json
Uso (raíz del repo): python3 scripts/brujula/build_maquetas.py
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
OUT = RAIZ / "brujula/data/maquetas"
OUT.mkdir(parents=True, exist_ok=True)


def guardar(n, d):
    (OUT / n).write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf8")


# ------------------------------------------------------------------ Mapa: provincias → comunidades (Canarias reubicada)
CCAA = {
    "Andalucía": "04 11 14 18 21 23 29 41", "Aragón": "22 44 50", "Principado de Asturias": "33", "Illes Balears": "07", "Canarias": "35 38",
    "Cantabria": "39", "Castilla y León": "05 09 24 34 37 40 42 47 49", "Castilla-La Mancha": "02 13 16 19 45", "Cataluña": "08 17 25 43",
    "Comunitat Valenciana": "03 12 46", "Extremadura": "06 10", "Galicia": "15 27 32 36", "Comunidad de Madrid": "28", "Región de Murcia": "30",
    "Navarra": "31", "País Vasco": "01 20 48", "La Rioja": "26", "Ceuta": "51", "Melilla": "52"}
CORTO = {"Principado de Asturias": "Asturias", "Comunidad de Madrid": "Madrid", "Región de Murcia": "Murcia", "Comunitat Valenciana": "C. Valenciana", "Castilla-La Mancha": "Castilla-La Mancha"}
PROV2CCAA = {p: c for c, ps in CCAA.items() for p in ps.split()}
DX, DY = 6.2, 6.4  # desplazamiento del recuadro de Canarias


def desplaza(coords, dx, dy):
    if isinstance(coords[0], (int, float)):
        return [round(coords[0] + dx, 4), round(coords[1] + dy, 4)]
    return [desplaza(c, dx, dy) for c in coords]


g = json.loads((RAIZ / "atalaya/data/provincias.geojson").read_text(encoding="utf8"))
feats = []
for f in g["features"]:
    c = f["properties"]["c"]
    cc = PROV2CCAA[c]
    geom = f["geometry"]
    if cc == "Canarias":
        geom = {"type": geom["type"], "coordinates": desplaza(geom["coordinates"], DX, DY)}
    feats.append({"type": "Feature", "properties": {"c": c, "n": f["properties"]["n"], "ccaa": cc, "ccaa_corto": CORTO.get(cc, cc)}, "geometry": geom})
guardar("espana.geojson", {"type": "FeatureCollection", "features": feats, "canarias_caja": [[34.2, -12.6], [36.4, -6.4]]})

# ------------------------------------------------------------------ Territorios (muestra): ingresos, gasto, aportación
POB = {"Andalucía": 8600, "Aragón": 1350, "Principado de Asturias": 1010, "Illes Balears": 1210, "Canarias": 2230, "Cantabria": 590, "Castilla y León": 2390,
       "Castilla-La Mancha": 2090, "Cataluña": 8010, "Comunitat Valenciana": 5300, "Extremadura": 1050, "Galicia": 2700, "Comunidad de Madrid": 7050,
       "Región de Murcia": 1560, "Navarra": 670, "País Vasco": 2220, "La Rioja": 320, "Ceuta": 85, "Melilla": 86}
IDX = {"Comunidad de Madrid": 1.38, "País Vasco": 1.30, "Navarra": 1.24, "Cataluña": 1.16, "Illes Balears": 1.10, "Aragón": 1.05, "La Rioja": 1.04, "Cantabria": 0.99,
       "Castilla y León": 0.98, "Principado de Asturias": 0.95, "Galicia": 0.92, "Comunitat Valenciana": 0.90, "Ceuta": 0.90, "Melilla": 0.88, "Región de Murcia": 0.85,
       "Canarias": 0.84, "Castilla-La Mancha": 0.82, "Andalucía": 0.80, "Extremadura": 0.72}
POLIT = [("Pensiones", 0.33), ("Sanidad", 0.17), ("Educación", 0.11), ("Servicios sociales y empleo", 0.12), ("Infraestructuras y transporte", 0.08), ("Seguridad y justicia", 0.06), ("Otros", 0.13)]
terr = []
for c, pob in POB.items():
    idx = IDX[c]
    ing_pc = 8900 * idx
    gas_pc = 9300 * (1.07 - 0.07 * idx) * (1.15 if c in ("Ceuta", "Melilla") else 1)
    ing, gas = pob * ing_pc / 1000, pob * gas_pc / 1000  # millones de euros
    terr.append({"ccaa": c, "corto": CORTO.get(c, c), "poblacion_miles": pob, "ingresos_meur": round(ing), "gasto_meur": round(gas), "saldo_meur": round(ing - gas),
                 "ingresos_pc": round(ing_pc), "gasto_pc": round(gas_pc), "indice_renta": idx,
                 "gasto_por_politica": [{"politica": p, "meur": round(gas * (s + (0.03 if p == 'Pensiones' and idx < 0.9 else 0) - (0.03 if p == 'Otros' and idx < 0.9 else 0)))} for p, s in POLIT]})
tot_i = sum(t["ingresos_meur"] for t in terr)
tot_g = sum(t["gasto_meur"] for t in terr)
for t in terr:
    t["aportacion_pct"] = round(t["ingresos_meur"] / tot_i * 100, 2)
    t["recepcion_pct"] = round(t["gasto_meur"] / tot_g * 100, 2)

# ------------------------------------------------------------------ Resto de paneles (muestra)
anios = list(range(2012, 2027))
pens_gasto = [round(x) for x in [112000, 117000, 121000, 124000, 128000, 132000, 138000, 146000, 153000, 160000, 172000, 184000, 192000, 201000, 210000]]
pens_pib = [10.9, 11.1, 11.2, 11.1, 11.0, 11.1, 11.2, 12.3, 12.1, 11.8, 11.6, 11.9, 12.0, 12.1, 12.2]
pensiones = {
    "kpis": [{"etiqueta": "Pensión media de jubilación", "valor": "1.560 €/mes", "nota": "Muestra"}, {"etiqueta": "Pensiones en vigor", "valor": "10,3 M", "nota": "Muestra"},
             {"etiqueta": "Gasto anual", "valor": "210.000 M€", "nota": "12,2 % del PIB · muestra"}, {"etiqueta": "Cotizantes por pensionista", "valor": "2,3", "nota": "Muestra"},
             {"etiqueta": "Fondo de reserva", "valor": "3.800 M€", "nota": "Muestra"}],
    "evolucion": [{"anio": a, "gasto_meur": g_, "pct_pib": p} for a, g_, p in zip(anios, pens_gasto, pens_pib)],
    "por_tipo": [{"tipo": "Jubilación", "n": 6.9}, {"tipo": "Viudedad", "n": 2.3}, {"tipo": "Incapacidad permanente", "n": 0.96}, {"tipo": "Orfandad", "n": 0.35}, {"tipo": "En favor de familiares", "n": 0.05}],
    "por_ccaa": [{"ccaa": CORTO.get(c, c), "pension_media": round(1180 + 520 * (IDX[c] - 0.7) / 0.7 * 0.8 + (40 if c in ("País Vasco", "Comunidad de Madrid") else 0))} for c in POB if c not in ("Ceuta", "Melilla")],
    "revalorizacion": [{"anio": a, "pct": p} for a, p in zip(range(2018, 2027), [1.6, 0.9, 0.9, 2.5, 8.5, 3.8, 2.8, 2.7, 2.8])],
    "proyeccion": [{"anio": a, "pct_pib": round(12.2 + 0.18 * (a - 2026) + (0.05 * (a - 2026)) ** 2 * (1 if a < 2046 else 0.6), 2)} for a in range(2026, 2051, 2)],
}
sind = {
    "kpis": [{"etiqueta": "Tasa de afiliación", "valor": "13,6 %", "nota": "Muestra"}, {"etiqueta": "Afiliados (CCOO + UGT)", "valor": "1,9 M", "nota": "Muestra"},
             {"etiqueta": "Delegados de personal", "valor": "290.000", "nota": "Muestra"}, {"etiqueta": "Cobertura de convenios", "valor": "81 %", "nota": "Trabajadores cubiertos · muestra"}],
    "representatividad": [{"sindicato": "CCOO", "pct": 38.9}, {"sindicato": "UGT", "pct": 37.2}, {"sindicato": "USO", "pct": 4.7}, {"sindicato": "ELA", "pct": 3.9}, {"sindicato": "CIG", "pct": 2.2},
                          {"sindicato": "CGT", "pct": 2.1}, {"sindicato": "LAB", "pct": 1.4}, {"sindicato": "Otros", "pct": 9.6}],
    "afiliacion": [{"anio": a, "ccoo": c, "ugt": u} for a, c, u in zip(range(2012, 2027), [1030, 1010, 970, 950, 960, 975, 990, 1000, 985, 1005, 1030, 1050, 1070, 1090, 1110], [900, 890, 860, 850, 860, 880, 895, 905, 890, 915, 940, 955, 970, 985, 1000])],
    "huelgas": [{"anio": a, "jornadas_perdidas_miles": j} for a, j in zip(range(2016, 2026), [1120, 950, 1250, 640, 1010, 780, 830, 1120, 980, 910])],
    "tabla": [{"sindicato": "CCOO", "ambito": "Estatal", "afiliados_miles": 1110, "delegados_miles": 112, "subvenciones_meur": 42.0},
              {"sindicato": "UGT", "ambito": "Estatal", "afiliados_miles": 1000, "delegados_miles": 107, "subvenciones_meur": 39.5},
              {"sindicato": "USO", "ambito": "Estatal", "afiliados_miles": 110, "delegados_miles": 13, "subvenciones_meur": 6.1},
              {"sindicato": "ELA", "ambito": "País Vasco y Navarra", "afiliados_miles": 100, "delegados_miles": 11, "subvenciones_meur": 4.0},
              {"sindicato": "CIG", "ambito": "Galicia", "afiliados_miles": 60, "delegados_miles": 6, "subvenciones_meur": 2.2},
              {"sindicato": "CGT", "ambito": "Estatal", "afiliados_miles": 70, "delegados_miles": 6, "subvenciones_meur": 1.8}],
}
anios_p = list(range(2012, 2027))
ing = [335, 338, 349, 366, 378, 401, 421, 410, 380, 441, 470, 500, 520, 545, 570]
gas = [410, 405, 398, 392, 389, 402, 412, 448, 520, 475, 495, 515, 535, 560, 590]
presup = {
    "kpis": [{"etiqueta": "Gasto no financiero", "valor": "590.000 M€", "nota": "2026 · muestra"}, {"etiqueta": "Ingresos no financieros", "valor": "570.000 M€", "nota": "2026 · muestra"},
             {"etiqueta": "Déficit", "valor": "−20.000 M€", "nota": "−1,3 % del PIB · muestra"}, {"etiqueta": "Intereses de la deuda", "valor": "42.000 M€", "nota": "Muestra"}],
    "evolucion": [{"anio": a, "ingresos": i, "gastos": g_, "prorrogado": a in (2019, 2020, 2024)} for a, i, g_ in zip(anios_p, ing, gas)],
    "por_politica": {"anios": [2012, 2016, 2020, 2024, 2026], "series": [
        {"politica": "Pensiones", "valores": [112, 131, 156, 186, 210]}, {"politica": "Transferencias a CCAA y entes locales", "valores": [95, 110, 130, 150, 160]},
        {"politica": "Sanidad y servicios sociales", "valores": [35, 38, 55, 64, 66]}, {"politica": "Educación y cultura", "valores": [18, 20, 24, 29, 31]},
        {"politica": "Defensa y seguridad", "valores": [16, 17, 19, 25, 27]}, {"politica": "Intereses de la deuda", "valores": [38, 32, 31, 39, 42]}, {"politica": "Otros", "valores": [96, 52, 105, 56, 54]}]},
    "actual": [{"politica": "Pensiones", "meur": 210000}, {"politica": "Transferencias a CCAA y entes locales", "meur": 160000}, {"politica": "Sanidad y servicios sociales", "meur": 66000},
               {"politica": "Intereses de la deuda", "meur": 42000}, {"politica": "Educación y cultura", "meur": 31000}, {"politica": "Defensa y seguridad", "meur": 27000}, {"politica": "Otros", "meur": 54000}],
}
ayudas = {
    "kpis": [{"etiqueta": "Concedido al año", "valor": "38.500 M€", "nota": "Muestra"}, {"etiqueta": "Convocatorias abiertas", "valor": "412", "nota": "Muestra"},
             {"etiqueta": "Beneficiarios", "valor": "6,1 M", "nota": "Personas y entidades · muestra"}, {"etiqueta": "Cierran este mes", "valor": "37", "nota": "Muestra"}],
    "por_destinatario": [{"destinatario": "Particulares", "meur": 14200}, {"destinatario": "Empresas", "meur": 11800}, {"destinatario": "Autónomos", "meur": 3100}, {"destinatario": "Entidades y ONG", "meur": 5200}, {"destinatario": "Administraciones", "meur": 4200}],
    "por_organismo": [{"organismo": "Seguridad Social", "meur": 9800}, {"organismo": "Transición Ecológica", "meur": 7400}, {"organismo": "Industria y Turismo", "meur": 6200}, {"organismo": "Transformación Digital", "meur": 4900},
                      {"organismo": "Vivienda", "meur": 3600}, {"organismo": "Trabajo y Economía Social", "meur": 3100}, {"organismo": "Otros", "meur": 3500}],
    "por_tipo": [{"tipo": "Subvención directa", "n": 41}, {"tipo": "Concurrencia competitiva", "n": 33}, {"tipo": "Bonificación o deducción", "n": 14}, {"tipo": "Préstamo o aval", "n": 12}],
    "convocatorias": [
        {"nombre": "Programa de eficiencia energética en viviendas", "organismo": "Transición Ecológica", "destinatario": "Particulares", "cuantia": "Hasta 18.800 €", "plazo": "2026-12-31", "estado": "Abierta"},
        {"nombre": "Digitalización de pymes", "organismo": "Transformación Digital", "destinatario": "Empresas", "cuantia": "Hasta 12.000 €", "plazo": "2026-12-15", "estado": "Abierta"},
        {"nombre": "Capitalización por desempleo (pago único)", "organismo": "Trabajo y Economía Social", "destinatario": "Autónomos", "cuantia": "Variable", "plazo": "Permanente", "estado": "Permanente"},
        {"nombre": "Ayuda al alquiler para jóvenes", "organismo": "Vivienda", "destinatario": "Particulares", "cuantia": "250 €/mes", "plazo": "2026-12-20", "estado": "Abierta"},
        {"nombre": "Proyectos industriales estratégicos", "organismo": "Industria y Turismo", "destinatario": "Empresas", "cuantia": "Hasta 20 M€", "plazo": "2027-01-31", "estado": "Abierta"},
        {"nombre": "Fomento de la economía social", "organismo": "Trabajo y Economía Social", "destinatario": "Entidades y ONG", "cuantia": "Hasta 150.000 €", "plazo": "2026-12-10", "estado": "Cierra pronto"},
        {"nombre": "Renovación de flota de transporte", "organismo": "Transición Ecológica", "destinatario": "Empresas", "cuantia": "Hasta 80.000 €", "plazo": "2026-11-30", "estado": "Cierra pronto"},
        {"nombre": "Ayuda por nacimiento o adopción", "organismo": "Seguridad Social", "destinatario": "Particulares", "cuantia": "1.000 €", "plazo": "Permanente", "estado": "Permanente"},
        {"nombre": "Investigación aplicada en salud", "organismo": "Ciencia e Innovación", "destinatario": "Entidades y ONG", "cuantia": "Hasta 400.000 €", "plazo": "2026-10-30", "estado": "Cerrada"}],
}
# ---- Gobiernos por fechas (presidentes y partidos de atalaya/data/gobiernos.json; las fechas de relevo en el año se afinan a mano)
GOB = json.loads((RAIZ / "atalaya/data/gobiernos.json").read_text(encoding="utf8"))
RELEVO = {2004: 2004.3, 2011: 2011.95, 2018: 2018.45}  # toma de posesión (decimal del año): abr-2004, dic-2011, jun-2018
gobiernos = []
for per in GOB["periodos"]:
    if per["hasta"] is not None and per["hasta"] < 2004:
        continue
    gobiernos.append({"presidente": per["presidente"], "partido": per["partido"], "desde": RELEVO.get(per["desde"], per["desde"]), "hasta": RELEVO.get(per["hasta"], per["hasta"]) if per["hasta"] else 2100,
                      "color": GOB["colorPartido"].get(per["partido"], "#94a3b8")})
gobiernos[-1]["nota"] = "Gobierno de coalición con Unidas Podemos (2020-2023) y con Sumar (desde 2023)"

A = list(range(2004, 2027))  # series largas 2004-2026
# Sindicatos: afiliación, subvenciones públicas y huelgas por año (MUESTRA)
sind["afiliacion"] = [{"anio": a, "ccoo": c, "ugt": u} for a, c, u in zip(A,
    [960, 990, 1010, 1040, 1050, 1030, 1000, 980, 950, 930, 920, 940, 960, 975, 990, 1000, 985, 1005, 1030, 1050, 1070, 1090, 1110],
    [850, 870, 890, 920, 930, 910, 880, 860, 840, 830, 830, 845, 860, 880, 895, 905, 890, 915, 940, 955, 970, 985, 1000])]
SUB = {"CCOO": [38, 40, 42, 45, 48, 46, 44, 40, 30, 26, 25, 28, 30, 32, 34, 36, 38, 40, 41, 42, 42.5, 43, 44],
       "UGT": [36, 38, 40, 43, 46, 44, 42, 38, 28, 24, 23, 26, 28, 30, 32, 34, 36, 38, 39, 39.5, 40, 40.5, 41],
       "USO": [5, 5.3, 5.6, 6, 6.3, 6, 5.8, 5.3, 4, 3.5, 3.4, 3.8, 4, 4.3, 4.6, 4.9, 5.2, 5.5, 5.7, 5.9, 6, 6.1, 6.2],
       "Otros": [8, 8.5, 9, 9.5, 10, 9.5, 9, 8.5, 6.5, 5.5, 5.3, 6, 6.5, 7, 7.5, 8, 8.5, 9, 9.3, 9.6, 9.8, 10, 10.2]}
NH = [690, 700, 780, 710, 760, 920, 990, 1010, 1100, 1050, 810, 770, 750, 800, 880, 850, 530, 640, 780, 830, 860, 880, 870]
JP = [1600, 900, 700, 1100, 1300, 1500, 6700, 2300, 8800, 1700, 1500, 1100, 900, 1100, 1500, 1200, 700, 900, 1000, 1200, 1300, 1100, 1000]
PA = [900, 520, 420, 640, 760, 830, 3200, 1100, 4300, 900, 780, 610, 500, 600, 780, 640, 400, 470, 560, 640, 700, 610, 560]
sind["subvenciones"] = [{"anio": a, **{k: v[i] for k, v in SUB.items()}, "total": round(sum(v[i] for v in SUB.values()), 1)} for i, a in enumerate(A)]
sind["huelgas"] = [{"anio": a, "n_huelgas": NH[i], "jornadas_perdidas_miles": JP[i], "participantes_miles": PA[i], "general": a in (2010, 2012)} for i, a in enumerate(A)]

# Ayudas: evolución de lo concedido por destinatario (MUESTRA, 2012-2026)
AY = list(range(2012, 2027))
ayudas["evolucion"] = {"anios": AY, "series": [
    {"destinatario": "Particulares", "valores": [6200, 6000, 6100, 6400, 6700, 7000, 7400, 7900, 11800, 12500, 13200, 13500, 13900, 14100, 14200]},
    {"destinatario": "Empresas", "valores": [4200, 4100, 4300, 4600, 4900, 5200, 5600, 6000, 9800, 12200, 13500, 12800, 12200, 12000, 11800]},
    {"destinatario": "Autónomos", "valores": [800, 780, 820, 900, 980, 1050, 1150, 1250, 3400, 2800, 2500, 2900, 3000, 3050, 3100]},
    {"destinatario": "Entidades y ONG", "valores": [2800, 2700, 2800, 3000, 3200, 3400, 3600, 3900, 4300, 4800, 5300, 5200, 5250, 5200, 5200]},
    {"destinatario": "Administraciones", "valores": [1800, 1700, 1800, 2000, 2200, 2400, 2600, 2800, 3500, 4000, 4500, 4300, 4250, 4200, 4200]}]}

# Pensiones: cotizantes y pirámide de población (MUESTRA)
TOTAL = [17.0, 17.8, 18.6, 19.2, 19.1, 18.0, 17.7, 17.5, 17.0, 16.5, 16.9, 17.5, 18.1, 18.7, 19.0, 19.6, 19.2, 19.8, 20.5, 21.0, 21.6, 22.0, 22.5]
AUTO = [3.0, 3.1, 3.2, 3.3, 3.3, 3.1, 3.1, 3.1, 3.1, 3.1, 3.1, 3.2, 3.2, 3.3, 3.3, 3.3, 3.2, 3.3, 3.3, 3.3, 3.4, 3.4, 3.4]
PENS = [8.0, 8.1, 8.2, 8.3, 8.4, 8.5, 8.6, 8.7, 8.8, 8.9, 9.0, 9.1, 9.2, 9.3, 9.4, 9.5, 9.6, 9.7, 9.8, 9.9, 10.0, 10.15, 10.3]
pensiones["cotizantes"] = [{"anio": a, "asalariados": round(TOTAL[i] - AUTO[i], 2), "autonomos": AUTO[i], "total": TOTAL[i], "pensiones": PENS[i], "ratio": round(TOTAL[i] / PENS[i], 2)} for i, a in enumerate(A)]
GR = ["0-4", "5-9", "10-14", "15-19", "20-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64", "65-69", "70-74", "75-79", "80-84", "85+"]
H0 = [960, 1150, 1330, 1290, 1200, 1330, 1480, 1690, 1930, 2000, 1990, 1850, 1590, 1280, 1050, 790, 560, 420]
M0 = [910, 1090, 1260, 1220, 1160, 1330, 1500, 1720, 1940, 2040, 2040, 1950, 1720, 1450, 1220, 980, 810, 800]
SURV = [0.995] * 12 + [0.975, 0.96, 0.93, 0.88, 0.78]  # supervivencia a 5 años por grupo de origen (muestra)


def piramide(anio):
    k = (anio - 2025) // 5
    res = []
    for base, nac in ((H0, 880), (M0, 830)):
        v = list(base)
        for paso in range(k):  # cada paso son 5 años: todo el mundo sube un grupo y nacen menos
            nv = [0.0] * 18
            for i in range(1, 18):
                nv[i] = v[i - 1] * SURV[i - 1]
            nv[17] += v[17] * 0.55
            for i in range(3, 9):  # entrada de inmigrantes en edades activas (muestra)
                nv[i] *= 1.07
            nv[0] = nac * (0.97 ** (paso + 1))
            v = nv
        res.append([round(x) for x in v])
    return res


def ratio_dep(h, m):
    pob = [h[i] + m[i] for i in range(18)]
    activos = pob[3] * 0.8 + sum(pob[4:13])
    mayores = sum(pob[13:])
    return round(mayores / activos * 100, 1), round(mayores / sum(pob) * 100, 1)


pens_piramide = {"grupos": GR, "anios": []}
for y in (2025, 2035, 2050):
    h, m = piramide(y)
    d, p65 = ratio_dep(h, m)
    pens_piramide["anios"].append({"anio": y, "hombres": h, "mujeres": m, "ratio_dependencia": d, "pct_65": p65, "poblacion_miles": sum(h) + sum(m)})
pensiones["piramide"] = pens_piramide
pensiones["dependencia"] = [{"anio": a, "ratio": r} for a, r in zip(range(2005, 2061, 5), [24.3, 25.4, 27.0, 28.2, 28.8, 34.0, 41.2, 48.0, 55.0, 61.6, 63.5, 64.0])]

# Inicio: cotizantes, empresas y paro a largo plazo (MUESTRA; cifras aproximadas)
EMPR = [1.10, 1.14, 1.19, 1.22, 1.20, 1.14, 1.12, 1.10, 1.08, 1.06, 1.07, 1.10, 1.13, 1.16, 1.19, 1.20, 1.14, 1.17, 1.20, 1.22, 1.25, 1.28, 1.30]
PARO = [10.6, 9.2, 8.5, 8.3, 11.3, 18.0, 20.1, 21.6, 25.2, 26.1, 24.4, 22.1, 19.6, 17.2, 15.3, 14.1, 15.5, 14.8, 12.9, 12.2, 11.3, 10.4, 10.1]
inicio = {"anios": A, "asalariados": [round(TOTAL[i] - AUTO[i], 2) for i in range(len(A))], "autonomos": AUTO, "empresas": EMPR, "paro": PARO}

# ---- Deuda y déficit (MUESTRA, AAPP; cifras aproximadas e ilustrativas)
PIB = [930, 1000, 1080, 1160, 1200, 1160, 1170, 1160, 1140, 1140, 1160, 1200, 1250, 1310, 1360, 1400, 1280, 1390, 1490, 1600, 1680, 1770, 1870]  # mil M€
DEUDA_PIB = [45.0, 42.3, 38.9, 35.8, 39.7, 53.3, 60.5, 69.9, 90.0, 95.5, 100.7, 99.3, 99.2, 98.6, 97.6, 98.2, 120.4, 118.3, 111.6, 107.7, 102.8, 101.7, 100.5]
DEFICIT_PIB = [-0.3, 1.0, 2.0, 1.9, -4.6, -11.3, -9.5, -9.7, -11.0, -7.5, -6.2, -5.3, -4.3, -3.1, -2.6, -3.1, -10.1, -6.7, -4.7, -3.5, -3.2, -2.8, -2.5]
INTERESES = [17, 18, 19, 20, 20, 20, 23, 26, 28, 35, 35, 33, 32, 31, 31, 31, 29, 31, 33, 39, 41, 42, 44]  # mil M€
deuda = [round(p * d / 100) for p, d in zip(PIB, DEUDA_PIB)]
deficit = [round(-d * p / 100, 1) for d, p in zip(DEFICIT_PIB, PIB)]  # mil M€ (positivo = déficit)
aumento = [{"anio": a, "primario": round(deficit[i] - INTERESES[i], 1), "intereses": INTERESES[i], "total": deficit[i]} for i, a in enumerate(A)]  # deuda nueva = déficit
presup["deuda"] = {
    "serie": [{"anio": a, "deuda_pib": DEUDA_PIB[i], "deficit_pib": DEFICIT_PIB[i], "deuda_meur": deuda[i] * 1000, "intereses_meur": INTERESES[i] * 1000, "intereses_pct_ingresos": round(INTERESES[i] / (0.4 * PIB[i]) * 100, 1)} for i, a in enumerate(A)],
    "aumento": aumento,
    "flujo": {"anio": 2026, "financiacion": [{"concepto": "Ingresos", "pct": 94.1}, {"concepto": "Deuda nueva (déficit)", "pct": 5.9}],
              "gasto": [{"politica": "Pensiones", "pct": 27.0}, {"politica": "Sanidad", "pct": 14.0}, {"politica": "Educación", "pct": 10.0}, {"politica": "Servicios sociales y empleo", "pct": 11.0},
                        {"politica": "Infraestructuras y transporte", "pct": 7.0}, {"politica": "Seguridad y justicia", "pct": 6.0}, {"politica": "Intereses de la deuda", "pct": 5.5}, {"politica": "Otros", "pct": 19.5}]},
    "por_administracion": [{"admin": "Estado", "pct_pib": 71.5}, {"admin": "Comunidades autónomas", "pct_pib": 22.0}, {"admin": "Seguridad Social", "pct_pib": 5.2}, {"admin": "Corporaciones locales", "pct_pib": 1.8}],
    "tenedores": [{"tenedor": "No residentes", "pct": 38}, {"tenedor": "Eurosistema (Banco de España y BCE)", "pct": 22}, {"tenedor": "Fondos, seguros y otros residentes", "pct": 18}, {"tenedor": "Bancos residentes", "pct": 14}, {"tenedor": "Hogares y empresas", "pct": 8}],
    "uso_gasto": [{"uso": "Prestaciones y transferencias", "pct": 58.0}, {"uso": "Personal y gasto de funcionamiento", "pct": 26.0}, {"uso": "Inversión pública", "pct": 5.5}, {"uso": "Intereses de la deuda", "pct": 5.5}, {"uso": "Otros", "pct": 5.0}]}
presup["kpis"] = [{"etiqueta": "Deuda pública", "valor": "100,5 % del PIB", "nota": "≈ 1.880 mil M€ · muestra"}, {"etiqueta": "Déficit (AAPP)", "valor": "−2,5 % del PIB", "nota": "≈ 47 mil M€ · muestra"},
                  {"etiqueta": "Intereses de la deuda", "valor": "44.000 M€", "nota": "5,9 % de los ingresos · muestra"}, {"etiqueta": "Gasto del Estado (PGE)", "valor": "590.000 M€", "nota": "2026 · muestra"},
                  {"etiqueta": "Ingresos del Estado (PGE)", "valor": "570.000 M€", "nota": "2026 · muestra"}]
presup["actual"] = [x if x["politica"] != "Intereses de la deuda" else {"politica": x["politica"], "meur": 44000} for x in presup["actual"]]
presup["por_politica"]["series"] = [s if s["politica"] != "Intereses de la deuda" else {"politica": s["politica"], "valores": [38, 32, 31, 39, 44]} for s in presup["por_politica"]["series"]]
# Territorios: deuda por comunidad (muestra)
DEUDA_REG = {"Comunitat Valenciana": 41, "Cataluña": 31, "Castilla-La Mancha": 34, "Illes Balears": 24, "Región de Murcia": 33, "Cantabria": 22, "Aragón": 21, "Andalucía": 21, "Principado de Asturias": 19,
             "Castilla y León": 17, "Galicia": 14, "Extremadura": 22, "Comunidad de Madrid": 13, "Canarias": 15, "La Rioja": 17, "Navarra": 12, "País Vasco": 11, "Ceuta": 5, "Melilla": 6}
for t in terr:
    pib_c = POB[t["ccaa"]] * 24000 * IDX[t["ccaa"]] / 1000  # M€ (muestra)
    t["deuda_pct_pib"] = DEUDA_REG[t["ccaa"]]
    t["deuda_meur"] = round(pib_c * DEUDA_REG[t["ccaa"]] / 100)
    t["deuda_pc"] = round(t["deuda_meur"] * 1000 / POB[t["ccaa"]])
# Pensiones: de dónde sale el dinero y el Fondo de reserva (muestra)
pensiones["financiacion"] = {"anios": AY, "cotizaciones": [100, 101, 102, 105, 110, 115, 120, 126, 125, 138, 150, 160, 168, 176, 184],
                             "transferencias": [3, 5, 8, 11, 16, 16, 12, 14, 35, 28, 30, 32, 34, 36, 38], "fondo_reserva": [63, 53, 40, 32, 15, 8, 8, 2, 2, 2.1, 2.1, 2.1, 2.7, 3.3, 3.8]}
# Inicio: deuda y déficit a largo plazo (muestra)
inicio["deuda_pib"] = DEUDA_PIB
inicio["deficit_pib"] = DEFICIT_PIB
inicio["kpis"] = [{"etiqueta": "Deuda pública", "valor": "100,5 % del PIB", "nota": "Muestra"}, {"etiqueta": "Déficit público", "valor": "−2,5 % del PIB", "nota": "Muestra"},
                  {"etiqueta": "Intereses de la deuda", "valor": "44.000 M€", "nota": "5,9 % de los ingresos · muestra"}]

guardar("muestra.json", {"aviso": "DATOS DE MUESTRA: ilustrativos, no reales", "gobiernos": gobiernos, "inicio": inicio, "pensiones": pensiones, "sindicatos": sind, "presupuestos": presup, "ayudas": ayudas,
                         "territorios": {"total_ingresos_meur": tot_i, "total_gasto_meur": tot_g, "ccaa": terr}})

# ------------------------------------------------------------------ Sedes (empresas y fortunas): empresas.json + patrimonios.json reales (sedes sin verificar del todo)
COORD = {"L'Hospitalet de Llobregat": (41.3596, 2.0997), "Abadiño": (43.1527, -2.6086), "Alcobendas": (40.5475, -3.6420), "Alicante": (38.3452, -0.4810),
         "Almussafes": (39.2933, -0.4125), "Arteixo": (43.3048, -8.5105), "Betanzos": (43.2800, -8.2150), "Bilbao": (43.2630, -2.9350), "Burgos": (42.3439, -3.6969),
         "Elorrio": (43.1333, -2.5333), "Las Rozas de Madrid": (40.4929, -3.8738), "Leganés": (40.3272, -3.7635), "Madrid": (40.4168, -3.7038), "Majadahonda": (40.4735, -3.8718),
         "Martorell": (41.4742, 1.9303), "Montcada i Reixac": (41.4833, 2.1867), "Málaga": (36.7213, -4.4214), "Sant Cugat del Vallès": (41.4722, 2.0867), "Santander": (43.4623, -3.8100),
         "Silla": (39.3631, -0.4128), "Tavernes Blanques": (39.5008, -0.3592), "Valencia": (39.4699, -0.3763)}
emp = json.loads((RAIZ / "brujula/data/empresas.json").read_text(encoding="utf8"))["empresas"]
pat = json.loads((RAIZ / "brujula/data/patrimonios.json").read_text(encoding="utf8"))["ranking"]
por_tick = {e["ticker"]: e for e in emp if e.get("ticker")}
sedes = {}
for e in emp:
    m = e.get("sede_municipio")
    if m not in COORD:
        continue
    s = sedes.setdefault(m, {"municipio": m, "ccaa": e.get("sede_ccaa"), "lat": COORD[m][0], "lon": COORD[m][1], "empresas": [], "fortunas": []})
    s["empresas"].append({"nombre": e["nombre"], "slug": e["slug"], "facturacion_meur": e["facturacion_meur"], "sector": e.get("sector_grupo"), "empleados": e.get("empleados")})
for p in pat:
    e = por_tick.get(p["participaciones"][0].get("ticker"))
    m = e.get("sede_municipio") if e else None
    if m in COORD:
        sedes[m]["fortunas"].append({"nombre": p["nombre"], "slug": p["slug"], "total_meur": p["total_meur"], "via": e["nombre"]})
lista = sorted(sedes.values(), key=lambda s: -sum(x["facturacion_meur"] for x in s["empresas"]))
guardar("sedes.json", {"aviso": "Sedes tomadas de empresas.json y patrimonios.json; algunas no están verificadas en un documento. La sede de una fortuna es la de su principal participación (aproximación de maqueta).",
                       "sedes": lista})
print(f"geojson {len(feats)} provincias · territorios {len(terr)} · sedes {len(lista)} municipios · fortunas ubicadas {sum(len(s['fortunas']) for s in lista)}/{len(pat)}")
