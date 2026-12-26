#!/usr/bin/env python3
"""Brújula: economía sumergida, fraude y trabajo no declarado → brujula/data/economia-sumergida.json.

Nadie mide la economía sumergida: se estima, y cada método da una cifra. El panel enseña las estimaciones con su autor
y, aparte, lo que sí se cuenta (lo que recauda Hacienda y lo que aflora la Inspección de Trabajo).

Se descargan solos:
  - Comisión Europea, VAT gap: brecha de cumplimiento del IVA (Excel con las tablas de la última edición)
  - Agencia Tributaria, memoria anual, cuadro 16: resultados de la lucha contra el fraude y euros por cada euro gastado
  - Eurostat nama_10_gdp: PIB, para pasar el porcentaje oficial a euros
Los datos de MANUAL salen de informes anuales en PDF y se revisan a mano; cada uno lleva su enlace.

El JSON solo se escribe si cambia algún dato.
Uso (raíz del repo): python3 scripts/brujula/build_sumergida.py [--cache CARPETA]
"""
import html
import io
import json
import re
import sys
import urllib.error
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path

import openpyxl

from build_energia import EURO, euro
from build_trabajadores import CCAA, UA, bajar, exige, gobiernos

OUT = Path(__file__).resolve().parents[2] / "brujula/data/economia-sumergida.json"
IVA = "https://taxation-customs.ec.europa.eu/taxation/vat/fight-against-vat-fraud/vat-gap_en"
AEAT = "https://sede.agenciatributaria.gob.es/Sede/informacion-institucional/memorias/memoria-{}/anexo-cuadros-graficos/cuadro-n-16-indice-eficiencia.html"
PAIS = {"BE": "Bélgica", "BG": "Bulgaria", "CZ": "Chequia", "DK": "Dinamarca", "DE": "Alemania", "EE": "Estonia", "IE": "Irlanda", "EL": "Grecia", "ES": "España", "FR": "Francia", "HR": "Croacia",
        "IT": "Italia", "CY": "Chipre", "LV": "Letonia", "LT": "Lituania", "HU": "Hungría", "MT": "Malta", "NL": "Países Bajos", "AT": "Austria", "PL": "Polonia", "PT": "Portugal", "RO": "Rumanía",
        "SI": "Eslovenia", "SK": "Eslovaquia", "FI": "Finlandia", "SE": "Suecia"}  # sin Luxemburgo: la Comisión avisa de que su cifra no es fiable

