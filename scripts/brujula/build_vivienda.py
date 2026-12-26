#!/usr/bin/env python3
"""Brújula: precios, compraventas, hipotecas y alquiler de vivienda → brujula/data/vivienda.json.

Fuentes (todas oficiales):
  - Banco de España, Síntesis de Indicadores 1.5 (mercado inmobiliario): precio tasado por m² del Ministerio de
    Vivienda, años de renta, esfuerzo, viviendas iniciadas, tipo de interés, régimen de tenencia y comparación internacional
  - INE 79563  Índice de Precios de Vivienda (base 2025) · 6150 compraventas · 13896 hipotecas · 59057 precio del alquiler
  - brujula/data/inmigracion.json (habitantes por comunidad, para las compraventas por 1.000 habitantes)

El boletín del Ministerio (apps.fomento.gob.es) responde 503 a este script: por eso el precio por m² sale del Banco
de España, que solo lo da para el total nacional y algunas zonas, no por comunidad autónoma.

Antes de escribir comprueba las sumas, que INE y Banco de España coincidan y que ninguna tabla esté abandonada
(el INE deja congelada la antigua cuando cambia de base). El JSON solo se escribe si cambia algún dato.
Uso (raíz del repo): python3 scripts/brujula/build_vivienda.py [--cache CARPETA]
"""
import csv
import io
import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

from build_inmigracion import CCAA_INE
from build_trabajadores import CCAA, INE, bajar, exige, gobiernos

DATOS = Path(__file__).resolve().parents[2] / "brujula/data"
OUT = DATOS / "vivienda.json"
BDE = "https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/si_1_5.csv"
MES = {m: i for i, m in enumerate("ENE FEB MAR ABR MAY JUN JUL AGO SEP OCT NOV DIC".split(), 1)}
PAISES = {"España": "ZES", "Alemania": "ZDE", "Francia": "ZFR", "Italia": "ZIT", "Países Bajos": "ZNL", "Zona euro": "ZU2"}
BASE = "2015T1"  # origen de la subida acumulada: el arranque de la recuperación de precios


def num(s):
    return float(s.replace(".", "").replace(",", "."))


def filas(b):
    return csv.DictReader(io.StringIO(b.decode("utf-8-sig")), delimiter=";")


def trim(mes):
    return f"{mes[:4]}T{(int(mes[5:]) + 2) // 3}"


def fresco(periodo, que, meses=10):
    m = int(periodo[5:]) * (3 if "T" in periodo else 1)
    hoy = date.today()
    exige((hoy.year - int(periodo[:4])) * 12 + hoy.month - m <= meses, f"{que} se ha quedado en {periodo}: puede que la fuente haya cambiado de tabla")


def banco(b):
    """{código de serie: {mes: valor}}"""
    r = list(csv.reader(io.StringIO(b.decode("cp1252", "replace"))))
    d = {c: {} for c in r[0][1:]}
    for f in r:
        p = f[0].split()
        if len(p) == 2 and p[0] in MES and p[1].isdigit():
            for c, v in zip(r[0][1:], f[1:]):
                try:
                    d[c][f"{p[1]}-{MES[p[0]]:02d}"] = float(v)
                except ValueError:  # celda vacía o «_»
                    pass
    return d


def precios(bd):
    m2, renta, esf = (bd[c] for c in ("DHIVTNOAPLPMMUVT_RLI.T", "D_TKB57110_IPV", "D_TKB57210_IPV"))
    s = [[trim(m), v, renta.get(m), esf.get(m)] for m, v in sorted(m2.items())]
    fresco(s[-1][0], "el precio por m²")
    exige(1000 < s[-1][1] < 10000 and s[-1][2] and s[-1][3], "el precio por m² o la accesibilidad no son verosímiles")
    zonas = [[n, bd[c][max(bd[c])], bd[c][f"{int(max(bd[c])[:4]) - 1}{max(bd[c])[4:]}"]] for n, c in
             (("Comunidad de Madrid", "D_TKB561M0_2005"), ("Provincia de Barcelona", "D_TKB561B0_2005"), ("Resto de la costa este, costa sur e islas", "D_TKB561CI_2005"))]
    return {"fecha": s[-1][0], "campos": ["trimestre", "€/m²", "años de renta", "esfuerzo %"], "serie": s, "zonas_campos": ["zona", "€/m²", "€/m² un año antes"], "zonas": zonas}


