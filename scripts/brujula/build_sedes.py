#!/usr/bin/env python3
"""Brújula: domicilio social de las grandes empresas y empresas por provincia → brujula/data/sedes.json.

Fuentes:
  - Registro mundial LEI (GLEIF, API abierta): domicilio social de cada empresa, contrastado con el Registro Mercantil
  - INE, Directorio Central de Empresas (tabla 39374): empresas por provincia y número de asalariados, a 1 de enero
  - INE, Directorio Central de Empresas (tabla 299, 1999-2020): enlaza hacia atrás el total de empresas con asalariados (portada)
  - INE, Sociedades Mercantiles (tabla 13912): sociedades creadas y disueltas por comunidad y mes
  - brujula/data/empresas.json (facturación) y patrimonios.json (participaciones en bolsa)

Un patrimonio se sitúa en la sede de la cotizada donde esa persona o familia tiene más valor. No es donde vive.
Las empresas sin registro LEI y las domiciliadas fuera de España se listan aparte: nunca se les supone una sede.
Si una empresa se muda a un código postal nuevo, el script falla: hay que añadirlo a sedes/municipios.json.
El JSON solo se escribe si cambia algún dato.
Uso (raíz del repo): python3 scripts/brujula/build_sedes.py [--cache CARPETA]
"""
import csv
import io
import json
import re
import sys
import unicodedata
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from build_trabajadores import RAIZ, bajar, exige
from build_vivienda import fresco

DATOS, CONF = RAIZ / "brujula/data", RAIZ / "scripts/brujula/sedes"
OUT = DATOS / "sedes.json"
GLEIF = "https://api.gleif.org/api/v1/lei-records?page[size]=200&filter[lei]="
INE = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{}.csv"
GRANDE = ("De 250 a 999", "De 1000 a 4999", "De 5000 o más asalariados")
CCAA = {"Andalucía": "04 11 14 18 21 23 29 41", "Aragón": "22 44 50", "Asturias": "33", "Baleares": "07", "Canarias": "35 38", "Cantabria": "39", "Castilla-La Mancha": "02 13 16 19 45", "Castilla y León": "05 09 24 34 37 40 42 47 49",
        "Cataluña": "08 17 25 43", "Comunitat Valenciana": "03 12 46", "Extremadura": "06 10", "Galicia": "15 27 32 36", "La Rioja": "26", "Comunidad de Madrid": "28", "Región de Murcia": "30", "Navarra": "31", "País Vasco": "01 20 48", "Ceuta": "51", "Melilla": "52"}
PROV = {p: n for n, ps in CCAA.items() for p in ps.split()}
INE_CCAA = dict(zip((f"{i:02d}" for i in range(1, 20)), ("Andalucía", "Aragón", "Asturias", "Baleares", "Canarias", "Cantabria", "Castilla y León", "Castilla-La Mancha", "Cataluña", "Comunitat Valenciana", "Extremadura", "Galicia",
                                                        "Comunidad de Madrid", "Región de Murcia", "Navarra", "País Vasco", "La Rioja", "Ceuta", "Melilla")))


def plano(s):
    return re.sub(r"[^A-Z0-9]+", " ", unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().upper()).strip()


def filas(b, cab):
    r = list(csv.reader(io.StringIO(b.decode("utf-8-sig")), delimiter=";"))
    exige(r[0] == cab, f"el INE ha cambiado las columnas: {r[0]}")
    return [x for x in r[1:] if x and x[-1].strip() not in ("", "..", ".")]


def num(s):
    return int(s.replace(".", ""))


