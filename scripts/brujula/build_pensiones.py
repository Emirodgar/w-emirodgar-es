#!/usr/bin/env python3
"""Brújula: pensiones contributivas de la Seguridad Social → brujula/data/pensiones.json.

Se descargan solos:
  - INSS, avance mensual: número, importe y pensión media por clase (diciembre de cada año desde 2016 y últimos meses)
  - INSS, libro «Evolución mensual de las pensiones»: comunidades, sexo, régimen, pensionistas y edad de jubilación
  - Eurostat: gasto en pensiones (spr_exp_pens), cuentas de la Seguridad Social (gov_10a_main, S1314) y tasa de
    dependencia observada (demo_pjanind) y proyectada (proj_25ndbi)
Los afiliados salen de brujula/data/trabajadores.json (Tesorería General), que actualiza su propio script.
MANUAL recoge datos anuales publicados en PDF o en decretos; se revisan a mano y cada uno lleva su enlace.

Antes de escribir comprueba que las sumas cuadran con los totales oficiales. El JSON solo se escribe si cambia algún dato.
Uso (raíz del repo): python3 scripts/brujula/build_pensiones.py [--cache CARPETA]
"""
import html
import io
import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import openpyxl

from build_energia import EURO, euro
from build_sumergida import PAIS
from build_trabajadores import CCAA, RAIZ, TGSS, bajar, exige, gobiernos

OUT = RAIZ / "brujula/data/pensiones.json"
EST = TGSS + "/wps/portal/wss/internet/EstadisticasPresupuestosEstudios/Estadisticas/EST23/"
AVANCE, LIBRO = EST + "ee1edbd1-84be-4848-91b1-f2e3e840dffe", EST + "e558ff85-1ef3-4c85-b609-8ffb8567c923"
CLASES = ["Incapacidad permanente", "Jubilación", "Viudedad", "Orfandad", "Favor de familiares"]
MES = {m: i for i, m in enumerate("Ene Feb Mar Abr May Jun Jul Ago Sep Oct Nov Dic".split(), 1)}
NOMBRE = {"Asturias (Principado de)": "Asturias", "Balears (Illes)": "Baleares", "Castilla - La Mancha": "Castilla-La Mancha", "Madrid (Com. de)": "Comunidad de Madrid",
          "Murcia (Región de)": "Región de Murcia", "Navarra (Com. Foral de)": "Navarra", "Rioja (La)": "La Rioja"}
MANUAL = {
    "revisado": "2026-12-26",
    # Informe a las Cortes Generales 2025, «Evolución del FRSS»: valor a 31 de diciembre, a precio de adquisición (M€)
    "fondo": {"desde": 2000, "meur": [604, 2433, 6169, 12025, 19330, 27185, 35879, 45716, 57223, 60022, 64375, 66815, 63008, 53744, 41634, 32481, 15020, 8095, 5043, 2153, 2138, 2138, 2141, 5578, 9377, 14070],
              "url": "https://www.seg-social.es/descarga/es/15072026"},
    # Revalorización general de las contributivas: notas del avance del INSS (2019-2026), RD 46/2021 y RDL de 15-12-2026
    "revalorizacion": {"serie": [[2019, 1.6], [2020, 0.9], [2021, 0.9], [2022, 2.5], [2023, 8.5], [2024, 3.8], [2025, 2.8], [2026, 2.7], [2027, 3.5]],
                       "url": "https://www.lamoncloa.gob.es/serviciosdeprensa/notasprensa/inclusion/paginas/2026/171226-revalorizacion-pensiones.aspx"},
    # Gasto público bruto en pensiones, % del PIB: Comisión Europea (Ageing Report 2024, ficha de España, tabla 10) y AIReF (29-5-2026)
    "proyeccion": {"comision": [[2022, 13.1], [2030, 14.3], [2040, 16.2], [2050, 17.3], [2060, 16.9], [2070, 16.7]], "airef": [[2025, 13.0], [2050, 16.4]],
                   "url_comision": "https://economy-finance.ec.europa.eu/document/download/392994f2-c025-4066-bea8-f65cf4bcd411_en?filename=2024-ageing-report-country-fiche-Spain.pdf",
                   "url_airef": "https://www.airef.es/wp-content/uploads/2026/05/Pensiones/AIReF.-Estudio-de-evaluacion-de-la-regla-de-gasto-de-pensiones.pdf"},
}