def ipv(b, bd):
    TIPO = {"General": 0, "Vivienda nueva": 1, "Vivienda segunda mano": 2}
    anual, idx = defaultdict(lambda: [None] * 3), {}
    ca = defaultdict(dict)
    for r in filas(b):
        c, tipo, dato, p = r["Comunidades y Ciudades Autónomas"], r["General, vivienda nueva y de segunda mano"], r["Índices y tasas"], r["Periodo"]
        if r["Total"].strip() in ("", ".."):
            continue
        v = num(r["Total"])
        if not c and dato == "Variación anual":
            anual[p][TIPO[tipo]] = v
        elif tipo == "General" and dato in ("Índice", "Variación anual"):
            if c:
                ca[CCAA_INE[c[:2]]][dato, p] = v
            else:
                idx[p] = v
    s = [[p, *v] for p, v in sorted(anual.items())]
    u = s[-1][0]
    fresco(u, "el IPV")
    exige(all(None not in x for x in s), "faltan variaciones del IPV")
    otro = {trim(m): v for m, v in bd["DHIENA2025IPVUVT_TTVA.T"].items()}
    exige(all(abs(otro[x[0]] - x[1]) < 0.11 for x in s if x[0] in otro), "el IPV del INE y el del Banco de España no coinciden")
    exige(set(ca) == set(CCAA), "faltan comunidades en el IPV")
    acum = lambda d: round((d[u] / d[BASE] - 1) * 100, 1)
    cc = {c: {"ipv": d["Variación anual", u], "ipv_acum": acum({p: v for (k, p), v in d.items() if k == "Índice"})} for c, d in ca.items()}
    return {"fecha": u, "base": BASE, "acumulado": acum(idx), "campos": ["trimestre", "total", "nueva", "segunda mano"], "serie": s}, cc


def doce(d, m):
    """Suma de los doce meses que acaban en m, o None si falta alguno."""
    a, k = int(m[:4]), int(m[5:])
    ms = [f"{a - (k - i <= 0)}-{(k - i - 1) % 12 + 1:02d}" for i in range(12)]
    return sum(d[x] for x in ms) if all(x in d for x in ms) else None


def compraventas(b, bd):
    d = defaultdict(lambda: defaultdict(dict))
    for r in filas(b):
        c = r["Comunidades y Ciudades Autónomas"]
        if not r["Provincias"] and r["Total"].strip() not in ("", ".."):
            d[CCAA_INE[c[:2]] if c else "ES"][r["Régimen y estado"]][r["Periodo"].replace("M", "-")] = num(r["Total"])
    T, N, U = (d["ES"][k] for k in ("Viviendas: Total", "Vivienda nueva", "Vivienda usada"))
    exige(all(T[m] == N[m] + U[m] for m in T), "nuevas y usadas no suman las compraventas")
    otro = bd["DHITINOAPLNCVUVT_RI.M"]
    exige(all(otro[m] == T[m] for m in sorted(T)[-12:] if m in otro), "las compraventas del INE y del Banco de España no coinciden")
    u = max(T)
    fresco(u, "las compraventas")
    exige(sum(d[c]["Viviendas: Total"].get(u, 0) for c in CCAA) == T[u], "las comunidades no suman las compraventas")
    s = [[m, round(doce(N, m)), round(doce(U, m))] for m in sorted(T) if doce(T, m) is not None]
    return {"fecha": u, "mes": T[u], "campos": ["12 meses hasta", "nueva", "usada"], "serie": s}, {c: round(doce(d[c]["Viviendas: Total"], u)) for c in CCAA}


def hipotecas(b, bd):
    d = defaultdict(lambda: defaultdict(dict))
    for r in filas(b):
        c = r["Comunidades Autonomas"]
        if r["Naturaleza de la finca"] == "Viviendas" and r["Total"].strip() not in ("", ".."):
            d["ES" if c == "Total Nacional" else CCAA_INE[c[:2]]][r["Número e importe"]][r["Periodo"].replace("M", "-")] = num(r["Total"])
    N, I = d["ES"]["Número de hipotecas"], d["ES"]["Importe de hipotecas"]
    u = max(N)
    fresco(u, "las hipotecas")
    exige(sum(d[c]["Número de hipotecas"].get(u, 0) for c in CCAA) == N[u], "las comunidades no suman las hipotecas")
    # El importe viene en miles de euros
    medio = lambda x: round(doce(x["Importe de hipotecas"], u) / doce(x["Número de hipotecas"], u) * 1000)
    tipo = bd["D_IMVTIPLV"]
    s = [[m, round(doce(N, m)), tipo.get(m)] for m in sorted(N) if doce(N, m) is not None]
    exige(50000 < medio(d["ES"]) < 500000, "el importe medio de las hipotecas no es verosímil")
    return {"fecha": u, "importe_medio": medio(d["ES"]), "tipo": [max(tipo), tipo[max(tipo)]], "campos": ["12 meses hasta", "hipotecas", "tipo de interés del mes %"], "serie": s}, {c: medio(d[c]) for c in CCAA}


