#!/usr/bin/env python3
"""Brújula: población, causas de muerte y virus en España → brujula/data/poblacion.json y mortalidad.json.

Fuentes (todas oficiales):
  - INE 56934  Población residente por fecha, sexo y edad (desde 1971)
  - INE 56936  Población residente por fecha, sexo, edad y nacionalidad (desde 2002)
  - INE 6566   Nacimientos y defunciones (desde 1992)
  - INE 7947   Defunciones por causas (lista reducida), sexo y edad (desde 1980)
  - INE 62277  Estimación mensual de defunciones (desde 2009)
  - Eurostat demo_mlexpec  Esperanza de vida al nacer

Antes de escribir comprueba que las sumas cuadran con los totales oficiales; si no, termina con error.
Uso (raíz del repo): python3 scripts/brujula/build_poblacion.py [--cache CARPETA]   (descarga unos 60 MB)
Después: python3 scripts/brujula/build_fichas.py --solo poblacion
El INE publica la población cada trimestre y las causas de muerte definitivas en diciembre: actualizar ESTADO entonces.
"""
import csv
import io
import json
import re
import sys
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "brujula/data"
INE = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{}.csv"
EVO = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_mlexpec?geo=ES&age=Y_LT1"
ESTADO = {"2025": "definitivos, publicados por el INE el 21 de diciembre de 2026"}  # último año de causas de muerte
TODAS = "001-102"
MESES = {"enero": "01", "abril": "04", "julio": "07", "octubre": "10"}
GRUPOS = [f"{a}-{a + 4}" for a in range(0, 85, 5)] + ["85+"]
CONT = {"País de la UE27_2020 sin España": "Unión Europea", "País de Europa menos UE27_2020": "Resto de Europa", "De Africa": "África",
        "De América del Norte": "América del Norte", "De Centro América y Caribe": "Centroamérica y Caribe", "De Sudamérica": "Sudamérica",
        "De Asia": "Asia", "De Oceanía": "Oceanía"}
NO_PAIS = {"Total", "Española", "Extranjera", "Apátridas", "País de la UE28 sin España", "País de Europa menos UE28", *CONT}
CAP = {"001-008": "Infecciosas y parasitarias", "009-041": "Tumores", "042-043": "Sangre e inmunidad", "044-045": "Endocrinas y metabólicas",
       "046-049": "Trastornos mentales", "050-052": "Sistema nervioso", "053-061": "Sistema circulatorio", "062-067": "Sistema respiratorio",
       "068-072": "Sistema digestivo", "073": "Piel", "074-076": "Huesos y músculos", "077-080": "Sistema genitourinario", "081": "Embarazo y parto",
       "082": "Periodo perinatal", "083-085": "Malformaciones congénitas", "086-089": "Causas mal definidas", "090-102": "Causas externas"}
VIRUS = {"covid": ["00A", "00B", "00C"], "gripe": ["062"], "hepatitis": ["005"], "vih": ["006", "007"], "neumonia": ["063"]}
CORTO = {"062": "Gripe", "046": "Demencias y otros trastornos mentales orgánicos", "018": "Tumor maligno de tráquea, bronquios y pulmón", "059": "Enfermedades cerebrovasculares (ictus)",
         "064": "Enfermedades crónicas de las vías respiratorias inferiores (EPOC)", "036": "Linfomas y otros tumores de la sangre, excepto leucemia", "014": "Tumor maligno del hígado"}
RESIDUAL = re.compile(r"^(otr[oa]s?|resto|tumores? malignos? de sitios mal)\b", re.I)


def num(s):
    s = (s or "").strip()
    return int(s.replace(".", "")) if s and s not in ("..", ".") else None


def bajar(url, nombre, cache):
    f = cache / nombre if cache else None
    if f and f.exists():
        return f.read_bytes().decode("utf-8-sig")
    for intento in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; brujula-bot)"}), timeout=120).read()
            break
        except Exception as e:  # noqa: BLE001 - red: se reintenta
            if intento == 2:
                raise SystemExit(f"No se pudo descargar {url}: {e}")
    if f:
        f.write_bytes(b)
    return b.decode("utf-8-sig")