COMISION = "https://data.consilium.europa.eu/doc/document/ST-16481-2026-ADD-26/en/pdf"
MANUAL = {
    "revisado": "2026-12-26",
    # Comisión Europea, «Mind the Gap 2026», ficha de España (24-11-2026), apartado 1.3
    "estimaciones": [{"n": "Economía no observada", "quien": "Institutos de estadística (oficial)", "anio": 2022, "es": 5.6, "ue": 7.4},
                     {"n": "Economía sumergida, método monetario", "quien": "EY", "anio": 2023, "es": 7.5, "ue": 7.9},
                     {"n": "Economía sumergida, modelo estadístico", "quien": "Schneider y Asllani, para el Parlamento Europeo", "anio": 2022, "es": 15.8, "ue": 17.6}],
    "no_observada": {"partes": [["Negocios y ventas ocultos", 4.2], ["Actividades ilegales", 0.9], ["Fallos de las estadísticas", 0.4], ["Actividad informal de los hogares", 0.1]],
                     "sectores": [["Hostelería", 24.8], ["Otros servicios", 23.2], ["Construcción", 22.0]], "url": COMISION},
    # Autoridad Laboral Europea, ficha de España 2023 y estudio de 2023: % del trabajo del sector privado; UE, media simple
    "trabajo": {"campos": ["año", "España", "UE"], "serie": [[2013, 8.8, 11.6], [2019, 6.7, 11.1]], "url": "https://www.ela.europa.eu/sites/default/files/2024-02/ES-UDW_factsheet-2023-fin.pdf"},
    # Agencia Tributaria, «Principales resultados 2025»: adelanta el año que la memoria aún no recoge
    "fraude_avance": [2025, 22742.6], "fraude_url": "https://sede.agenciatributaria.gob.es/static_files/Sede/Actualidad/Notas_prensa/2026/Presentacion_Resultados_AEAT_2025.pdf",
    # Inspección de Trabajo, Informe anual 2025: anexo 3.1 y tablas 13 y 14
    "inspeccion": {"aflorado": [[2021, 61279], [2022, 138865], [2023, 100982], [2024, 92689], [2025, 131645]],
                   "falsos_autonomos": [[2018, 18851], [2019, 22383], [2020, 9907], [2021, 9399], [2022, 39044], [2023, 32424], [2024, 7234], [2025, 47143]],
                   "partes": [["Altas en la Seguridad Social", 96194], ["Extranjeros sin permiso de trabajo", 18655], ["Jornadas ampliadas", 16788], ["Trabajadores en ERTE", 8]],
                   "url": "https://oeitss.gob.es/content/dam/oeitss/documentos/2-0-sobre-la-itss/2-3-b-nuestra-actividad/informe-anual-2025/Informe%20anual%202025.pdf"},
    # Universidad de Murcia para el CES de la Región de Murcia; tabla reproducida por Ángel Martínez (% del PIB, 2020 y 2022)
    "ccaa": {"anios": [2020, 2022], "espana": [17.4, 15.8], "url": "https://www.angelmartinez.es/el-mapa-de-la-economia-sumergida-en-espana-por-comunidades-autonomas-y-el-cuadro-con-su-evolucion-entre-los-anos-2000-y-2022/",
             "datos": {"Andalucía": [19.5, 17.9], "Aragón": [16.7, 15.2], "Asturias": [17.3, 15.4], "Baleares": [18.7, 16.1], "Canarias": [20.3, 17.9], "Cantabria": [16.5, 15.2], "Castilla y León": [17.5, 16.0],
                       "Castilla-La Mancha": [18.3, 16.8], "Cataluña": [15.4, 14.4], "Comunitat Valenciana": [17.0, 15.5], "Extremadura": [19.7, 17.8], "Galicia": [17.1, 15.7], "Comunidad de Madrid": [14.5, 13.8],
                       "Región de Murcia": [18.6, 17.4], "Navarra": [16.2, 14.6], "País Vasco": [15.4, 13.9], "La Rioja": [16.7, 15.0]}},
}


def iva(baja):
    pag = baja(IVA, "vat.html").decode("utf8", "replace")
    enl = sorted((int(m[2]), html.unescape(m[1])) for m in re.finditer(r'href="([^"]*VAT-GAP-(\d{4})-tables\.xlsx)"', pag))
    exige(enl, "la página de la Comisión ya no enlaza el Excel de la brecha del IVA")
    ed, url = enl[-1]
    libro = openpyxl.load_workbook(io.BytesIO(baja(url, f"vat{ed}.xlsx")), data_only=True)

    def tabla(titulo):
        h = [s for s in libro if str(s["A1"].value).startswith(titulo)]
        exige(len(h) == 1, f"no encuentro la tabla «{titulo}»")
        f = list(h[0].iter_rows(values_only=True))
        anios = next(r for r in f if sum(isinstance(x, int) and 1990 < x < 2100 for x in r) > 5)
        return f, {a: i for i, a in enumerate(anios) if isinstance(a, int)}
    f, col = tabla("VAT compliance gap – all available estimates")
    marca = next(r for r in f if "Forecast" in r)
    previs = next(a for a, i in col.items() if marca[i] == "Forecast")
    fila = {str(r[0]).strip(): r for r in f if r[0]}
    v = lambda c, a: round(fila[c][col[a]] * 100, 1) if isinstance(fila[c][col[a]], (int, float)) else None
    u = previs - 1
    fm, cm = tabla("VAT compliance gap (EUR million)")
    eur = next(r for r in fm if r[0] == "ES")
    s = [[a, v("ES", a), v("EU (average)*", a), eur[cm[a]]] for a in range(2013, u + 1)]
    exige(all(None not in x for x in s), "faltan años en la brecha del IVA")
    ing, deb = ({r[0]: r for r in tabla(t)[0]}["ES"] for t in ("VAT revenues (EUR million)", "VTTL (EUR million)"))
    ci, cd = (tabla(t)[1] for t in ("VAT revenues (EUR million)", "VTTL (EUR million)"))
    exige(abs(deb[cd[u]] - ing[ci[u]] - s[-1][3]) <= 2 and abs(s[-1][3] / deb[cd[u]] * 100 - s[-1][1]) < .11, "la brecha del IVA no es lo debido menos lo ingresado")
    exige(date.today().year - u <= 4, "la brecha del IVA se ha quedado antigua")
    return {"edicion": ed, "campos": ["año", "España %", "UE %", "España M€"], "serie": s, "prevision": [previs, v("ES", previs), eur[cm[previs]]],
            "paises": sorted(([n, v(c, u)] for c, n in PAIS.items()), key=lambda x: -x[1])}