def alquiler(b, bd):
    d = defaultdict(dict)
    for r in filas(b):
        c = r["Comunidades y Ciudades Autónomas"]
        if r["Tamaño de la vivienda"] == "Total" and r["Tipo de dato"] == "Índice" and r["Total"].strip() not in ("", ".."):
            d[CCAA_INE[c[:2]] if c else "ES"][int(r["Periodo"])] = num(r["Total"])
    an = max(d["ES"])
    sube = lambda x: round((x[an] / x[2015] - 1) * 100, 1) if an in x else None
    ipc = bd["DIP2025LTVA_C0411.M"]
    fresco(max(ipc), "el IPC del alquiler")
    return {"anio": an, "acumulado": sube(d["ES"]), "ipc": [max(ipc), ipc[max(ipc)]]}, {c: sube(d.get(c, {})) for c in CCAA}  # País Vasco y Navarra no están


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    with ThreadPoolExecutor(5) as ex:
        f = {t: ex.submit(bajar, INE.format(t), f"{t}.csv", cache) for t in (79563, 6150, 13896, 59057)}
        bd = banco(ex.submit(bajar, BDE, "bde_si_1_5.csv", cache).result())
        f = {t: x.result() for t, x in f.items()}
    p = precios(bd)
    i, ci = ipv(f[79563], bd)
    v, cv = compraventas(f[6150], bd)
    h, ch = hipotecas(f[13896], bd)
    a, ca = alquiler(f[59057], bd)
    lib, pro, tot = (bd[c] for c in ("D_1KB02100", "D_1KB02200", "D_1KB02000"))
    ms = [m for m in sorted(tot) if m >= "1995" and doce(tot, m) is not None and doce(lib, m) is not None]
    exige(all(abs(doce(lib, m) + doce(pro, m) - doce(tot, m)) <= 5 for m in ms), "libres y protegidas no suman las viviendas iniciadas")
    fresco(ms[-1], "las viviendas iniciadas", 14)
    ten = [bd[c] for c in ("D_AKR620PP", "D_AKR620PA", "D_AKR620PC")]
    tenencia = [[int(m[:4]), *(x[m] for x in ten)] for m in sorted(ten[0]) if all(m in x for x in ten)]
    exige(all(abs(sum(x[1:]) - 100) < 0.5 for x in tenencia[-15:]), "la tenencia no suma 100")
    pais = {n: bd[f"DHIPENOAPLIPVUVT_{c}.T"] for n, c in PAISES.items()}
    comun = max(set.intersection(*(set(x) for x in pais.values())))
    hab = {c["n"]: c["pob"] for c in json.loads((DATOS / "inmigracion.json").read_text(encoding="utf8"))["ccaa"]}
    datos = json.loads(json.dumps({
        "precio": p, "ipv": i, "compraventas": v, "hipotecas": h, "alquiler": a,
        "iniciadas": {"fecha": ms[-1], "campos": ["12 meses hasta", "libres", "protegidas"], "serie": [[m, round(doce(lib, m)), round(doce(pro, m))] for m in ms]},
        "tenencia": {"campos": ["año", "propiedad", "alquiler", "cesión"], "serie": tenencia},
        "paises": {"fecha": trim(comun), "datos": sorted(([n, x[comun]] for n, x in pais.items()), key=lambda x: -x[1])},
        "ccaa": [{"n": c, **ci[c], "ventas": cv[c], "ventas_mil": round(cv[c] / hab[c] * 1000, 1), "hipoteca": ch[c], "alquiler": ca[c]} for c in CCAA],
        "gobiernos": gobiernos(),
        "fuentes": {"precio": "Ministerio de Vivienda, valor tasado, y Banco de España (Síntesis de Indicadores 1.5)", "ipv": "INE, tabla 79563", "compraventas": "INE, tabla 6150",
                    "hipotecas": "INE, tabla 13896", "alquiler": "INE, tabla 59057 e IPC", "url_banco": BDE}}))
    if OUT.exists():
        previo = json.loads(OUT.read_text(encoding="utf8"))
        previo.pop("generado", None)
        if previo == datos:
            print("Sin cambios.")
            return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print("precio", p["serie"][-1], "· IPV", i["serie"][-1], "· ventas", v["serie"][-1], "· hipotecas", h["serie"][-1])


if __name__ == "__main__":
    main()
