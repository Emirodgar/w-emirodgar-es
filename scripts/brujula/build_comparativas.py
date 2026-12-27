#!/usr/bin/env python3
"""Brújula: España frente a los 27 países de la Unión Europea y frente al G7 → brujula/data/comparativas.json.

Cada indicador sale de una sola fuente para todos los países, así que las cifras son comparables entre sí:
  - Unión Europea: Eurostat (las tablas están en IND)
  - G7: Banco Mundial (PIB por habitante y por trabajador, crecimiento, I+D y esperanza de vida), FMI (deuda, saldo público e inflación)
    y OCDE (paro mensual y salario medio)

El FMI mezcla en la misma tabla datos y previsiones: solo se usan años cerrados y, hasta mayo, tampoco el que acaba de terminar.
Antes de escribir comprueba que están los 27 países, que no faltan años y que las fuentes coinciden entre sí en los datos de España.
El JSON solo se escribe si cambia algún dato.
Uso (raíz del repo): python3 scripts/brujula/build_comparativas.py [--cache CARPETA]
"""
import csv
import io
import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

from build_educacion import estados
from build_energia import EURO, euro
from build_trabajadores import RAIZ, bajar, exige, gobiernos
from build_vivienda import fresco

OUT = RAIZ / "brujula/data/comparativas.json"
UE = "EU27_2020"
PAISES = {"DE": "Alemania", "AT": "Austria", "BE": "Bélgica", "BG": "Bulgaria", "CY": "Chipre", "HR": "Croacia", "DK": "Dinamarca", "SK": "Eslovaquia", "SI": "Eslovenia", "ES": "España", "EE": "Estonia", "FI": "Finlandia",
          "FR": "Francia", "EL": "Grecia", "HU": "Hungría", "IE": "Irlanda", "IT": "Italia", "LV": "Letonia", "LT": "Lituania", "LU": "Luxemburgo", "MT": "Malta", "NL": "Países Bajos", "PL": "Polonia", "PT": "Portugal",
          "CZ": "República Checa", "RO": "Rumanía", "SE": "Suecia"}
