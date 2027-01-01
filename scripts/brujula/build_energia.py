#!/usr/bin/env python3
"""Brújula: electricidad, precios, dependencia exterior y emisiones de la energía → brujula/data/energia.json.

Fuentes:
  - Eurostat: nrg_cb_pem (generación eléctrica mensual), nrg_te_eh y nrg_ti_eh (exportaciones e importaciones de
    electricidad), nrg_ind_id (dependencia), nrg_ind_ren (renovables), nrg_bal_s (balance), nrg_pc_204 y nrg_pc_202
    (precio de la luz y del gas en los hogares), nrg_ti_gas y nrg_ti_gasm (origen del gas) y env_air_gge (emisiones)
  - Ember (CC BY 4.0, a partir de los datos oficiales de ENTSO-E): precio mensual del mercado mayorista

No se usa la API de Red Eléctrica (apidatos.ree.es): su filtro contra robots bloquea las consultas automáticas.
Por eso no hay datos por comunidad autónoma, que solo publica ella.

Antes de escribir comprueba que las sumas cuadran con los totales publicados y que ninguna serie esté abandonada.
El JSON solo se escribe si cambia algún dato.
Uso (raíz del repo): python3 scripts/brujula/build_energia.py [--cache CARPETA]
"""
import csv
import io
import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from pathlib import Path

from build_trabajadores import bajar, continua, exige, gobiernos
from build_vivienda import fresco

OUT = Path(__file__).resolve().parents[2] / "brujula/data/energia.json"
EURO = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/{}?format=JSON&{}"
EMBER = "https://files.ember-energy.org/public-downloads/price/outputs/european_wholesale_electricity_price_data_monthly.csv"
# Las cuatro primeras son renovables. El bombeo no lo es: devuelve electricidad gastada antes en subir el agua
GRUPOS = [("Eólica", ["RA300"]), ("Solar fotovoltaica", ["RA420"]), ("Hidráulica", ["HID"]), ("Otras renovables", ["RA410", "CF_R", "RA200", "RA500_5160"]), ("Nuclear", ["N9000"]),
          ("Gas natural", ["G3000"]), ("Derivados del petróleo", ["O4000XBIO"]), ("Carbón", ["C0000"]), ("Bombeo y otras", ["RA130", "CF_NR_OTH", "X9900"])]
PAISES = {"ES": "España", "EU27_2020": "Unión Europea", "DE": "Alemania", "FR": "Francia", "IT": "Italia", "PT": "Portugal"}
GEOS = "&".join("geo=" + g for g in PAISES)
# Tramos de consumo anual de los hogares. El precio «de portada» es el del tramo medio
TRAMOS = {"KWH_LT1000": "Menos de 1.000 kWh", "KWH1000-2499": "De 1.000 a 2.499 kWh", "KWH2500-4999": "De 2.500 a 4.999 kWh", "KWH5000-14999": "De 5.000 a 14.999 kWh", "KWH_GE15000": "15.000 kWh o más"}
GAS = {"DZ": "Argelia", "US": "Estados Unidos", "RU": "Rusia", "NG": "Nigeria"}


def euro(b):
    """[({dimensión: código}, valor)] de una respuesta JSON-stat de Eurostat."""
    d = json.loads(b)
    exige("value" in d, f"Eurostat no devuelve datos: {str(d)[:300]}")
    dims = [(i, n, {p: c for c, p in d["dimension"][i]["category"]["index"].items()}) for i, n in zip(d["id"], d["size"])]
    for k, v in d["value"].items():
        k, c = int(k), {}
        for i, n, pos in reversed(dims):
            c[i] = pos[k % n]
            k //= n
        yield c, v