def registro(b, lei, mun):
    """LEI → domicilio social: {clave: {municipio, provincia, cp, …}}"""
    d = {x["id"]: x["attributes"] for x in json.loads(b)["data"]}
    falta = [k for k, (c, _) in lei.items() if c not in d]
    exige(not falta, f"no están en el registro LEI: {falta}")
    r = {}
    for k, (c, palabra) in lei.items():
        e, g = d[c]["entity"], d[c]["registration"]
        exige(palabra in plano(e["legalName"]["name"]) or palabra in e["legalName"]["name"].upper(), f"el LEI de {k} es de {e['legalName']['name']}")
        exige(e["status"] == "ACTIVE", f"{k} ya no está activa en el registro LEI")
        a = e["legalAddress"]
        x = {"lei": c, "legal": e["legalName"]["name"], "pais": a["country"], "registro": g["lastUpdateDate"][:10], "vigente": g["status"] == "ISSUED"}
        if a["country"] == "ES":
            cp = a["postalCode"]
            m = mun.get(cp) or (mun.get(cp[:3]) if cp[2] == "0" else None)
            exige(m, f"{k} tiene su sede en un código postal nuevo ({cp}, {a['city']}): añádelo a sedes/municipios.json")
            # Algún registro pone la capital de la provincia en vez del municipio; manda el código postal
            valen = [m[0]] + [v[0] for k2, v in mun.items() if k2 == cp[:2] + "0"]
            exige(any(set(plano(v).split()) <= set(plano(a["city"]).split()) for v in valen), f"el municipio de {k} no casa con su código postal: {a['city']} y {m[0]}")
            x.update(municipio=m[0], lat=m[1], lon=m[2], cp=cp, ccaa=PROV[cp[:2]])
        else:
            x["municipio"] = a["city"].title()
        r[k] = x
    return r


def directorio(b):
    """INE → (años, {provincia: [[empresas], [grandes]]})"""
    t = defaultdict(lambda: defaultdict(dict))
    for p, e, a, v in filas(b, ["Provincias", "Estrato de asalariados", "Periodo", "Total"]):
        t["ES" if p.startswith("Total") else p[:2]][int(a)][e] = num(v)
    anios = sorted(t["ES"])
    exige(set(t) == {"ES", *PROV}, "faltan provincias en el directorio de empresas")
    fresco(f"{anios[-1]}-01", "el directorio de empresas", 26)
    exige(anios == list(range(anios[0], anios[-1] + 1)), "faltan años en el directorio de empresas")
    d = {p: [[t[p][a]["Total"] for a in anios], [sum(t[p][a].get(g, 0) for g in GRANDE) for a in anios]] for p in t}
    exige(all(set(GRANDE) <= set(t["ES"][a]) for a in anios), "el INE ha cambiado los tramos de asalariados")
    for i, a in enumerate(anios):
        exige(sum(v for e, v in t["ES"][a].items() if e != "Total") == t["ES"][a]["Total"], f"los tramos de {a} no suman el total")
        for k in (0, 1):
            exige(sum(d[p][k][i] for p in PROV) == d["ES"][k][i], f"las provincias no suman el total de {a}")
    return anios, d


def asalariadas(viejo, nuevo):
    """INE → [[año, empresas con asalariados en España]] desde 1999, uniendo la tabla antigua y la actual."""
    def lee(b, cab, vale):
        t = defaultdict(dict)
        for f in filas(b, cab):
            if vale(f):
                t[int(f[-2])]["Sin" if "Sin asalariados" in f else "Total"] = num(f[-1])
        return {a: x["Total"] - x["Sin"] for a, x in t.items()}
    v = lee(viejo, ["Estrato de asalariados", "Condición jurídica", "Periodo", "Total"], lambda f: f[1] == "Total" and f[0] in ("Total", "Sin asalariados"))
    u = lee(nuevo, ["Provincias", "Estrato de asalariados", "Periodo", "Total"], lambda f: f[0].startswith("Total") and f[1] in ("Total", "Sin asalariados"))
    comunes = set(v) & set(u)
    exige(comunes and all(v[a] == u[a] for a in comunes), "las dos tablas de empresas con asalariados no enlazan")
    r = sorted({**v, **u}.items())
    exige([a for a, _ in r] == list(range(r[0][0], r[-1][0] + 1)), "faltan años en las empresas con asalariados")
    return [list(x) for x in r]