def filas(txt):
    return csv.DictReader(io.StringIO(txt), delimiter=";")


def fecha(p):  # «1 de enero de 2026» -> 2026-01-01
    _, _, mes, _, anio = p.split()
    return f"{anio}-{MESES[mes]}-01"


def exige(cond, msg):
    if not cond:
        raise SystemExit("COMPROBACIÓN FALLIDA: " + msg)


def poblacion(t_edad, t_nac, t_mnp, t_ev):
    tot, edad = defaultdict(dict), defaultdict(dict)
    for r in filas(t_edad):
        v = num(r["Total"])
        if v is None:
            continue
        d, s, e = fecha(r["Periodo"]), r["Sexo"][0], r["Edad simple"]
        if e == "Todas las edades":
            tot[d][s] = v
        elif d.endswith("-01-01"):
            edad[(d, s)][e] = v
    serie = [[d, tot[d]["T"], tot[d]["H"], tot[d]["M"]] for d in sorted(tot)]
    ult = max(d for d in tot if d.endswith("-01-01"))

    def grupos(d, s):
        g = [0] * len(GRUPOS)
        x = edad[(d, s)]
        for e, v in x.items():
            m = re.match(r"(\d+) años?$|(\d+) y más", e)
            a = int(m[1] or m[2])
            if a < 85:
                g[a // 5] += v
        g[-1] = x.get("85 y más años") or sum(v for e, v in x.items() if int(re.match(r"\d+", e)[0]) >= 85)
        exige(abs(sum(g) - tot[d][s]) <= tot[d][s] / 1e5,  # redondeos del INE en años antiguos
              f"edades {d} {s}: {sum(g)} frente a {tot[d][s]}")
        return g
    eneros = [d for d in sorted(tot) if d.endswith("-01-01")]
    piram, estructura = {}, []
    for d in eneros:
        h, m = grupos(d, "H"), grupos(d, "M")
        t = [a + b for a, b in zip(h, m)]
        estructura.append([int(d[:4]), round(sum(t[:3]) / sum(t) * 100, 2), round(sum(t[13:]) / sum(t) * 100, 2)])
        if d[:4] in ("1971", "1981", "1991", "2001", "2011", "2021") or d == ult:
            piram[d[:4]] = {"h": h, "m": m}

    nac = defaultdict(dict)
    for r in filas(t_nac):
        if r["Grupo quinquenal de edad"] == "Todas las edades" and r["Periodo"].startswith("1 de enero"):
            nac[r["Nacionalidad"]][(int(r["Periodo"][-4:]), r["Sexo"][0])] = num(r["Total"])
    anios = sorted({a for a, _ in nac["Extranjera"]})
    an = anios[-1]
    exige(nac["Total"][(an, "T")] == nac["Española"][(an, "T")] + nac["Extranjera"][(an, "T")], "españoles + extranjeros no suman el total")
    exige(nac["Total"][(an, "T")] == tot[f"{an}-01-01"]["T"], "las dos tablas de población no coinciden")
    cont = {CONT[k]: nac[k][(an, "T")] for k in CONT}
    exige(abs(sum(cont.values()) + nac["Apátridas"][(an, "T")] - nac["Extranjera"][(an, "T")]) <= 5, "los continentes no suman los extranjeros")
    paises = [k for k in nac if k not in NO_PAIS and not k.startswith("Otro") and nac[k].get((an, "T"))]
    paises.sort(key=lambda k: -nac[k][(an, "T")])

    mnp = defaultdict(dict)
    for r in filas(t_mnp):
        c, v = r["Conceptos Demográficos"], num(r["Total"])
        if v is not None and c in ("Nacimiento", "Defunción"):
            mnp[int(r["Periodo"])][c[0]] = v
    ev = json.loads(t_ev)
    ix, tm = ev["dimension"]["sex"]["category"]["index"], ev["dimension"]["time"]["category"]["index"]
    exige([k for k, n in zip(ev["id"], ev["size"]) if n > 1] == ["sex", "time"], "Eurostat ha cambiado la forma de demo_mlexpec")
    vida = [[int(a), *[ev["value"].get(str(ix[s] * len(tm) + i)) for s in ("T", "M", "F")]] for a, i in sorted(tm.items())]
    return tot, {
        "fecha": ult, "campos_serie": ["fecha", "total", "hombres", "mujeres"], "serie": serie,
        "grupos_edad": GRUPOS, "piramide": piram, "estructura_campos": ["año", "% menores de 15", "% de 65 y más"], "estructura": estructura,
        "nacionalidad": {
            "campos": ["año", "extranjeros", "% de la población"],
            "serie": [[a, nac["Extranjera"][(a, "T")], round(nac["Extranjera"][(a, "T")] / nac["Total"][(a, "T")] * 100, 2)] for a in anios],
            "continentes": cont,
            "paises": [{"n": k, "t": nac[k][(an, "T")], "h": nac[k][(an, "H")], "m": nac[k][(an, "M")],
                        "hace1": nac[k].get((an - 1, "T")), "hace10": nac[k].get((an - 10, "T")),
                        "serie": [nac[k].get((a, "T")) for a in anios]} for k in paises[:20]]},
        "movimiento_campos": ["año", "nacimientos", "defunciones"], "movimiento": [[a, x["N"], x["D"]] for a, x in sorted(mnp.items()) if len(x) == 2],
        "esperanza_campos": ["año", "total", "hombres", "mujeres"], "esperanza": [x for x in vida if x[1] is not None],
        "fuentes": {"poblacion": "INE, Estadística Continua de Población (tablas 56934 y 56936)", "movimiento": "INE, Movimiento Natural de la Población (tabla 6566)",
                    "esperanza": "Eurostat, demo_mlexpec"}}


def mortalidad(t_causas, t_mes, tot):
    dat, nombre, edades = {}, {}, []
    for r in filas(t_causas):
        c = re.match(r"\d\d[\dA-C](-\d{3})?", r["Causa de muerte"])[0]
        if c not in nombre:
            nombre[c] = r["Causa de muerte"][len(c):].strip()
        if r["Edad"] not in edades:
            edades.append(r["Edad"])
        dat[(c, r["Sexo"][0], r["Edad"], int(r["Periodo"]))] = num(r["Total"]) or 0
    TE = edades[0]
    anios = sorted({k[3] for k in dat})
    an = anios[-1]
    v = lambda cs, s="T", e=TE, a=an: sum(dat[(c, s, e, a)] for c in ([cs] if isinstance(cs, str) else cs))
    for a in anios:
        exige(sum(v(c, a=a) for c in CAP) == v(TODAS, a=a), f"los capítulos de {a} no suman el total")
    for s in "TH":
        exige(sum(v(TODAS, s, e) for e in edades[1:]) == v(TODAS, s), f"las edades de {an} no suman el total ({s})")
    pob = lambda a: tot[f"{a}-07-01"]["T"]
    tasa = lambda n, a: round(n / pob(a) * 1e5, 2)

    simples = [c for c in nombre if "-" not in c and c not in VIRUS["covid"] and not RESIDUAL.match(nombre[c])]
    especificas = [(CORTO.get(c, nombre[c]), [c]) for c in simples] + [("COVID-19", VIRUS["covid"])]
    especificas.sort(key=lambda x: -v(x[1]))
    quinq = [e for e in edades[1:]]
    corte = {"Menos de 15": quinq[:4], "15-44": quinq[4:10], "45-64": quinq[10:14], "65-74": quinq[14:16], "75-84": quinq[16:18], "85 y más": quinq[18:]}
    exige(corte["15-44"][0].startswith("De 15") and corte["85 y más"][0].startswith("De 85"), f"grupos de edad inesperados: {corte}")
    mens = sorted([f"{r['Periodo'][:4]}-{r['Periodo'][5:]}", num(r["Total"])] for r in filas(t_mes)
                  if r["Total Nacional"] == "Total Nacional" and not r["Comunidades y Ciudades Autónomas"].strip() and r["Tipo de dato"] == "Dato base" and r["Total"].strip())
    return {
        "anio": an, "estado": ESTADO.get(str(an), "sin confirmar si son provisionales o definitivos"), "anios": anios,
        "total": {"t": [v(TODAS, a=a) for a in anios], "h": [v(TODAS, "H", a=a) for a in anios], "m": [v(TODAS, "M", a=a) for a in anios], "tasa": [tasa(v(TODAS, a=a), a) for a in anios]},
        "capitulos": sorted(({"n": CAP[c], "t": v(c), "h": v(c, "H"), "m": v(c, "M"), "serie": [v(c, a=a) for a in anios],
                              "edad": [sum(v(c, e=e) for e in es) for es in corte.values()]} for c in CAP), key=lambda x: -x["t"]),
        "edades": list(corte),
        "edad_total": [sum(v(TODAS, e=e) for e in es) for es in corte.values()],
        "especificas": [{"n": n[0].upper() + n[1:], "t": v(c), "h": v(c, "H"), "m": v(c, "M"), "hace1": v(c, a=an - 1), "hace10": v(c, a=an - 10)} for n, c in especificas[:20]],
        "virus": {k: {"serie": [v(c, a=a) for a in anios], "tasa": [tasa(v(c, a=a), a) for a in anios], "h": v(c, "H"), "m": v(c, "M"),
                      "edad": [sum(v(c, e=e) for e in es) for es in corte.values()]} for k, c in VIRUS.items()},
        "mensual_campos": ["mes", "defunciones"], "mensual": mens,
        # Hantavirus: no tiene código propio en la lista del INE. Datos del informe de cierre del CCAES.
        "hantavirus": {"casos": 13, "confirmados": 12, "fallecidos": 3, "casos_espana": 2, "fallecidos_espana": 0, "fecha": "2026-06-22",
                       "url": "https://www.sanidad.gob.es/areas/alertasEmergenciasSanitarias/alertasActuales/hantavirus/docs/20260622_informe_CIERRE_HANTAVIRUS.pdf"},
        "fuentes": {"causas": "INE, Estadística de Defunciones según la Causa de Muerte (tabla 7947)", "mensual": "INE, Estimación de defunciones (tabla 62277)",
                    "hantavirus": "Ministerio de Sanidad, CCAES, informe final del brote (22 de junio de 2026)"}}


def main():
    cache = Path(sys.argv[2]) if sys.argv[1:2] == ["--cache"] else None
    pet = [(INE.format(t), f"{t}.csv") for t in ("56934", "56936", "6566", "7947", "62277")] + [(EVO, "evo.json")]
    with ThreadPoolExecutor(3) as ex:
        t = list(ex.map(lambda p: bajar(*p, cache), pet))
    tot, pob = poblacion(t[0], t[1], t[2], t[5])
    mor = mortalidad(t[3], t[4], tot)
    exige(pob["movimiento"][-1][2] == mor["total"]["t"][-1] or pob["movimiento"][-1][0] != mor["anio"], "las defunciones de las dos tablas no coinciden")
    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for f, d in (("poblacion.json", pob), ("mortalidad.json", mor)):
        (OUT / f).write_text(json.dumps({"generado": ahora, **d}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(f"población {pob['fecha']}: {pob['serie'][-1]} · extranjeros {pob['nacionalidad']['serie'][-1]} · muertes {mor['anio']}: {mor['total']['t'][-1]}")


if __name__ == "__main__":
    main()
