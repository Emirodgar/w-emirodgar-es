#!/usr/bin/env python3
"""Brújula: abandono escolar, PISA, nivel de estudios, paro juvenil, alumnado y gasto en educación → brujula/data/educacion.json.

Todo sale de Eurostat, que recoge las cifras oficiales de España (Ministerio de Educación, INE, IGAE) y las hace comparables:
  - edat_lfse_14 y edat_lfse_16 (abandono temprano), edat_lfse_03 y edat_lfse_04 (nivel de estudios de los jóvenes)
  - edat_lfse_20 y edat_lfse_22 (jóvenes que ni estudian ni trabajan), une_rt_a y lfst_r_lfu3rt (paro juvenil)
  - lfsa_urgaed (paro según estudios), lfsa_eoqgan (sobrecualificación), sdg_04_40 (bajo rendimiento en PISA)
  - educ_uoe_enra01 (alumnado; el año es el del final del curso), gov_10a_exp (gasto público)

Antes de escribir comprueba que las sumas cuadran, que no faltan años ni comunidades y que ninguna serie esté abandonada.
El JSON solo se escribe si cambia algún dato.
Uso (raíz del repo): python3 scripts/brujula/build_educacion.py [--cache CARPETA]
"""
import json
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

from build_energia import EURO, euro
from build_trabajadores import RAIZ, bajar, exige, gobiernos
from build_vivienda import fresco

OUT = RAIZ / "brujula/data/educacion.json"
PAISES = {"ES": "España", "EU27_2020": "Unión Europea", "DE": "Alemania", "FR": "Francia", "IT": "Italia", "PT": "Portugal", "PL": "Polonia", "NL": "Países Bajos", "SE": "Suecia", "RO": "Rumanía"}
NUTS = {"ES": "España", "ES61": "Andalucía", "ES24": "Aragón", "ES12": "Asturias", "ES53": "Baleares", "ES70": "Canarias", "ES13": "Cantabria", "ES42": "Castilla-La Mancha", "ES41": "Castilla y León",
        "ES51": "Cataluña", "ES63": "Ceuta", "ES52": "Comunitat Valenciana", "ES43": "Extremadura", "ES11": "Galicia", "ES30": "Madrid", "ES64": "Melilla", "ES62": "Murcia", "ES22": "Navarra", "ES21": "País Vasco", "ES23": "La Rioja"}
NIVELES = {"ED0": "Infantil", "ED1": "Primaria", "ED2": "ESO y equivalentes", "ED3": "Bachillerato, FP básica y media, y similares", "ED4": "Otros cursos profesionales", "ED5": "FP superior y similares",
           "ED6": "Grados universitarios y equivalentes", "ED7": "Másteres y equivalentes", "ED8": "Doctorado"}
PISA = {"EF461": "Matemáticas", "READ": "Lectura", "SCI": "Ciencias"}
GEO, REG = ("&".join("geo=" + g for g in d) for d in (PAISES, NUTS))
CONSULTAS = {
    "aban": ("edat_lfse_14", f"age=Y18-24&wstatus=POP&{GEO}&sinceTimePeriod=2006"),
    "nivel": ("edat_lfse_03", f"sex=T&age=Y25-34&isced11=ED0-2&isced11=ED3_4&isced11=ED5-8&{GEO}&sinceTimePeriod=2006"),
    "nini": ("edat_lfse_20", f"sex=T&age=Y15-29&wstatus=NEMP&{GEO}&sinceTimePeriod=2006"),
    "joven": ("une_rt_a", f"sex=T&age=Y15-24&unit=PC_ACT&{GEO}&sinceTimePeriod=2009"),
    "sobre": ("lfsa_eoqgan", f"sex=T&age=Y20-64&citizen=TOTAL&{GEO}&sinceTimePeriod=2020"),
    "paro": ("lfsa_urgaed", "sex=T&age=Y25-64&unit=PC&geo=ES&isced11=ED0-2&isced11=ED3_4&isced11=ED5-8&sinceTimePeriod=2014"),
    "pisa": ("sdg_04_40", f"sex=T&{GEO}"),
    "alumnos": ("educ_uoe_enra01", "sex=T&worktime=TOTAL&geo=ES&" + "&".join("isced11=" + n for n in (*NIVELES, "ED35", "ED0-8")) + "&sector=TOT_SEC&sector=PUB&sector=PRV&sinceTimePeriod=2015"),
    "fp": ("educ_uoe_enrs04", "sex=T&worktime=TOTAL&geo=ES&isced11=ED35&sector=TOT_SEC&sector=PUB&sector=PRV&sinceTimePeriod=2015"),
    "gasto": ("gov_10a_exp", f"sector=S13&na_item=TE&cofog99=GF09&unit=PC_GDP&unit=MIO_EUR&{GEO}&sinceTimePeriod=2006"),
    "r_aban": ("edat_lfse_16", f"sex=T&age=Y18-24&{REG}&sinceTimePeriod=2022"),
    "r_sup": ("edat_lfse_04", f"sex=T&age=Y25-34&isced11=ED5-8&{REG}&sinceTimePeriod=2022"),
    "r_joven": ("lfst_r_lfu3rt", f"sex=T&age=Y15-24&isced11=TOTAL&{REG}&sinceTimePeriod=2022"),
    "r_nini": ("edat_lfse_22", f"sex=T&age=Y15-29&{REG}&sinceTimePeriod=2022"),
}