def sociedades(b):
    """INE → (último mes, {comunidad: [creadas, disueltas, creadas un año antes, disueltas un año antes]}) en 12 meses."""
    t = defaultdict(dict)
    for e, q, c, m, v in filas(b, ["Estados Sociedades", "Número de sociedades y capital (en miles de euros)", "Comunidades y Ciudades Autónomas", "Periodo", "Total"]):
        if q == "Número de Sociedades" and e in ("Constituídas", "Disueltas"):
            t["ES" if c.startswith("Total") else INE_CCAA[c[:2]], e][m] = num(v)
    meses = sorted(t["ES", "Constituídas"])
    fresco(meses[-1].replace("M", "-"), "las sociedades mercantiles", 6)
    exige(len(t) == 40, "faltan comunidades en las sociedades mercantiles")
    s = lambda c, e, ms: sum(t[c, e].get(m, 0) for m in ms)
    r = {c: [s(c, e, ms) for ms in (meses[-12:], meses[-24:-12]) for e in ("Constituídas", "Disueltas")] for c in ("ES", *CCAA)}
    for k in range(4):
        exige(sum(r[c][k] for c in CCAA) == r["ES"][k], "las comunidades no suman las sociedades creadas o disueltas")
    return meses[-1].replace("M", "-"), r


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    lee = lambda p: json.loads(p.read_text(encoding="utf8"))
    lei, mun = ({k: v for k, v in lee(CONF / f).items() if k != "_nota"} for f in ("lei.json", "municipios.json"))
    emp, pat = lee(DATOS / "empresas.json"), lee(DATOS / "patrimonios.json")
    with ThreadPoolExecutor(4) as ex:
        fr, fd, fs, fa = (ex.submit(bajar, u, n, cache) for u, n in ((GLEIF + ",".join(c for c, _ in lei.values()), "lei.json"), (INE.format(39374), "directorio.csv"), (INE.format(13912), "sociedades.csv"), (INE.format(299), "directorio-1999.csv")))
        reg, (anios, dire), (mes, soc) = registro(fr.result(), lei, mun), directorio(fd.result()), sociedades(fs.result())
        asal = asalariadas(fa.result(), fd.result())

    empresas = [{"n": e["nombre"], "slug": e["slug"], "sector": e["sector_grupo"], "ejercicio": e["ejercicio"], "fact": round(e["facturacion_meur"]), "empleados": e["empleados"], **(reg.get(e["slug"]) or {"lei": None})} for e in emp["empresas"]]
    por_ticker = {e["ticker"]: (e["nombre"], reg[e["slug"]]) for e in emp["empresas"] if e["ticker"] and e["slug"] in reg}
    fortunas = []
    for p in pat["ranking"]:
        val = defaultdict(float)
        for q in p["participaciones"]:
            val[q["ticker"], q["empresa"]] += q["valor_meur"]
        tk, nombre = max(val, key=val.get)
        via, s = por_ticker.get(tk) or (re.sub(r",? S\.A\.| SE$", "", nombre), reg.get(tk))
        fortunas.append({"n": p["nombre"], "slug": p["slug"], "total": round(sum(val.values())), "via": via, **({k: s[k] for k in ("municipio", "lat", "lon", "ccaa", "pais") if k in s} if s else {"pais": None})})
    sin = [x["n"] for x in empresas if not x["lei"]] + [x["n"] for x in fortunas if not x["pais"]]
    exige(len(sin) <= 5, f"demasiadas empresas o patrimonios sin sede: {sin}")
    exige(abs(sum(x["total"] for x in fortunas) - pat["total_meur"]) < 30, "los patrimonios no suman su total")
    datos = {"fechas": {"empresas": emp["generado"][:10], "patrimonios": pat["fecha_precios"], "sociedades": mes}, "anios": anios, "empresas": empresas, "fortunas": fortunas,
             "provincias": {p: v for p, v in dire.items()}, "ccaa": {c: ps.split() for c, ps in CCAA.items()}, "sociedades": soc, "asalariadas": asal}
    datos = json.loads(json.dumps(datos))
    previo = lee(OUT) if OUT.exists() else {}
    previo.pop("generado", None)
    if previo == datos:
        print("Sin cambios.")
        return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    for x in empresas:
        print(x["n"], "|", x.get("municipio"), x.get("cp"), x.get("ccaa"), x.get("pais"), x.get("registro"), "" if x.get("vigente") else "SIN RENOVAR")
    print(*((x["n"], x["total"], x["via"], x.get("municipio")) for x in fortunas), sep="\n")
    print(anios, dire["ES"], dire["28"], mes, soc["ES"], soc["Comunidad de Madrid"])


if __name__ == "__main__":
    main()