def excel(baja, pagina, patron, nombre):
    s = baja(pagina, nombre + ".html").decode("utf8", "replace")
    m = re.search(r'href="([^"]*/(20\d{4})_' + patron + r'\.xlsx[^"]*)"', s)
    exige(m, f"no encuentro el Excel «{patron}» en la web de la Seguridad Social")
    url = html.unescape(m[1])
    return f"{m[2][:4]}-{m[2][4:]}", openpyxl.load_workbook(io.BytesIO(baja(url if url.startswith("http") else TGSS + url, f"{nombre}_{m[2]}.xlsx")), data_only=True)


def filas(libro, hoja):
    exige(hoja in libro.sheetnames, f"falta la hoja «{hoja}»")
    return [[c for c in f if c is not None and str(c).strip()] for f in libro[hoja].iter_rows(values_only=True)]


def avance(libro):
    """{'num'|'imp'|'med': {'2016-12': [cinco clases, total]}}: diciembre de cada año y todos los meses de los dos últimos."""
    r = {}
    for k, hoja in (("num", "Nº Pens. Clases"), ("imp", "Importe €"), ("med", "P. Media €")):
        d, y = {}, None
        for f in filas(libro, hoja):
            if f and "variación" in str(f[0]):
                break
            f = [int(x) if re.fullmatch(r"20\d\d", str(x).strip()) else x for x in f]
            if f and isinstance(f[0], int) and 2000 < f[0] < 2100:
                y = f.pop(0)
            if len(f) == 7 and str(f[0]).strip() in MES:
                d[f"{y}-{MES[f[0].strip()]:02}"] = f[1:]
            elif len(f) == 6 and y and all(isinstance(x, (int, float)) for x in f):
                d[f"{y}-12"] = f
        exige(len(d) >= 21, f"faltan meses en «{hoja}»")
        r[k] = d
    exige(r["num"].keys() == r["imp"].keys() == r["med"].keys(), "las tablas del avance no cubren los mismos meses")
    for m in r["num"]:
        n, i, p = r["num"][m], r["imp"][m], r["med"][m]
        exige(sum(n[:5]) == n[5] and abs(sum(i[:5]) - i[5]) < 1 and abs(i[5] * 1000 / n[5] - p[5]) < .02, f"{m}: las clases de pensión no suman el total")
    return r