def generacion(filas):
    d = defaultdict(dict)
    for c, v in filas:
        d[c["time"]][c["siec"]] = v
    s = []
    for m in sorted(d):
        if not d[m].get("TOTAL"):  # mes aún sin comunicar
            continue
        d[m]["HID"] = d[m]["RA100"] - d[m]["RA130"]  # hidráulica sin bombeo (en 2017 Eurostat no la desglosa más)
        x = [sum(d[m].get(k, 0) for k in ks) for _, ks in GRUPOS]
        exige(abs(sum(x) - d[m]["TOTAL"]) < 5, f"las tecnologías no suman la generación de {m}")
        exige(abs(sum(x[:4]) - d[m]["RA000"]) < 5, f"las renovables no cuadran en {m}")
        exige(15000 < d[m]["TOTAL"] < 35000, f"la generación de {m} no es verosímil")
        s.append([m, *(round(v) for v in x)])
    continua([x[0] for x in s], "electricidad")
    fresco(s[-1][0], "la electricidad", 6)
    return s


def mayorista(b):
    pa, d = {"Spain": 0, "Germany": 1, "France": 2, "Italy": 3, "Portugal": 4}, defaultdict(lambda: [None] * 5)
    hoy = date.today().strftime("%Y-%m")
    for r in csv.DictReader(io.StringIO(b.decode("utf-8-sig"))):
        if r["Country"] in pa and r["Date"][:7] < hoy:  # el mes en curso está a medias
            d[r["Date"][:7]][pa[r["Country"]]] = float(r["Price (EUR/MWhe)"])
    s = [[m, *d[m]] for m in sorted(d)]
    continua([x[0] for x in s], "precio mayorista")
    fresco(s[-1][0], "el precio mayorista", 3)
    exige(all(x[1] is not None and 0 < x[1] < 1000 for x in s), "el precio mayorista no es verosímil")
    return {"campos": ["mes", "España", "Alemania", "Francia", "Italia", "Portugal"], "serie": s}


def intercambios(exp, imp):
    """Saldo anual con cada país: exportaciones menos importaciones, en GWh."""
    PA = {"FR": "Francia", "PT": "Portugal", "MA": "Marruecos", "AD": "Andorra"}
    x = [defaultdict(dict), defaultdict(dict)]
    for t, filas in zip(x, (exp, imp)):
        for c, v in filas:
            t[c["time"]][c["partner"]] = v
    s = []
    for a in sorted(set(x[0]) & set(x[1])):
        for t in x:
            exige(abs(sum(t[a].get(p, 0) for p in PA) - t[a]["TOTAL"]) < 5, f"los países no suman los intercambios de electricidad de {a}")
        s.append([int(a), *(round(x[0][a].get(p, 0) - x[1][a].get(p, 0)) for p in PA)])
    fresco(f"{s[-1][0]}-12", "los intercambios de electricidad", 24)
    return {"campos": ["año", *PA.values()], "serie": s}