def fraude(baja):
    for y in range(date.today().year - 1, date.today().year - 4, -1):
        try:
            urllib.request.urlopen(urllib.request.Request(AEAT.format(y), headers=UA), timeout=60).close()
            break
        except urllib.error.HTTPError as e:  # la memoria de ese año aún no ha salido
            exige(e.code == 404, f"la Agencia Tributaria responde {e.code}")
    else:
        exige(False, "no encuentro ninguna memoria reciente de la Agencia Tributaria")
    t = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", baja(AEAT.format(y), f"aeat{y}.html").decode("utf8", "replace"))))
    m = re.search(r"((?:20\d\d ){8,}).{0,5}Resultados \(millones euros\) ([\d., ]+?) Costes .*?Resultados/Costes \(euros\) ([\d., ]+)", t)
    exige(m, "ha cambiado el cuadro 16 de la memoria de la Agencia Tributaria")
    num = lambda x: [float(n.replace(".", "").replace(",", ".")) for n in x.split()]
    a, r, e = [int(x) for x in m[1].split()], num(m[2]), num(m[3])[:len(m[1].split())]
    exige(len(a) == len(r) == len(e) and a[-1] == y and all(8000 < x < 60000 for x in r), "el cuadro 16 no es verosímil")
    s = [[x, round(q), z] for x, q, z in zip(a, r, e)]
    av = MANUAL["fraude_avance"]
    if av[0] > y:
        s.append([av[0], round(av[1]), None])
    return {"campos": ["año", "M€", "euros por cada euro gastado"], "serie": s, "url": AEAT.format(y), "url_avance": MANUAL["fraude_url"]}


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    baja = lambda url, nombre: bajar(url, nombre, cache)
    M = MANUAL
    no, ins, cc = M["no_observada"], M["inspeccion"], M["ccaa"]
    exige(abs(sum(x[1] for x in no["partes"]) - M["estimaciones"][0]["es"]) < .05, "las partes no suman la economía no observada")
    exige(sum(x[1] for x in ins["partes"]) == ins["aflorado"][-1][1], "las partes no suman los empleos aflorados")
    exige(set(cc["datos"]) == set(CCAA) - {"Ceuta", "Melilla"}, "faltan comunidades")
    pib = {c["time"]: v for c, v in euro(baja(EURO.format("nama_10_gdp", "unit=CP_MEUR&na_item=B1GQ&geo=ES&sinceTimePeriod=2015"), "pib.json"))}
    of = M["estimaciones"][0]
    datos = json.loads(json.dumps({
        "revisado": M["revisado"], "estimaciones": M["estimaciones"], "no_observada": {**no, "meur": round(pib[str(of["anio"])] * of["es"] / 100)}, "iva": iva(baja), "fraude": fraude(baja),
        "trabajo": M["trabajo"], "inspeccion": ins,
        "ccaa": {**{k: cc[k] for k in ("anios", "espana", "url")}, "datos": [{"n": c, "v": cc["datos"].get(c, [None, None])} for c in CCAA]}, "gobiernos": gobiernos()}))
    if OUT.exists():
        previo = json.loads(OUT.read_text(encoding="utf8"))
        previo.pop("generado", None)
        if previo == datos:
            print("Sin cambios.")
            return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print("IVA", datos["iva"]["serie"][-1], datos["iva"]["prevision"], "· fraude", datos["fraude"]["serie"][-2:], "· oficial M€", datos["no_observada"]["meur"])


if __name__ == "__main__":
    main()
