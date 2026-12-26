#!/usr/bin/env python3
"""Brújula: Presupuestos Generales del Estado, déficit y deuda pública → brujula/data/presupuestos.json.

  - BOE: artículo 2 de cada ley de presupuestos (gasto consolidado por políticas). Una ley ya leída no se vuelve a
    descargar: se conserva del JSON anterior. Al aprobarse unos presupuestos nuevos hay que añadir su referencia a LEYES;
    mientras no esté, el año figura como prorrogado (artículo 134.4 de la Constitución).
  - Eurostat: deuda trimestral (gov_10q_ggdebt) y deuda por países (gov_10dd_edpt1)
  - gasto-publico-espana/data.json (scripts/gasto_publico, se actualiza cada mes): cuentas de las administraciones, gasto
    por función, deuda por administración y por tenedor (Eurostat) y ejecución del presupuesto del Estado (IGAE)

Antes de escribir comprueba que las sumas cuadran con los totales oficiales. El JSON solo se escribe si cambia algún dato.
Uso (raíz del repo): python3 scripts/brujula/build_presupuestos.py [--cache CARPETA]
"""
import html
import json
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from build_energia import EURO, euro
from build_sumergida import PAIS
from build_trabajadores import MESES, RAIZ, bajar, exige, gobiernos

OUT = RAIZ / "brujula/data/presupuestos.json"
BOE = "https://www.boe.es/buscar/doc.php?id="
LEYES = {2008: "BOE-A-2007-22295", 2009: "BOE-A-2008-20744", 2010: "BOE-A-2009-20765", 2011: "BOE-A-2010-19703", 2012: "BOE-A-2012-8745", 2013: "BOE-A-2012-15651", 2014: "BOE-A-2013-13616",
         2015: "BOE-A-2014-13612", 2016: "BOE-A-2015-11644", 2017: "BOE-A-2017-7387", 2018: "BOE-A-2018-9268", 2021: "BOE-A-2020-17339", 2022: "BOE-A-2021-21653", 2023: "BOE-A-2022-22128"}
# grupo → comienzo del nombre de las políticas del BOE que lo forman
GRUPOS = {"Pensiones": ["Pensiones"], "Transferencias a otras administraciones": ["Transferencias a otras"], "Intereses y gastos de la deuda": ["Deuda"], "Paro y empleo": ["Desempleo", "Fomento del empleo"],
          "Otras ayudas y servicios sociales": ["Otras prestaciones", "Servicios sociales", "Acceso ", "Gestión y administración"], "Defensa, seguridad, justicia y exterior": ["Justicia", "Defensa", "Seguridad ciudadana", "Política exterior"],
          "Sanidad, educación y cultura": ["Sanidad", "Educación", "Cultura"],
          "Economía e infraestructuras": ["Agricultura", "Industria", "Comercio", "Subvenci", "Infraestructuras", "Investigación", "Otras actuaciones"],
          "Administración general": ["Alta dirección", "Órganos constitucionales", "Servicios de carácter general", "Administración financiera"]}
NUM = r"\d{1,3}(?:\.\d{3})*,\d{2}"


def ley(anio, ref, baja):
    s = baja(BOE + ref, f"{ref}.html").decode("utf8", "replace")
    tit = html.unescape(re.search(r"<title>(.*?)</title>", s, re.S)[1]).strip()
    m = re.search(r"(Ley \d+/\d{4}), de (\d+) de (\w+), de Presupuestos Generales del Estado para el año (\d{4})", tit)
    exige(m and int(m[4]) == anio, f"{ref} no es la ley de presupuestos de {anio}: {tit[:120]}")
    t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html.unescape(s)))
    num = lambda x: float(x.replace(".", "").replace(",", ".")) / 1000
    i = re.search(r"Justicia\.? " + NUM, t)
    exige(i, f"{anio}: no encuentro la tabla de políticas de gasto")
    total = re.findall(r"por importe de (" + NUM + r") (?:miles de )?euros", t[max(0, i.start() - 2500):i.start()])
    exige(total, f"{anio}: no encuentro el importe total")
    tabla = t[i.start():t.index(" Dos. ", i.start())]
    pol = [[re.sub(r"^[\s.]*(?:\d+\s+)?|[\s.]+$", "", n), num(v)] for n, v in re.findall(r"([^\d]*(?:\d{1,2} )?[^\d]+?)\s(" + NUM + ")", tabla)]
    pol = [x for x in pol if not x[0].lower().startswith("total")]
    exige(24 <= len(pol) <= 28 and abs(sum(x[1] for x in pol) - num(total[-1])) < .5, f"{anio}: las {len(pol)} políticas suman {sum(x[1] for x in pol):.1f} y la ley dice {num(total[-1]):.1f}")
    return {"anio": anio, "ley": m[1], "ref": ref, "fecha": f"{m[1][-4:]}-{MESES.index(m[3]) + 1:02}-{int(m[2]):02}", "total": round(num(total[-1]), 1), "politicas": [[n, round(v, 1)] for n, v in pol]}