def eurostat(baja):
    q = {"gen": ("nrg_cb_pem", "unit=GWH&geo=ES&sinceTimePeriod=2017-01"),  # antes de 2017 no separa el gas, el carbón y la solar
         "exp": ("nrg_te_eh", "unit=GWH&geo=ES&sinceTimePeriod=2010"),
         "imp": ("nrg_ti_eh", "unit=GWH&geo=ES&sinceTimePeriod=2010"),
         "dep": ("nrg_ind_id", f"siec=TOTAL&unit=PC&{GEOS}&sinceTimePeriod=2004"),
         "ren": ("nrg_ind_ren", f"unit=PC&nrg_bal=REN&nrg_bal=REN_ELC&{GEOS}&sinceTimePeriod=2004"),
         "bal": ("nrg_bal_s", "unit=KTOE&geo=ES&nrg_bal=GAE&sinceTimePeriod=2015"),
         "luz": ("nrg_pc_204", f"unit=KWH&currency=EUR&tax=I_TAX&{'&'.join('nrg_cons=' + t for t in TRAMOS)}&{GEOS}&sinceTimePeriod=2008-S1"),
         "gas": ("nrg_pc_202", f"unit=KWH&currency=EUR&tax=I_TAX&nrg_cons=GJ20-199&{GEOS}&sinceTimePeriod=2008-S1"),
         "ori": ("nrg_ti_gasm", f"unit=MIO_M3&siec=G3000&geo=ES&sinceTimePeriod=2022-01"),
         "ora": ("nrg_ti_gas", "unit=MIO_M3&siec=G3000&geo=ES&sinceTimePeriod=2015"),
         "co2": ("env_air_gge", "unit=MIO_T&airpol=GHG&geo=ES&sinceTimePeriod=1990")}
    with ThreadPoolExecutor(4) as ex:
        r = {k: ex.submit(lambda t, p, k=k: list(euro(baja(EURO.format(t, p), f"eu_{k}.json"))), *v) for k, v in q.items()}
        d = {k: f.result() for k, f in r.items()}

    def pais(k, **f):
        t = defaultdict(dict)
        for c, v in d[k]:
            if all(c[a] == b for a, b in f.items()):
                t[c["time"]][c["geo"]] = v
        return t
    dep, ren, elc, luz, gas = pais("dep"), pais("ren", nrg_bal="REN"), pais("ren", nrg_bal="REN_ELC"), pais("luz", nrg_cons="KWH2500-4999"), pais("gas")
    par = lambda t: [[a, t[a]["ES"], t[a]["EU27_2020"]] for a in sorted(t) if {"ES", "EU27_2020"} <= set(t[a])]
    ult = lambda t: par(t)[-1][0]
    for t, que in ((dep, "la dependencia energética"), (ren, "la cuota de renovables")):
        fresco(ult(t) + "-12", que, 24)
    for t, que in ((luz, "el precio de la luz"), (gas, "el precio del gas")):
        fresco(ult(t)[:4] + ("-06" if ult(t).endswith("1") else "-12"), que, 14)
    tramos = []
    for t, nombre in TRAMOS.items():
        x = pais("luz", nrg_cons=t)[ult(luz)]
        exige({"ES", "EU27_2020"} <= set(x), f"falta el precio de la luz del tramo {t} en {ult(luz)}")
        tramos.append([nombre, x["ES"], x["EU27_2020"]])
    r1 = lambda x: None if x is None else round(x, 1)
    datos = {"electricidad": {"campos": ["mes", *(n for n, _ in GRUPOS)], "unidad": "GWh netos", "renovables": 4, "serie": generacion(d["gen"])},
             "intercambios": intercambios(d["exp"], d["imp"]),
             "dependencia": [[int(a), r1(x), r1(y)] for a, x, y in par(dep)],
             "renovables": {"campos": ["año", "España, total", "UE, total", "España, electricidad", "UE, electricidad"],
                            "serie": [[int(a), r1(x), r1(y), r1(elc[a].get("ES")), r1(elc[a].get("EU27_2020"))] for a, x, y in par(ren)]},
             "hogares": {"campos": ["semestre", "España", "UE"], "unidad": "€/kWh con impuestos", "luz": par(luz), "gas": par(gas),
                         "tramos": {"semestre": ult(luz), "campos": ["consumo anual", "España", "UE"], "datos": tramos}},
             "paises": {"fechas": [ult(dep), ult(ren), ult(luz), ult(gas)], "campos": ["país", "dependencia %", "renovables %", "luz €/kWh", "gas €/kWh"],
                        "datos": [[n, r1(dep[ult(dep)].get(g)), r1(ren[ult(ren)].get(g)), luz[ult(luz)].get(g), gas[ult(gas)].get(g)] for g, n in PAISES.items()]}}

    # Balance: de qué fuentes sale toda la energía que se usa en España
    bal = defaultdict(dict)
    for c, v in d["bal"]:
        bal[c["time"]][c["siec"]] = v
    a = max(bal)
    B, FU = bal[a], [("Petróleo", ["O4000XBIO"]), ("Gas natural", ["G3000"]), ("Renovables", ["RA000"]), ("Nuclear", ["N900H"]), ("Carbón", ["C0000X0350-0370", "C0350-0370", "P1000", "S2000"])]
    filas = [[n, round(sum(B.get(k, 0) for k in ks))] for n, ks in FU]
    otras = round(B["W6100_6220"] + B.get("H8000", 0) + B.get("HYD", 0))
    exige(abs(sum(x[1] for x in filas) + otras + B["E7000"] - B["TOTAL"]) < 5, "las fuentes no suman la energía disponible")
    datos["balance"] = {"anio": int(a), "total": round(B["TOTAL"]), "otras": otras, "saldo_electrico": round(B["E7000"]), "fuentes": filas}

    # Origen del gas: tabla anual y, para lo más reciente, la mensual. Hasta 2021 la mensual contaba como marroquí el gas
    # argelino que llegaba por el gasoducto de Marruecos, así que solo se usa desde 2022. Eurostat publica un 0 en los meses que España aún no ha comunicado: no cuentan como mes con datos
    g = defaultdict(lambda: defaultdict(float))
    for c, v in d["ori"] + d["ora"]:
        g[c["time"]][c["partner"]] = v
    ms = sorted(m for m in g if len(m) == 7 and g[m]["TOTAL"] > 0)
    an = sorted(a for a in g if len(a) == 4 and g[a]["TOTAL"] > 0)
    fresco(ms[-1], "el origen del gas")
    def reparto(meses):
        t = sum(g[m]["TOTAL"] for m in meses)
        pa = defaultdict(float)
        for m in meses:
            for p, v in g[m].items():
                if p != "TOTAL":
                    pa[p] += v
        exige(abs(sum(pa.values()) - t) < t * .005, f"los países no suman las importaciones de gas de {meses[0]}-{meses[-1]}")
        x = [round(pa[p] / t * 100, 1) for p in GAS]
        return x + [round(100 - sum(x), 1)]
    anios = [a for a in sorted({m[:4] for m in ms}) if a > an[-1] and sum(m[:4] == a for m in ms) == 12]
    u12 = ms[-12:]
    falta = [m for m in sorted(g) if len(m) == 7 and u12[0] < m < u12[-1] and m not in u12]
    datos["gas"] = {"campos": ["año", *GAS.values(), "Otros"], "serie": [[a, *reparto([a])] for a in an] + [[a, *reparto([m for m in ms if m[:4] == a])] for a in anios],
                    "ultimos": {"desde": u12[0], "hasta": u12[-1], "sin_datos": falta, "pct": reparto(u12)}}

    e = defaultdict(dict)
    for c, v in d["co2"]:
        e[int(c["time"])][c["src_crf"]] = v
    SE = [("Transporte", ["CRF1A3"]), ("Industria", ["CRF1A2"]), ("Hogares, servicios y campo", ["CRF1A4", "CRF1A5"]), ("Electricidad", ["CRF1A1A"]), ("Refino y otros", ["CRF1A1B", "CRF1A1C", "CRF1B"])]
    s = []
    for a in sorted(e):
        x = [sum(e[a].get(k, 0) for k in ks) for _, ks in SE]
        exige(abs(sum(x) - e[a]["CRF1"]) < .1, f"los sectores no suman las emisiones de la energía en {a}")
        s.append([a, *(round(v, 1) for v in x), round(e[a]["TOTX4_MEMO"], 1)])
    fresco(f"{s[-1][0]}-12", "las emisiones", 36)
    datos["emisiones"] = {"campos": ["año", *(n for n, _ in SE), "total de España"], "serie": s}
    return datos


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    baja = lambda url, nombre: bajar(url, nombre, cache)
    datos = json.loads(json.dumps({
        "mayorista": mayorista(baja(EMBER, "ember.csv")), **eurostat(baja), "gobiernos": gobiernos(),
        "fuentes": {"mayorista": "Ember, European Wholesale Electricity Price Data (CC BY 4.0), con datos de ENTSO-E", "resto": "Eurostat: nrg_cb_pem, nrg_te_eh, nrg_ti_eh, nrg_ind_id, nrg_ind_ren, nrg_bal_s, nrg_pc_204, nrg_pc_202, nrg_ti_gas, nrg_ti_gasm y env_air_gge"}}))
    if OUT.exists():
        previo = json.loads(OUT.read_text(encoding="utf8"))
        previo.pop("generado", None)
        if previo == datos:
            print("Sin cambios.")
            return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print("electricidad", datos["electricidad"]["serie"][-1], "· mayorista", datos["mayorista"]["serie"][-1], "· dependencia", datos["dependencia"][-1])


if __name__ == "__main__":
    main()