def estados(b):
    """{(geo, año)} con cada marca: 'b' es un cambio de método y 'u' un dato poco fiable por muestra pequeña."""
    d = json.loads(b)
    marcas = defaultdict(set)
    n_geo, n_t = d["size"][d["id"].index("geo")], d["size"][-1]
    exige(d["id"][-2:] == ["geo", "time"], "Eurostat ha cambiado el orden de las dimensiones")
    g, t = ({p: c for c, p in d["dimension"][x]["category"]["index"].items()} for x in ("geo", "time"))
    for k, s in d.get("status", {}).items():
        k = int(k)
        for letra in s:
            marcas[letra].add((g[k // n_t % n_geo], int(t[k % n_t])))
    return marcas


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(4) as ex:
        crudo = dict(zip(CONSULTAS, ex.map(lambda k: bajar(EURO.format(*CONSULTAS[k]), f"edu_{k}.json", cache), CONSULTAS)))
    D, M = {k: list(euro(b)) for k, b in crudo.items()}, {k: estados(b) for k, b in crudo.items()}

    def tabla(k, **f):
        """{año: {geo: valor}}"""
        t = defaultdict(dict)
        for c, v in D[k]:
            if all(c[a] == b for a, b in f.items()):
                t[int(c["time"])][c["geo"]] = v
        return t

    def serie(que, meses, *tablas, geos=("ES",)):
        """Una fila por año, sin huecos, con cada tabla y país pedidos; el primer dato no puede faltar."""
        s = [[a, *(t[a].get(g) for t in tablas for g in geos)] for a in sorted(tablas[0]) if "ES" in tablas[0][a]]
        exige([x[0] for x in s] == list(range(s[0][0], s[-1][0] + 1)), f"faltan años en {que}")
        exige(all(v is not None for x in s for v in x), f"faltan datos en {que}")
        fresco(f"{s[-1][0]}-12", que, meses)
        return s
    rupturas = lambda k: sorted(a for g, a in M[k]["b"] if g == "ES")
    DOS = ("ES", "EU27_2020")

    T = {"aban": tabla("aban", sex="T"), "sup": tabla("nivel", isced11="ED5-8"), "nini": tabla("nini"), "joven": tabla("joven"), "sobre": tabla("sobre"), "pib": tabla("gasto", unit="PC_GDP")}
    ab = serie("el abandono temprano", 18, T["aban"], tabla("aban", sex="M"), tabla("aban", sex="F"), geos=DOS)
    exige(all(min(x[3], x[5]) <= x[1] <= max(x[3], x[5]) for x in ab), "el abandono total no queda entre el de hombres y mujeres")
    niv = serie("el nivel de estudios", 18, *(tabla("nivel", isced11=i) for i in ("ED0-2", "ED3_4", "ED5-8")))
    exige(all(abs(sum(x[1:]) - 100) < .3 for x in niv), "los niveles de estudios no suman 100 %")
    paro = serie("el paro según estudios", 18, *(tabla("paro", isced11=i) for i in ("ED0-2", "ED3_4", "ED5-8")))
    gasto = serie("el gasto en educación", 30, tabla("gasto", unit="MIO_EUR"), T["pib"])
    exige(all(30000 < x[1] < 150000 and 3 < x[2] < 7 for x in gasto), "el gasto en educación no es verosímil")

    pisa = {"campos": ["año", *PISA.values()]}
    t = {m: tabla("pisa", field=m) for m in PISA}
    for g, n in (("ES", "espana"), ("EU27_2020", "ue")):
        pisa[n] = [[a, *(t[m][a].get(g) for m in PISA)] for a in sorted(set().union(*t.values())) if any(g in t[m][a] for m in PISA)]
    up = pisa["espana"][-1]
    exige(up[0] == pisa["ue"][-1][0] and all(v is not None and 5 < v < 70 for v in up[1:]), "faltan materias en el último PISA")
    fresco(f"{up[0]}-12", "PISA", 60)

    # Alumnado: público y privado (con los concertados) suman el total, y los niveles, el conjunto
    al = defaultdict(dict)
    for k in ("alumnos", "fp"):
        for c, v in D[k]:
            al[int(c["time"]), c["isced11"]][c["sector"]] = v
    anios = sorted({a for a, _ in al})
    for (a, i), x in al.items():
        exige(set(x) == {"TOT_SEC", "PUB", "PRV"} and x["PUB"] + x["PRV"] == x["TOT_SEC"], f"público y privado no suman el alumnado de {i} en {a}")
    exige(anios == list(range(anios[0], anios[-1] + 1)), "faltan cursos en el alumnado")
    for a in anios:
        exige(sum(al[a, i]["TOT_SEC"] for i in NIVELES) == al[a, "ED0-8"]["TOT_SEC"], f"los niveles no suman el alumnado de {a}")
    fresco(f"{anios[-1]}-06", "el alumnado", 24)
    suma = lambda a, s, *ni: sum(al[a, i][s] for i in ni)
    A = anios[-1]
    alumnado = {"curso": A, "total": al[A, "ED0-8"]["TOT_SEC"], "niveles": [[n, al[A, i]["TOT_SEC"], al[A, i]["PUB"], al[A - 5, i]["TOT_SEC"]] for i, n in NIVELES.items()],
                "fp": [[a, al[a, "ED35"]["TOT_SEC"], al[a, "ED5"]["TOT_SEC"], suma(a, "PRV", "ED35", "ED5")] for a in anios],
                "universidad": [[a, suma(a, "PUB", "ED6", "ED7", "ED8"), suma(a, "PRV", "ED6", "ED7", "ED8")] for a in anios]}

    # Comunidades: el último año de cada indicador; las marcadas como poco fiables se señalan
    REGIO, fechas, dudosos, col = ("r_aban", "r_sup", "r_joven", "r_nini"), [], [], []
    for k, nac in zip(REGIO, ("aban", "sup", "joven", "nini")):
        r = tabla(k)
        a = max(x for x in r if "ES" in r[x])
        fresco(f"{a}-12", f"el desglose por comunidades ({k})", 18)
        exige(len(r[a]) >= len(NUTS) - 2, f"faltan comunidades en {k}")
        exige(abs(r[a]["ES"] - T[nac][a]["ES"]) < .2, f"el total de {k} no coincide con la serie nacional")
        fechas.append(a)
        dudosos.append([NUTS[g] for g, y in sorted(M[k]["u"]) if y == a])
        col.append(r[a])
    comunidades = {"campos": ["comunidad", "abandono %", "estudios superiores %", "paro juvenil %", "ni estudian ni trabajan %"], "fechas": fechas, "poco_fiables": dudosos,
                   "datos": [[n, *(c.get(g) for c in col)] for g, n in NUTS.items()]}

    # Países: último año con dato de España y de la UE en cada indicador
    IND = [("abandono %", T["aban"]), ("estudios superiores %", T["sup"]), ("ni estudian ni trabajan %", T["nini"]), ("paro juvenil %", T["joven"]), ("sobrecualificación %", T["sobre"]), ("bajo nivel en matemáticas %", t["EF461"]), ("gasto % PIB", T["pib"])]
    ult = [max(a for a in x if set(DOS) <= set(x[a])) for _, x in IND]
    for a, (n, _) in zip(ult, IND):
        fresco(f"{a}-12", n, 60 if "matem" in n else 30)
    paises = {"campos": ["país", *(n for n, _ in IND)], "fechas": ult, "datos": [[n, *(x[a].get(g) for a, (_, x) in zip(ult, IND))] for g, n in PAISES.items()]}

    datos = {"abandono": {"campos": ["año", "España", "UE", "hombres España", "hombres UE", "mujeres España", "mujeres UE"], "rupturas": rupturas("aban"), "serie": ab},
             "nivel": {"campos": ["año", "ESO o menos", "Bachillerato o FP media", "FP superior o universidad"], "serie": niv},
             "ninis": {"campos": ["año", "España", "UE"], "rupturas": rupturas("nini"), "serie": serie("los ninis", 18, T["nini"], geos=DOS)},
             "paro_juvenil": {"campos": ["año", "España", "UE"], "serie": serie("el paro juvenil", 18, T["joven"], geos=DOS)},
             "paro_estudios": {"campos": ["año", "ESO o menos", "Bachillerato o FP media", "FP superior o universidad"], "serie": paro},
             "pisa": pisa, "alumnado": alumnado, "gasto": {"campos": ["año", "millones de euros", "% del PIB"], "serie": gasto}, "comunidades": comunidades, "paises": paises, "gobiernos": gobiernos()}
    datos = json.loads(json.dumps(datos))
    previo = json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {}
    previo.pop("generado", None)
    if previo == datos:
        print("Sin cambios.")
        return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    for k, v in datos.items():
        if k != "gobiernos":
            print(k, json.dumps(v, ensure_ascii=False)[-900:])


if __name__ == "__main__":
    main()
