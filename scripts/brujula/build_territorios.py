#!/usr/bin/env python3
"""Brújula: cuentas, deuda, financiación y riqueza de cada comunidad autónoma → brujula/data/territorios.json.

Fuentes:
  - Intervención General de la Administración del Estado (IGAE): ingresos, gasto y saldo de cada comunidad, un Excel por año
  - Banco de España: deuda de cada comunidad, por trimestres (be1309 en miles de euros y be1310 en % del PIB)
  - Ministerio de Hacienda: liquidación del sistema de financiación de las 15 comunidades de régimen común, un Excel por año
  - Eurostat: PIB (nama_10r_2gdp), cuentas de los hogares (nama_10r_2hhinc) y población (demo_r_d2jan) de cada comunidad

No hay balanza fiscal: Hacienda dejó de publicar las cuentas territorializadas completas en la de 2014.
Antes de escribir comprueba que las comunidades suman los totales, que los saldos cuadran y que ninguna serie esté abandonada.
El JSON solo se escribe si cambia algún dato. Necesita openpyxl.
Uso (raíz del repo): python3 scripts/brujula/build_territorios.py [--cache CARPETA]
"""
import csv
import html
import io
import json
import re
import sys
import urllib.parse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import openpyxl

from build_energia import EURO, euro
from build_trabajadores import RAIZ, bajar, exige
from build_vivienda import fresco

OUT = RAIZ / "brujula/data/territorios.json"
IGAE = "https://www.igae.pap.hacienda.gob.es"
P_IGAE = IGAE + "/sitios/igae/es-ES/Contabilidad/ContabilidadNacional/Publicaciones/Paginas/ianofinancierasCA.aspx"
HAC = "https://www.hacienda.gob.es"
P_HAC = HAC + "/es-ES/CDI/Paginas/SistemasFinanciacionDeuda/InformacionCCAAs/Informes%20financiacion%20comunidades%20autonomas2.aspx"
BDE = "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/{}.csv"
# nombre: (NUTS de Eurostat, palabra que la identifica en las tablas)
CCAA = {"Andalucía": ("ES61", "andaluc"), "Aragón": ("ES24", "arag"), "Asturias": ("ES12", "asturias"), "Baleares": ("ES53", "balear"), "Canarias": ("ES70", "canarias"), "Cantabria": ("ES13", "cantabria"),
        "Castilla-La Mancha": ("ES42", "mancha"), "Castilla y León": ("ES41", "le[oó]n"), "Cataluña": ("ES51", "catalu"), "Comunitat Valenciana": ("ES52", "valencia"), "Extremadura": ("ES43", "extremadura"),
        "Galicia": ("ES11", "galicia"), "La Rioja": ("ES23", "rioja"), "Comunidad de Madrid": ("ES30", "madrid"), "Región de Murcia": ("ES62", "murcia"), "Navarra": ("ES22", "navarra"), "País Vasco": ("ES21", "vasco")}