def detalle(libro, afil):
    def bloque(hoja, titulo):
        f = filas(libro, hoja)
        i = next((i for i, x in enumerate(f) if titulo in x), None)
        exige(i is not None, f"falta «{titulo}» en «{hoja}»")
        return f[i:]
    # comunidades
    f = filas(libro, "CA_Total sistema")
    total = next(x for x in f if x and x[0] == "Total sistema")
    cc = {NOMBRE.get(x[0], x[0]): x for x in f if x and NOMBRE.get(x[0], x[0]) in CCAA and len(x) > 15}
    exige(set(cc) == set(CCAA) and sum(x[1] for x in cc.values()) == total[1] and abs(sum(x[2] for x in cc.values()) - total[2]) < 1, "las comunidades no suman el total de pensiones")
    # n: pensiones; imp: M€ al mes; med y jub: € al mes; afi: afiliados por pensión
    ccaa = [{"n": c, "num": cc[c][1], "imp": round(cc[c][2] / 1e6, 1), "med": round(cc[c][3], 2), "jub": round(cc[c][9], 2), "afi": round(afil[c] / cc[c][1], 2)} for c in CCAA]
    # jubilación por sexo y régimen
    f, sexo = bloque("Régimen_clase_sexo", "JUBILACIÓN"), []
    for o, d in (("Total sistema", "Todas"), ("General", "Régimen General"), ("Trabajadores autónomos", "Autónomos")):
        x = next(x for x in f if x and x[0] == o)
        sexo.append([d, round(x[2], 2), round(x[4], 2), round(x[6], 2)])
        exige(min(x[4], x[6]) <= x[2] <= max(x[4], x[6]), "la pensión media por sexo no cuadra")
    # pensionistas
    f = filas(libro, "Resumen de datos")
    uno = lambda t, desde=0: next(x for x in f[desde:] if x and str(x[0]).strip() == t)
    i = next(i for i, x in enumerate(f) if x and str(x[0]).startswith("Pensionistas con mínimos"))
    pers, mini, media = uno("Número de pensionistas"), uno("Número", i), uno("Importe medio mensual")
    exige(pers[2] + pers[3] <= pers[1] < total[1] and uno("Número de pensiones")[1] == total[1], "no cuadra el número de pensionistas")
    # edad de jubilación: altas de cada año
    f = filas(libro, "EVO_acumula_altas_jub_edad")
    anios = [int(m[1]) for x in f for c in x for m in [re.match(r"Año (20\d\d)", str(c).strip())] if m]
    par = lambda t: next(x for x in f if x and str(x[0]).startswith(t))[1:]
    t, antes, edad = par("Total Altas")[::2], par("< 65")[::2], [x for x in par("Edad media") if isinstance(x, (int, float))]
    exige(len(anios) == len(t) == len(antes) == len(edad) == 5 and all(60 < e < 70 for e in edad), "ha cambiado la tabla de edad de jubilación")
    return {"ccaa": ccaa, "jubilacion_sexo": sexo, "pensionistas": {"total": pers[1], "minimos": mini[1], "media": round(media[1], 2)},
            "edad": {"campos": ["año", "edad media", "% antes de los 65", "altas"], "serie": [[a, round(e, 2), round(b / n * 100, 1), n] for a, e, b, n in zip(anios, edad, antes, t)]}}