def grupos(l):
    r = dict.fromkeys(GRUPOS, 0)
    for n, v in l["politicas"]:
        g = [k for k, ini in GRUPOS.items() if n.startswith(tuple(ini))]
        exige(len(g) == 1, f"{l['anio']}: no sé en qué grupo va «{n}»")
        r[g[0]] += v
    return [round(v) for v in r.values()]


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    baja = lambda url, nombre: bajar(url, nombre, cache)
    previo = json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {}
    previo.pop("generado", None)
    ya = {l["ref"]: l for l in previo.get("leyes", [])}
    leyes = [ya.get(r) or ley(a, r, baja) for a, r in sorted(LEYES.items())]
    por = {l["anio"]: l for l in leyes}
    vigencia, ult = [], None  # qué presupuesto rige cada año
    for a in range(leyes[0]["anio"], date.today().year + 1):
        l = por.get(a)
        vigencia.append([a, a if l else ult, None if not l else l["fecha"] if l["fecha"] >= f"{a}-01-01" else ""])
        ult = a if l else ult

    G = json.loads((RAIZ / "gasto-publico-espana/data.json").read_text(encoding="utf8"))
    A, D, pib = G["agregados"]["S13"], G["deuda"], G["macro"]["pib_mio"]
    anios = sorted(a for a in A["TE"] if int(a) >= 2004 and a in D["deuda_mio"])
    cuentas = [[int(a), A["TR"][a], A["TE"][a], A["B9"][a], A["D41PAY"][a], D["deuda_mio"][a], D["deuda_pib"][a], D["deficit_pib"][a]] for a in anios]
    exige(all(abs(x[1] - x[2] - x[3]) < 3 and abs(x[5] / pib[str(x[0])] * 100 - x[6]) < .3 for x in cuentas), "ingresos, gastos y saldo no cuadran")
    u = anios[-1]
    C = G["cofog"]["S13"]
    f = max(C["TOTAL"])
    fun = [[n, C[k][f]] for k, n in G["nombres"]["funciones"].items() if k not in ("GF01", "GF10")]
    fun += [["Pensiones de jubilación y supervivencia", C["GF1002"][f] + C["GF1003"][f]], ["Resto de la protección social", C["GF10"][f] - C["GF1002"][f] - C["GF1003"][f]],
            ["Intereses de la deuda", C["GF0107"][f]], ["Resto de los servicios generales", C["GF01"][f] - C["GF0107"][f]]]
    exige(abs(sum(x[1] for x in fun) - C["TOTAL"][f]) < 5, "las funciones no suman el gasto total")
    AD = {"S1311": "Administración central", "S1312": "Comunidades autónomas", "S1313": "Ayuntamientos y diputaciones", "S1314": "Seguridad Social"}
    TE = {"S2": "Extranjero", "S121": "Banco de España", "S122_S123": "Bancos residentes", "S124-S129": "Fondos, aseguradoras y otros", "S11_S14_S15": "Empresas y hogares"}
    ten = [[n, D["tenedores"][k][u]] for k, n in TE.items()]
    exige(abs(sum(x[1] for x in ten) - D["deuda_mio"][u]) < 10, "los tenedores no suman la deuda")

    # ejecución del presupuesto del Estado, sin la sección 06 (Deuda Pública: amortizaciones e intereses)
    ejec = []
    for a, e in sorted(G["espana"]["estado"].items()):
        t = {k: round(sum(s[k] or 0 for n, s in e["secciones"].items() if n != "06")) for k in ("ini", "def", "orn")}
        exige(t["ini"] > 5e4 and t["orn"] <= t["def"] * 1.001, f"{a}: la ejecución del Estado no es verosímil")
        ejec.append([int(a), e["mes"], t["ini"], t["def"], t["orn"], bool(e["provisional"])])

    q = {}
    for c, v in euro(baja(EURO.format("gov_10q_ggdebt", "geo=ES&sector=S13&na_item=GD&unit=MIO_EUR&unit=PC_GDP&sinceTimePeriod=2019-Q1"), "trim.json")):
        q.setdefault(c["time"], {})[c["unit"]] = v
    trim = [[t, round(v["MIO_EUR"]), v["PC_GDP"]] for t, v in sorted(q.items()) if len(v) == 2]
    exige(trim and trim[-1][0] >= f"{date.today().year - 1}-Q1", "la deuda trimestral se ha quedado antigua")
    P = {**PAIS, "LU": "Luxemburgo"}
    p = {(c["geo"], c["time"]): v for c, v in euro(baja(EURO.format("gov_10dd_edpt1", "unit=PC_GDP&sector=S13&na_item=GD&sinceTimePeriod=2023"), "paises.json"))}
    y = max(t for g, t in p if g == "ES")
    exige(all((g, y) in p for g in P) and ("EU27_2020", y) in p, "faltan países en la deuda europea")

    datos = json.loads(json.dumps({
        "leyes": leyes, "vigencia": {"campos": ["año", "presupuesto que rige", "fecha si se aprobó con el año empezado"], "serie": vigencia},
        "grupos": {"nombres": list(GRUPOS), "serie": [[l["anio"], *grupos(l)] for l in leyes]},
        "ejecucion": {"campos": ["año", "hasta el mes", "crédito inicial", "crédito final", "gastado", "provisional"], "serie": ejec, "url": G["espana"]["estado"][str(ejec[-1][0])]["fuente"]},
        "cuentas": {"campos": ["año", "ingresos", "gastos", "saldo", "intereses", "deuda", "deuda % PIB", "saldo % PIB"], "serie": cuentas}, "pib": pib[u],
        "funciones": {"anio": int(f), "total": C["TOTAL"][f], "datos": sorted(fun, key=lambda x: -x[1])},
        "administraciones": {"anio": int(u), "datos": [[n, D["por_admin"][k][u]] for k, n in AD.items()]}, "tenedores": {"anio": int(u), "datos": ten},
        "trimestre": {"campos": ["trimestre", "M€", "% PIB"], "serie": trim}, "paises": {"anio": int(y), "ue": p[("EU27_2020", y)], "datos": sorted(([n, p[(g, y)]] for g, n in P.items()), key=lambda x: -x[1])},
        "gobiernos": gobiernos()}))
    if previo == datos:
        print("Sin cambios.")
        return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print([(l["anio"], l["fecha"], l["total"], len(l["politicas"])) for l in leyes], vigencia, ejec[-2:], cuentas[-1], trim[-1], datos["funciones"], sep="\n")


if __name__ == "__main__":
    main()
