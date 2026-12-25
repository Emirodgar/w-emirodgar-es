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
Primero mira la fecha de cada tabla (cabecera Last-Modified) y la compara con poblacion-tablas.json: si ninguna
ha cambiado, termina sin descargar nada. Los JSON de datos solo se escriben si cambia algún dato.
Uso (raíz del repo): python3 scripts/brujula/build_poblacion.py [--forzar] [--cache CARPETA]   (descarga unos 60 MB)
Después: python3 scripts/brujula/build_fichas.py --solo poblacion
Lo ejecuta cada día laborable .github/workflows/brujula-poblacion.yml.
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
from email.utils import parsedate_to_datetime
from pathlib import Path

OUT = Path(__file__).resolve().parents[2] / "brujula/data"
INE = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{}.csv"
UA = {"User-Agent": "Mozilla/5.0 (compatible; brujula-bot)"}
EVO = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/demo_mlexpec?geo=ES&age=Y_LT1"
TABLAS = ("56934", "56936", "6566", "7947", "62277")
# Años cuya condición de definitivos se ha comprobado a mano; para los demás, ver estado()
ESTADO = {"2025": "definitivos, publicados por el INE el 21 de diciembre de 2026"}
TODAS = "001-102"
NOMBRE_MES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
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


def estado(anio, modificada):
    """Los datos definitivos salen en diciembre del año siguiente; antes de esa fecha pueden ser provisionales."""
    if str(anio) in ESTADO:
        return ESTADO[str(anio)]
    a, m, d = (int(x) for x in modificada[:10].split("-"))
    return f"actualizados por el INE el {d} de {NOMBRE_MES[m - 1]} de {a}" + ("; pueden ser provisionales" if (a, m) < (anio + 1, 12) else "")


def fecha_tabla(t):
    for intento in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(INE.format(t), method="HEAD", headers=UA), timeout=60)
            return parsedate_to_datetime(r.headers["Last-Modified"]).isoformat()
        except Exception as e:  # noqa: BLE001 - red: se reintenta
            if intento == 2:
                raise SystemExit(f"No se pudo consultar la fecha de la tabla {t}: {e}")


def num(s):
    s = (s or "").strip()
    return int(s.replace(".", "")) if s and s not in ("..", ".") else None


def bajar(url, nombre, cache):
    f = cache / nombre if cache else None
    if f and f.exists():
        return f.read_bytes().decode("utf-8-sig")
    for intento in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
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
    # Último 1 de enero que está en las dos tablas: el INE puede publicar antes el total que las nacionalidades
    ult = max(d for d in tot if d.endswith("-01-01") and int(d[:4]) in {int(p[-4:]) for p in re.findall(r"1 de enero de \d{4}", t_nac)})
    eneros = [d for d in sorted(tot) if d.endswith("-01-01") and d <= ult]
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
    an = int(ult[:4])
    anios = [a for a in anios if a <= an]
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


def mortalidad(t_causas, t_mes, tot, modificada):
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
    pob = lambda a: (tot.get(f"{a}-07-01") or tot[f"{a}-01-01"])["T"]  # a 1 de julio; si aún no está publicada, a 1 de enero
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
        "anio": an, "estado": estado(an, modificada), "anios": anios,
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


def escribe(nombre, datos):
    """Escribe el JSON solo si cambia algún dato (la fecha de generación no cuenta)."""
    f = OUT / nombre
    datos = json.loads(json.dumps(datos))
    if f.exists():
        previo = json.loads(f.read_text(encoding="utf8"))
        previo.pop("generado", None)
        if previo == datos:
            return False
    ahora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    f.write_text(json.dumps({"generado": ahora, **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    return True


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    f_tablas = OUT / "poblacion-tablas.json"
    previas = json.loads(f_tablas.read_text(encoding="utf8")) if f_tablas.exists() else {}
    with ThreadPoolExecutor(3) as ex:
        t_ev = bajar(EVO, "evo.json", cache)
        tablas = {**dict(zip(TABLAS, ex.map(fecha_tabla, TABLAS))), "demo_mlexpec": json.loads(t_ev)["updated"]}
        nuevas = [k for k in tablas if tablas[k] != previas.get(k)]
        if not nuevas and "--forzar" not in sys.argv:
            print("Sin cambios en las tablas de origen.")
            return
        print("Tablas actualizadas:", ", ".join(nuevas) or "ninguna (forzado)")
        t = list(ex.map(lambda x: bajar(INE.format(x), f"{x}.csv", cache), TABLAS))
    tot, pob = poblacion(t[0], t[1], t[2], t_ev)
    mor = mortalidad(t[3], t[4], tot, tablas["7947"])
    # Las dos estadísticas se publican en fechas distintas: una puede ser provisional y la otra definitiva
    mnp = {a: d for a, _, d in pob["movimiento"]}.get(mor["anio"])
    exige(mnp is None or abs(mnp / mor["total"]["t"][-1] - 1) < 0.02, "las defunciones de las dos estadísticas difieren más de un 2 %")
    cambios = [n for n, d in (("poblacion.json", pob), ("mortalidad.json", mor)) if escribe(n, d)]
    f_tablas.write_text(json.dumps(tablas, indent=1) + "\n", encoding="utf8")
    print("Datos cambiados:", ", ".join(cambios) or "ninguno")
    print(f"población {pob['fecha']}: {pob['nacionalidad']['serie'][-1]} · muertes {mor['anio']}: {mor['total']['t'][-1]} ({mor['estado']}) · último mes {mor['mensual'][-1]}")


if __name__ == "__main__":
    main()