VECINOS = ["ES", "DE", "FR", "IT", "PT", "PL"]
# id, nombre, unidad, decimales, qué es mejor (1 más, -1 menos, 0 depende), tabla, filtros, primer año, margen verosímil, explicación
IND = [
    ("pib", "PIB por habitante", "UE = 100", 0, 1, "nama_10_pc", "na_item=B1GQ&unit=PC_EU27_2020_HAB_MPPS_CP", 1995, (25, 350), "Lo que produce cada país por habitante, descontada la diferencia de precios entre países. En Irlanda y Luxemburgo lo inflan las multinacionales y los trabajadores que viven al otro lado de la frontera."),
    ("consumo", "Consumo por habitante", "UE = 100", 0, 1, "prc_ppp_ind_1", "indic_ppp=VI_PPS_EU27_2020_HAB&ppp_cat18=A01", 1995, (20, 200), "Lo que consumen de verdad los hogares, incluidas la sanidad y la educación públicas, descontada la diferencia de precios. Mide mejor que el PIB cómo se vive."),
    ("productividad", "Productividad por hora", "UE = 100", 0, 1, "nama_10_lp_ulc", "na_item=NLPR_HW&unit=PC_EU27_2020_MPPS_CP", 1995, (15, 350), "PIB por cada hora trabajada, descontada la diferencia de precios entre países."),
    ("crecimiento", "Crecimiento del PIB", "%", 1, 1, "nama_10_gdp", "na_item=B1GQ&unit=CLV_PCH_PRE", 2000, (-20, 30), "Cuánto ha crecido la economía en un año, descontada la inflación."),
    ("precios", "Nivel de precios", "UE = 100", 0, 0, "prc_ppp_ind_1", "indic_ppp=PLI_EU27_2020&ppp_cat18=A01", 1995, (10, 200), "Lo que cuesta en cada país la misma cesta de bienes y servicios de los hogares."),
    ("inflacion", "Inflación", "%", 1, -1, "prc_hicp_ainr", "coicop18=TOTAL&unit=RCH_A_AVG", 2001, (-3, 50), "Subida media de los precios en el año, con el índice armonizado (IPCA)."),
    ("paro", "Tasa de paro", "%", 1, -1, "une_rt_a", "age=Y15-74&sex=T&unit=PC_ACT", 2009, (1, 30), "Personas de 15 a 74 años sin trabajo que lo buscan, sobre las que trabajan o buscan trabajo. Media del año."),
    ("empleo", "Tasa de empleo", "%", 1, 1, "lfsi_emp_a", "indic_em=EMP_LFS&age=Y20-64&sex=T&unit=PC_POP", 2009, (45, 90), "Personas de 20 a 64 años que trabajan, sobre toda la población de esa edad."),
    ("temporales", "Empleo temporal", "%", 1, -1, "lfsi_pt_a", "wstatus=EMP_TEMP&age=Y20-64&sex=T&unit=PC_EMP", 2009, (0, 30), "Personas de 20 a 64 años con contrato temporal, sobre todas las que trabajan. Los fijos discontinuos cuentan como indefinidos."),
    ("deuda", "Deuda pública", "% del PIB", 1, -1, "gov_10dd_edpt1", "na_item=GD&sector=S13&unit=PC_GDP", 2006, (3, 220), "Deuda de todas las administraciones a cierre de año."),
    ("saldo", "Déficit (−) o superávit", "% del PIB", 1, 1, "gov_10dd_edpt1", "na_item=B9&sector=S13&unit=PC_GDP", 2006, (-35, 10), "Ingresos menos gastos de todas las administraciones. En negativo, déficit."),
    ("impuestos", "Impuestos y cotizaciones", "% del PIB", 1, 0, "gov_10a_taxag", "na_item=D2_D5_D91_D61_M_D995&sector=S13_S212&unit=PC_GDP", 2006, (18, 55), "Todo lo que se recauda en impuestos y cotizaciones sociales. Es la presión fiscal de la economía, no lo que paga cada persona."),
    ("educacion", "Gasto público en educación", "% del PIB", 1, 0, "gov_10a_exp", "na_item=TE&sector=S13&cofog99=GF09&unit=PC_GDP", 2006, (2, 9), "Gasto de todas las administraciones. No incluye lo que pagan las familias."),
    ("id", "Inversión en I+D", "% del PIB", 2, 1, "rd_e_gerdtot", "sectperf=TOTAL&unit=PC_GDP", 2006, (.2, 5), "Gasto en investigación y desarrollo de empresas, universidades y administraciones."),
    ("abandono", "Abandono escolar", "%", 1, -1, "edat_lfse_14", "age=Y18-24&wstatus=POP&sex=T", 2006, (1, 45), "Jóvenes de 18 a 24 años que tienen como mucho la ESO y no siguen formándose."),
    ("pobreza", "Riesgo de pobreza o exclusión", "%", 1, -1, "ilc_peps01n", "sex=T&age=TOTAL&unit=PC", 2015, (8, 50), "Personas con ingresos bajos para su país, con carencias materiales graves o en hogares donde casi nadie trabaja (tasa AROPE)."),
    ("vida", "Esperanza de vida", "años", 1, 1, "demo_mlexpec", "sex=T&age=Y_LT1", 2006, (68, 88), "Años que viviría de media quien nace hoy si la mortalidad no cambiara."),
    ("renovables", "Energía renovable", "%", 1, 0, "nrg_ind_ren", "nrg_bal=REN&unit=PC", 2006, (0, 75), "Parte renovable de toda la energía que se consume: electricidad, transporte y calefacción."),
]
MESES = {"paro": ("une_rt_m", "s_adj=SA&age=TOTAL&sex=T&unit=PC_ACT"), "inflacion": ("prc_hicp_minr", "coicop18=TOTAL&unit=RCH_A")}
G7 = {"ESP": "España", "DEU": "Alemania", "CAN": "Canadá", "USA": "Estados Unidos", "FRA": "Francia", "ITA": "Italia", "JPN": "Japón", "GBR": "Reino Unido"}
BM = {"pib": "NY.GDP.PCAP.PP.KD", "trabajador": "SL.GDP.PCAP.EM.KD", "crecimiento": "NY.GDP.MKTP.KD.ZG", "id": "GB.XPD.RSDV.GD.ZS", "vida": "SP.DYN.LE00.IN"}
FMI = {"deuda": "GGXWDG_NGDP", "saldo": "GGXCNL_NGDP", "inflacion": "PCPIPCH"}
PIB_BM = "https://api.worldbank.org/v2/country/" + ";".join([*G7, "EUU"]) + "/indicator/{}?format=json&per_page=2000&date=1995:{}"
PIB_FMI = "https://www.imf.org/external/datamapper/api/v1/{}"
OCDE = "https://sdmx.oecd.org/public/rest/data/{}&format=csvfile"
SALARIO = OCDE.format("OECD.ELS.SAE,DSD_EARNINGS@AV_AN_WAGE,1.0/" + "+".join(G7) + "..USD_PPP..Q...?startPeriod=1995")
PARO = "OECD.SDD.TPS,DSD_LFS@DF_IALFS_UNE_M,1.0/" + "+".join([*G7, "G7"]) + "..PT_LF_SUB._Z.Y._T.Y_GE15..M?startPeriod={}-01"
# id, nombre, unidad, decimales, qué es mejor, fuente
IND_G7 = [("pib", "PIB por habitante", "$", 0, 1, "Banco Mundial"), ("trabajador", "PIB por trabajador", "$", 0, 1, "Banco Mundial"), ("salario", "Salario medio anual", "$", 0, 1, "OCDE"), ("crecimiento", "Crecimiento del PIB", "%", 1, 1, "Banco Mundial"),
          ("paro", "Tasa de paro", "%", 1, -1, "OCDE"), ("inflacion", "Inflación", "%", 1, -1, "FMI"), ("deuda", "Deuda pública", "% del PIB", 1, -1, "FMI"), ("saldo", "Déficit (−) o superávit", "% del PIB", 1, 1, "FMI"),
          ("id", "Inversión en I+D", "% del PIB", 2, 1, "Banco Mundial"), ("vida", "Esperanza de vida", "años", 1, 1, "Banco Mundial")]


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    hoy = date.today()
    urls = {f"ue_{i[0]}": EURO.format(i[5], f"{i[6]}&sinceTimePeriod={i[7]}") for i in IND}
    urls.update({f"mes_{k}": EURO.format(t, f"{f}&sinceTimePeriod={hoy.year - 1}-01") for k, (t, f) in MESES.items()})
    urls["ue_eur"] = EURO.format("nama_10_pc", "na_item=B1GQ&unit=CP_EUR_HAB&geo=ES&geo=" + UE + "&sinceTimePeriod=1995")
    urls.update({f"bm_{k}": PIB_BM.format(c, hoy.year) for k, c in BM.items()})
    urls.update({f"fmi_{k}": PIB_FMI.format(c) for k, c in FMI.items()})
    urls.update(ocde_salario=SALARIO, ocde_paro=OCDE.format(PARO.format(hoy.year - 1)))
    with ThreadPoolExecutor(4) as ex:
        crudo = dict(zip(urls, ex.map(lambda k: bajar(urls[k], f"cmp_{k}.txt", cache), urls)))

    def tabla(k, t=int):
        """{periodo: {país: valor}}; falla si la consulta devuelve más de una serie por país."""
        r = defaultdict(dict)
        for c, v in euro(crudo[k]):
            exige(c["geo"] not in r[t(c["time"])], f"{k}: Eurostat devuelve varias series por país")
            r[t(c["time"])][c["geo"]] = v
        return r
    puesto = lambda f: 1 + sum(v > f["ES"] for g, v in f.items() if g in PAISES)
    completo = lambda f: {*PAISES, UE} <= set(f)

    # ---- Los 27 ----
    T, indicadores = {}, []
    for i, nombre, unidad, dec, mejor, tab, _, a0, (lo, hi), que in IND:
        t = T[i] = tabla("ue_" + i)
        anios = [a for a in sorted(t) if completo(t[a])]
        exige(anios, f"{nombre}: ningún año tiene los 27 países")
        u = anios[-1]
        fresco(f"{u}-12", nombre, 30)
        exige(sorted(a for a in t if "ES" in t[a] and a <= u) == list(range(a0, u + 1)), f"{nombre}: faltan años de España")
        exige(all(lo <= v <= hi for g, v in t[u].items() if g in PAISES), f"{nombre}: hay valores inverosímiles en {u}")
        vs = [t[u][g] for g in PAISES]
        exige(min(vs) <= t[u][UE] <= max(vs), f"{nombre}: la media europea queda fuera del rango de los países")
        antes = u - 10 if u - 10 in anios else None
        rup = sorted(a for g, a in estados(crudo["ue_" + i])["b"] if g == "ES" and a0 < a <= u)
        indicadores.append({"id": i, "nombre": nombre, "unidad": unidad, "dec": dec, "mejor": mejor, "que": que, "tabla": tab, "anio": u, "puesto": puesto(t[u]),
                            "antes": antes and [antes, t[antes]["ES"], t[antes][UE], puesto(t[antes])], "rupturas": rup,
                            "ranking": sorted(([n, t[u][g]] for g, n in PAISES.items()), key=lambda x: (-x[1], x[0])), "serie": [[a, t[a]["ES"], t[a].get(UE)] for a in range(a0, u + 1)]})
    exige(all(t[UE] == 100 for i in ("pib", "consumo", "productividad", "precios") for t in T[i].values()), "un índice con base UE = 100 no la cumple")

    # Último mes con España, la UE y casi todos los países
    mensual = {}
    for k in MESES:
        t = tabla("mes_" + k, str)
        m = max(x for x in t if {"ES", UE} <= set(t[x]) and sum(g in t[x] for g in PAISES) >= 25)
        fresco(m, f"el dato mensual de {k}", 5)
        mensual[k] = {"mes": m, "espana": t[m]["ES"], "ue": t[m][UE], "puesto": puesto(t[m]), "paises": sum(g in t[m] for g in PAISES)}
    eur = tabla("ue_eur")
    a = max(x for x in eur if {"ES", UE} <= set(eur[x]))
    euros = [[x, eur[x]["ES"], eur[x][UE]] for x in sorted(eur) if x <= a]
    exige(a == indicadores[0]["anio"], "el PIB por habitante en euros y el índice no son del mismo año")
    convergencia = {"campos": ["año", *(PAISES[g] for g in VECINOS)], "serie": [[x, *(T["pib"][x][g] for g in VECINOS)] for x in sorted(T["pib"]) if x <= a]}

    # ---- G7 ----
    S = {}
    for k, c in BM.items():
        d = json.loads(crudo["bm_" + k])
        exige(len(d) == 2 and d[1] and d[0]["pages"] == 1, f"el Banco Mundial no devuelve {c}")
        S[k] = defaultdict(dict)
        for x in d[1]:
            if x["value"] is not None:
                S[k][int(x["date"])][x["countryiso3code"].replace("EUU", "UE")] = x["value"]
        if k in ("pib", "trabajador"):
            exige("2021" in d[1][0]["indicator"]["value"] and "PPP" in d[1][0]["indicator"]["value"], f"el Banco Mundial ha cambiado el año base de {c}: hay que corregir los textos")
    cerrado = hoy.year - (1 if hoy.month >= 5 else 2)
    for k, c in FMI.items():
        S[k] = defaultdict(dict)
        for g, s in json.loads(crudo["fmi_" + k])["values"][c].items():
            g = {"EU": "UE", "MAE": "G7"}.get(g, g)
            if g in G7 or g in ("UE", "G7"):
                for y, v in s.items():
                    if 1995 <= int(y) <= cerrado:
                        S[k][int(y)][g] = v
    base_salario = set()
    for k in ("salario", "paro"):
        S[k] = defaultdict(dict)
        for x in csv.DictReader(io.StringIO(crudo["ocde_" + k].decode("utf-8-sig"))):
            p = x["TIME_PERIOD"] if k == "paro" else int(x["TIME_PERIOD"])
            exige(x["REF_AREA"] not in S[k][p], f"la OCDE devuelve varias series de {k} por país")
            S[k][p][x["REF_AREA"]] = float(x["OBS_VALUE"])
            base_salario.add(x["BASE_PER"]) if k == "salario" else None
    exige(len(base_salario) == 1, "el salario medio de la OCDE mezcla años base")

    g7 = []
    for i, nombre, unidad, dec, mejor, fuente in IND_G7:
        t = S[i]
        ps = [p for p in sorted(t) if set(G7) <= set(t[p])]
        exige(ps, f"G7, {nombre}: ningún periodo tiene todos los países")
        u = ps[-1]
        fresco(u if i == "paro" else f"{u}-12", f"G7, {nombre}", 7 if i == "paro" else 42 if i == "id" else 30)
        g7.append({"id": i, "nombre": nombre, "unidad": unidad, "dec": dec, "mejor": mejor, "fuente": fuente, "periodo": str(u), "puesto": 1 + sum(t[u][g] > t[u]["ESP"] for g in G7), "datos": {n: round(t[u][g], 2) for g, n in G7.items()},
                   "ue": round(t[u]["UE"], 2) if "UE" in t[u] else None, "g7": round(t[u]["G7"], 2) if "G7" in t[u] else None})
    series = {}
    for i in ("pib", "salario", "deuda"):
        ps = [p for p in sorted(S[i]) if set(G7) <= set(S[i][p])]
        exige(ps == list(range(ps[0], ps[-1] + 1)) and len(ps) > 20, f"G7: faltan años en la serie de {i}")
        series[i] = [[p, *(round(S[i][p][g], 1) for g in G7)] for p in ps]

    # Las fuentes deben coincidir en España
    def cuadra(que, uno, otro, margen):
        c = set(uno) & set(otro)
        exige(c, f"{que}: las dos fuentes no comparten ningún periodo")
        p = max(c)
        exige(abs(uno[p] - otro[p]) <= margen, f"{que}: las fuentes no coinciden en {p} ({uno[p]} y {otro[p]})")
    esp = lambda t, g: {p: f[g] for p, f in t.items() if g in f}
    cuadra("deuda, Eurostat y FMI", esp(T["deuda"], "ES"), esp(S["deuda"], "ESP"), 1.5)
    cuadra("saldo público, Eurostat y FMI", esp(T["saldo"], "ES"), esp(S["saldo"], "ESP"), .5)
    cuadra("crecimiento, Eurostat y Banco Mundial", esp(T["crecimiento"], "ES"), esp(S["crecimiento"], "ESP"), .5)
    cuadra("esperanza de vida, Eurostat y Banco Mundial", esp(T["vida"], "ES"), esp(S["vida"], "ESP"), .4)
    cuadra("I+D, Eurostat y Banco Mundial", esp(T["id"], "ES"), esp(S["id"], "ESP"), .1)
    cuadra("paro mensual, Eurostat y OCDE", esp(tabla("mes_paro", str), "ES"), esp(S["paro"], "ESP"), .3)

    datos = {"indicadores": indicadores, "mensual": mensual, "euros": {"campos": ["año", "España", "UE"], "serie": euros}, "convergencia": convergencia,
             "g7": {"paises": list(G7.values()), "base_salario": base_salario.pop(), "indicadores": g7, "series": series}, "gobiernos": gobiernos()}
    datos = json.loads(json.dumps(datos))
    previo = json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {}
    previo.pop("generado", None)
    if previo == datos:
        print("Sin cambios.")
        return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    for x in indicadores:
        print(f"{x['nombre']:32}{x['anio']} España {x['serie'][-1][1]:>7} UE {x['serie'][-1][2]:>7}  {x['puesto']:>2}.º  hace 10: {x['antes']}  cortes {x['rupturas']}  {x['ranking'][0]} … {x['ranking'][-1]}")
    print(mensual, euros[-1], sep="\n")
    for x in g7:
        print(x["id"], x["periodo"], x["puesto"], x["datos"], x["ue"], x["g7"])


if __name__ == "__main__":
    main()