FORALES = ("Navarra", "País Vasco")
MES = {m: i for i, m in enumerate("ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split(), 1)}
INGRESOS = ["Impuestos", "Transferencias de otras administraciones", "Otros ingresos"]
GASTOS = ["Personal", "Compras y servicios", "Conciertos y recetas", "Inversión", "Transferencias a otras administraciones", "Intereses", "Otros gastos"]


def quien(t):
    """Comunidad a la que se refiere un rótulo, o None."""
    r = [n for n, (_, p) in CCAA.items() if re.search(p, str(t), re.I)]
    exige(len(r) < 2, f"rótulo ambiguo: {t}")
    return r[0] if r else None


def hojas(b):
    w = openpyxl.load_workbook(io.BytesIO(b), data_only=True, read_only=True)
    return {s.title.strip(): [list(r) for r in s.iter_rows(values_only=True)] for s in w.worksheets}


def cuentas(b, a):
    """{comunidad: [ingresos, gasto, saldo, PIB, [ingresos por tipo], [gasto por tipo]]} en millones de euros."""
    h = hojas(b)
    exige({"Tabla1a", "Tabla1b"} <= set(h), f"la IGAE ha cambiado las hojas de {a}")
    R = h["Tabla1a"]
    exige(any(str(r[0]).startswith(f"Año {a}") and "Millones de euros" in str(r[0]) for r in R[:5]), f"el Excel de la IGAE no es el de {a}")
    cab = next(r for r in R if "CONCEPTOS" in r)
    cols = {quien(c): i for i, c in enumerate(cab) if quien(c)}
    tot = next(i for i, c in enumerate(cab) if "Total" in str(c))
    exige(len(cols) == 17, f"faltan comunidades en las cuentas de {a}")
    corte = next(i for i, r in enumerate(R) if "EMPLEOS NO FINANCIEROS" in str(r[1]))
    filas = [{}, {}]
    for i, r in enumerate(R[:next(i for i, r in enumerate(R) if str(r[0]).strip() == "B.9") + 1]):
        filas[i >= corte][str(r[0]).strip() if r[0] else str(r[1]).strip()] = r
    I, G = filas
    ing, gas, sal = next(r for r in R if str(r[1]).strip() == "RECURSOS NO FINANCIEROS"), R[corte], G["B.9"]
    pib = next(r for r in h["Tabla1b"] if any(str(c).strip().startswith("PIB") for c in r[:2]))
    v = lambda r, c: float(r[c] or 0)
    dana = next((r for r in R if "DANA" in str(r[1])), defaultdict(int))  # partida extraordinaria que la IGAE detalla desde 2024
    d = {}
    for n, c in [*cols.items(), ("Total", tot)]:
        i = [sum(v(r, c) for k, r in I.items() if re.match(r"D\.(2|5|91)", k)), v(I["D.73"], c) + v(I["D.9_S.13"], c)]
        g = [v(G["D.1"], c), v(G["P.2"], c), v(G["D.632"], c), v(G["P.51g"], c), v(G["D.73"], c) + v(G["D.9_S.13"], c), v(G["D.41"], c)]
        i.append(v(ing, c) - sum(i))
        g.append(v(gas, c) - sum(g))
        exige(abs(v(ing, c) - v(gas, c) - v(sal, c)) <= 3, f"el saldo de {n} en {a} no cuadra")
        exige(min(i[-1], g[-1]) >= -3, f"las partidas de {n} en {a} superan el total")
        d[n] = [round(v(ing, c)), round(v(gas, c)), round(v(sal, c)), round(float(pib[c])) if isinstance(pib[c], (int, float)) else None, [round(x) for x in i], [round(x) for x in g], round(v(dana, c)) or None]
    dif = [sum(x[k] for n, x in d.items() if n != "Total") - d["Total"][k] for k in range(3)]
    # El total descuenta lo que unas comunidades pagan a otras: resta lo mismo en ingresos que en gasto
    exige(abs(dif[2]) <= 30 and abs(dif[0] - dif[1]) <= 30 and -30 <= dif[0] <= d["Total"][0] * .005, f"las comunidades no suman el total de {a}: {dif}")
    exige(all(d[n][3] for n in CCAA), f"falta el PIB de alguna comunidad en {a}")
    return d


def deuda(b_eur, b_pib):
    """{comunidad: [[AAAATn, millones, % del PIB]]}: el cuarto trimestre de cada año y el último publicado."""
    T = []
    for b in (b_eur, b_pib):
        r = list(csv.reader(io.StringIO(b.decode("cp1252"))))
        desc = next(x for x in r if x[0].startswith("DESCRIPCIÓN DE LA SERIE"))
        cols = {("Total" if i == 1 else quien(c)): i for i, c in enumerate(desc) if i}
        exige(set(cols) == {*CCAA, "Total"}, "el Banco de España ha cambiado las columnas de la deuda")
        T.append({f"{x[0][4:8]}T{MES[x[0][:3]] // 3}": {n: float(x[i]) for n, i in cols.items() if x[i] not in ("_", "")} for x in r if re.fullmatch(r"[A-Z]{3} \d{4}", x[0])})
    E, P = T
    ult = max(k for k in P if "Total" in P[k])
    fresco(ult, "la deuda autonómica", 9)
    ks = [k for k in sorted(P) if k >= "2005" and (k.endswith("T4") or k == ult)]
    exige([k[:4] for k in ks if k.endswith("T4")] == [str(a) for a in range(2005, 2005 + len([k for k in ks if k.endswith("T4")]))], "faltan años de deuda")
    for k in ks:
        exige(abs(sum(E[k][n] for n in CCAA) - E[k]["Total"]) < 5000, f"las comunidades no suman la deuda de {k}")
    return {n: [[k, round(E[k][n] / 1000), P[k][n]] for k in ks] for n in ("Total", *CCAA)}


def financiacion(b, a):
    """{comunidad: [tributos, garantía, suficiencia, competitividad, cooperación]} en millones de euros."""
    h = hojas(b)
    def tabla(ini, n_min):
        s = [v for k, v in h.items() if re.match(ini, k)]
        exige(len(s) == 1, f"no se encuentra la hoja {ini} de {a}")
        t = {}
        for r in s[0]:
            celdas = [c for c in r if c is not None and str(c).strip()]
            if celdas and isinstance(celdas[0], str) and (q := quien(celdas[0]) or ("Total" if re.match(r"Total( CC\.?AA\.?)?\s*$", celdas[0].strip()) else None)) and q not in t:
                x = [float(c) if isinstance(c, (int, float)) else 0. for c in celdas[1:]]
                if len(x) >= n_min:
                    t[q] = x
        exige(set(t) == {*CCAA, "Total"} - set(FORALES), f"faltan comunidades en la hoja {ini} de {a}: {sorted(t)}")
        return t
    trib, gar, suf, fin = tabla(r"1\.9\.3\.4", 3), tabla(r"1\.9\.4", 6), tabla(r"1\.10(\.2)? Fondo|1\.10\. Fondo", 4), tabla(r"3\. Liq", 6)
    d = {}
    for n in trib:
        t, g, s, f = trib[n], gar[n], suf[n], fin[n][:9]  # algún año trae una columna auxiliar de más
        exige(abs((t[0] + t[1]) * .75 - t[2]) < 5, f"los tributos de {n} en {a} no cuadran")
        exige(abs(g[1] - g[2] - g[3]) < 5 and abs(g[3] - g[4] - g[5]) < 5, f"la garantía de {n} en {a} no cuadra")
        exige(abs(s[-3] - s[-2] - s[-1]) < 5, f"la suficiencia de {n} en {a} no cuadra")
        exige(abs(f[-4] + f[-3] + f[-2] - f[-1]) < 5 and abs(f[-4] - sum(f[:-4])) < 5, f"la liquidación de {n} en {a} no cuadra: {f}")
        d[n] = [x / 1000 for x in (t[0] + t[1], g[3], s[-3], f[-3], f[-2])]
    for k in range(5):
        exige(abs(sum(x[k] for n, x in d.items() if n != "Total") - d["Total"][k]) < .1, f"las comunidades no suman la financiación de {a} (columna {k})")
    return {n: [round(v, 1) for v in x] for n, x in d.items()}


def regional(d):
    """Eurostat → {año: {NUTS: valor}}"""
    t = defaultdict(dict)
    for c, v in d:
        t[int(c["time"])][c["geo"]] = v
    return t


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    baja = lambda url, nombre: bajar(url, nombre, cache)
    G = "&".join("geo=" + g for g in ("ES", *(x[0] for x in CCAA.values())))
    hh = lambda k, dr: f"unit=MIO_EUR&na_item={k}&direct={dr}&{G}&sinceTimePeriod=2015"
    Q = {"pib": ("nama_10r_2gdp", f"unit=EUR_HAB&{G}&sinceTimePeriod=2010"), "ue": ("nama_10r_2gdp", f"unit=EUR_HAB_EU27_2020&{G}&sinceTimePeriod=2010"), "pob": ("demo_r_d2jan", f"sex=T&age=TOTAL&{G}&sinceTimePeriod=2012"),
         "renta": ("nama_10r_2hhinc", f"unit=EUR_HAB&na_item=B6N&direct=BAL&{G}&sinceTimePeriod=2015"), "imp": ("nama_10r_2hhinc", hh("D5", "PAID")), "cot": ("nama_10r_2hhinc", hh("D61", "PAID")),
         "pre": ("nama_10r_2hhinc", hh("D62", "RECV")), "esp": ("nama_10r_2hhinc", hh("D63", "RECV"))}
    with ThreadPoolExecutor(6) as ex:
        f_ig, f_hac = ex.submit(baja, P_IGAE, "igae.html"), ex.submit(baja, P_HAC, "hacienda.html")
        f_eu = {k: ex.submit(lambda t, p, k: regional(euro(baja(EURO.format(t, p), f"te_{k}.json"))), *v, k) for k, v in Q.items()}
        f_de = [ex.submit(baja, BDE.format(n), n + ".csv") for n in ("be1309", "be1310")]
        u_ig = {int(m[1]): IGAE + m[0] for m in re.finditer(r"/sitios/[^\"']+/A_CCAA_Det_(\d{4})\.xlsx", f_ig.result().decode("utf8", "replace"))}
        u_hac = {}
        for u in re.findall(r'href="([^"]*cuadros[^"]*\.xlsx)"', html.unescape(f_hac.result().decode("utf8", "replace")), re.I):
            a = int(re.search(r"(20\d\d)[^/]*$", u)[1])
            if a not in u_hac or "accesible" in u_hac[a]:
                u_hac[a] = u
        exige(u_ig and u_hac, "no se encuentran los Excel de la IGAE o de Hacienda")
        f_cu = {a: ex.submit(lambda a: cuentas(baja(u_ig[a], f"igae_{a}.xlsx"), a), a) for a in sorted(u_ig) if a >= 2012}
        f_fi = {a: ex.submit(lambda a: financiacion(baja(HAC + urllib.parse.quote(urllib.parse.unquote(u_hac[a])), f"hac_{a}.xlsx"), a), a) for a in sorted(u_hac) if a >= 2015}
        cu, fi, E = ({k: f.result() for k, f in x.items()} for x in (f_cu, f_fi, f_eu))
        de = deuda(*(f.result() for f in f_de))
    for que, d, meses in (("las cuentas autonómicas", cu, 24), ("la financiación autonómica", fi, 36)):
        exige(sorted(d) == list(range(min(d), max(d) + 1)), f"faltan años en {que}")
        fresco(f"{max(d)}-12", que, meses)

    ult = {k: max(a for a in t if len(t[a]) == 18) for k, t in E.items()}  # último año con España y las 17
    for k, a in ult.items():
        fresco(f"{a}-12", f"Eurostat ({k})", 40)
    exige(len({ult[k] for k in ("imp", "cot", "pre", "esp")}) == 1, "las cuentas de los hogares no son todas del mismo año")
    ah = ult["imp"]
    for k in ("imp", "cot", "pre", "esp"):
        s = sum(E[k][ah][x[0]] for x in CCAA.values())
        exige(.99 < s / E[k][ah]["ES"] <= 1.0001, f"las comunidades no suman el total de los hogares ({k})")  # el resto son Ceuta, Melilla y el extranjero
    au, af = max(cu), max(fi)
    ap = {a: a if a in E["pob"] and len(E["pob"][a]) == 18 else ult["pob"] for a in (au, af, ah)}
    exige(max(abs(a - b) for a, b in ap.items()) <= 1, "la población se ha quedado atrás")

    def ficha(n):
        g = "ES" if n == "Total" else CCAA[n][0]
        pob = lambda a: E["pob"][ap[a]][g]
        return {"n": "Total de comunidades" if n == "Total" else n, "poblacion": round(E["pob"][ult["pob"]][g]), "pib_hab": E["pib"][ult["pib"]][g], "pib_ue": E["ue"][ult["ue"]][g], "renta_hab": E["renta"][ult["renta"]][g],
                "cuentas": [[a, *cu[a][n][:4]] for a in sorted(cu)], "ingresos": cu[au][n][4], "gastos": cu[au][n][5], "dana": cu[au][n][6], "gasto_hab": round(cu[au][n][1] * 1e6 / pob(au)),
                "deuda": de[n], "deuda_hab": round(de[n][-1][1] * 1e6 / E["pob"][ult["pob"]][g]),
                "financiacion": None if n in FORALES else [[a, *fi[a][n]] for a in sorted(fi)], "fondos_hab": None if n in FORALES or n == "Total" else round(sum(fi[af][n][1:]) * 1e6 / pob(af)),
                "hogares": [round(E[k][ah][g] * 1e6 / pob(ah)) for k in ("imp", "cot", "pre", "esp")]}
    datos = {"anios": {"cuentas": au, "deuda": de["Total"][-1][0], "financiacion": af, "hogares": ah, "poblacion": ult["pob"], "pib": ult["pib"], "renta": ult["renta"]},
             "campos": {"cuentas": ["año", "ingresos M€", "gasto M€", "saldo M€", "PIB M€"], "ingresos": INGRESOS, "gastos": GASTOS, "deuda": ["trimestre", "M€", "% del PIB"],
                        "financiacion": ["año", "tributos", "fondo de garantía", "fondo de suficiencia", "fondo de competitividad", "fondo de cooperación"], "hogares": ["impuestos", "cotizaciones", "prestaciones en dinero", "sanidad, educación y otros servicios"]},
             "total": ficha("Total"), "ccaa": [ficha(n) for n in CCAA]}
    datos = json.loads(json.dumps(datos))
    previo = json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {}
    previo.pop("generado", None)
    if previo == datos:
        print("Sin cambios.")
        return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(datos["anios"])
    for c in [datos["total"], *datos["ccaa"]]:
        print(c["n"], c["poblacion"], c["pib_hab"], c["pib_ue"], c["renta_hab"], c["cuentas"][-1], c["ingresos"], c["gastos"], c["gasto_hab"], c["deuda"][-1], c["deuda_hab"], c["financiacion"] and c["financiacion"][-1], c["fondos_hab"], c["hogares"])


if __name__ == "__main__":
    main()