def eurostat(baja):
    pide = lambda t, q, n: list(euro(baja(EURO.format(t, q), n + ".json")))
    g = {(c["geo"], int(c["time"])): v for c, v in pide("spr_exp_pens", "unit=PC_GDP&spdepb=TOTAL&spdepm=TOTAL&sinceTimePeriod=2005", "gasto")}
    u = max(a for p, a in g if p == "ES")
    P = {**PAIS, "LU": "Luxemburgo"}
    exige(len(P) == 27 and all((p, u) in g for p in P) and date.today().year - u <= 4, "faltan países en el gasto en pensiones de Eurostat")
    c = {}
    for k, v in pide("gov_10a_main", "geo=ES&unit=MIO_EUR&sector=S1314&na_item=D61REC&na_item=D7REC&na_item=TR&na_item=TE&na_item=B9&sinceTimePeriod=2005", "cuentas"):
        c.setdefault(int(k["time"]), {})[k["na_item"]] = v
    exige(all(len(x) == 5 and abs(x["TR"] - x["TE"] - x["B9"]) < 2 and x["D61REC"] + x["D7REC"] <= x["TR"] for x in c.values()), "las cuentas de la Seguridad Social no cuadran")
    dep = {}
    for t, q, n in (("demo_pjanind", "indic_de=OLDDEP1&geo=ES&geo=EU27_2020&sinceTimePeriod=2005", "dep"), ("proj_25ndbi", "projection=BSL&indic_de=OLDDEP1&geo=ES&geo=EU27_2020", "depp")):
        for k, v in pide(t, q, n):
            dep.setdefault(int(k["time"]), {}).setdefault(k["geo"], v)  # lo observado manda sobre la proyección
        if n == "dep":
            obs = max(a for a in dep if "ES" in dep[a])
    return {"gasto": {"campos": ["año", "España", "UE"], "serie": [[a, g[("ES", a)], g.get(("EU27_2020", a))] for a in range(2005, u + 1)], "paises": sorted(([n, g[(p, u)]] for p, n in P.items()), key=lambda x: -x[1])},
            "cuentas": {"campos": ["año", "cotizaciones", "transferencias de otras administraciones", "otros ingresos", "gasto total", "saldo"],
                        "serie": [[a, *(round(x) for x in (v["D61REC"], v["D7REC"], v["TR"] - v["D61REC"] - v["D7REC"], v["TE"], v["B9"]))] for a, v in sorted(c.items())]},
            "dependencia": {"observado": obs, "campos": ["año", "España", "UE"], "serie": [[a, dep[a].get("ES"), dep[a].get("EU27_2020")] for a in sorted(dep) if a <= 2070 and a % 5 == 0]}}


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    baja = lambda url, nombre: bajar(url, nombre, cache)
    M = MANUAL
    tra = json.loads((RAIZ / "brujula/data/trabajadores.json").read_text(encoding="utf8"))["afiliacion"]
    afi = {x[0]: x[1] for x in tra["serie"]}
    mes, lib = excel(baja, AVANCE, r"Avance\+mensual", "avance")
    A = avance(lib)
    ult = max(A["num"])
    exige(ult == mes, "el avance no llega al mes de su nombre")
    mdet, lib = excel(baja, LIBRO, r"LIBRO[^\"/]*", "libro")
    det = detalle(lib, {x["n"]: x["t"] for x in tra["ccaa"]})
    exige(mdet not in A["num"] or sum(x["num"] for x in det["ccaa"]) == A["num"][mdet][5], "el libro y el avance no coinciden")
    meses = sorted(A["num"])
    anual = [m for m in meses if m.endswith("-12")] + ([ult] if not ult.endswith("-12") else [])
    exige(len(M["fondo"]["meur"]) == 26, "la serie del Fondo de Reserva debe ir de 2000 a 2025")
    ratio = [[m, afi[m], A["num"][m][5], round(afi[m] / A["num"][m][5], 3)] for m in anual if m in afi]
    if ratio[-1][0] != ult:  # la afiliación sale unos días después que las pensiones
        m = max(m for m in meses if m in afi)
        if m > ratio[-1][0]:
            ratio.append([m, afi[m], A["num"][m][5], round(afi[m] / A["num"][m][5], 3)])
    hace1 = f"{int(ult[:4]) - 1}{ult[4:]}"
    datos = json.loads(json.dumps({
        "fecha": ult, "fecha_detalle": mdet, "revisado": M["revisado"], "clases": CLASES,
        "anual": {"campos": ["mes", "pensiones", "nómina M€", "pensión media", "pensión media de jubilación"], "serie": [[m, A["num"][m][5], round(A["imp"][m][5] / 1000, 1), round(A["med"][m][5], 2), round(A["med"][m][1], 2)] for m in anual]},
        "ultimo": {k: A[k][ult] for k in A}, "hace1": {k: A[k][hace1] for k in A}, "ratio": {"campos": ["mes", "afiliados", "pensiones", "afiliados por pensión"], "serie": ratio}, "afiliacion_ccaa": tra["fecha"],
        **det, **eurostat(baja), "fondo": {**M["fondo"], "campos": ["año", "M€"], "serie": [[M["fondo"]["desde"] + i, v] for i, v in enumerate(M["fondo"]["meur"])]}, "revalorizacion": M["revalorizacion"], "proyeccion": M["proyeccion"],
        "gobiernos": gobiernos()}))
    for k in ("desde", "meur"):
        datos["fondo"].pop(k)
    if OUT.exists():
        previo = json.loads(OUT.read_text(encoding="utf8"))
        previo.pop("generado", None)
        if previo == datos:
            print("Sin cambios.")
            return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(ult, datos["anual"]["serie"][-1], datos["ratio"]["serie"][-1], datos["gasto"]["serie"][-1], datos["cuentas"]["serie"][-1])


if __name__ == "__main__":
    main()
