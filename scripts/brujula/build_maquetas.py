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
guardar("muestra.json", {"aviso": "DATOS DE MUESTRA: ilustrativos, no reales", "pensiones": pensiones, "sindicatos": sind, "presupuestos": presup, "ayudas": ayudas,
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
