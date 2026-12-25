#!/usr/bin/env python3
"""Brújula: trabajadores afiliados, autónomos y paro en España → brujula/data/trabajadores.json.

Fuentes (todas oficiales):
  - TGSS (Seguridad Social)  Afiliados medios: serie mensual por regímenes desde 2001 y detalle por sexo, edad,
                             comunidad y sector del último mes (Excel de la página EST291)
  - SEPE   Paro registrado mensual desde 2001 (evolparoseries2001.xls y evolparoseries.xls) y por edad
  - INE    EPA: 65349 (tasas de empleo y paro) y 65132 (ocupados por tipo de contrato y jornada), desde 2002

Para que la serie por regímenes sea continua, los autónomos del campo se cuentan siempre como autónomos (hasta 2007
estaban en el Régimen Agrario) y los asalariados del campo y las empleadas de hogar se siguen aparte aunque desde 2012
sean sistemas especiales del Régimen General.

Antes de escribir comprueba que las sumas cuadran con los totales oficiales; si no, termina con error.
El JSON solo se escribe si cambia algún dato.
Uso (raíz del repo): python3 scripts/brujula/build_trabajadores.py [--cache CARPETA]   (descarga unos 10 MB)
Después: python3 scripts/brujula/build_fichas.py --solo trabajadores
Necesita openpyxl y xlrd. Lo ejecuta cada día laborable .github/workflows/brujula-trabajadores.yml.
"""
import csv
import html
import io
import json
import re
import sys
import urllib.request
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import openpyxl
import xlrd

RAIZ = Path(__file__).resolve().parents[2]
OUT = RAIZ / "brujula/data/trabajadores.json"
UA = {"User-Agent": "Mozilla/5.0 (compatible; brujula-bot)"}
TGSS = "https://www.seg-social.es"
EST291 = TGSS + "/wps/portal/wss/internet/EstadisticasPresupuestosEstudios/Estadisticas/EST8/EST10/EST290/EST291"
SEPE = "https://www.sepe.es/SiteSepe/contenidos/que_es_el_sepe/estadisticas/datos_avance/xls/empleo/{}.xls"
INE = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{}.csv"
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
CCAA = {"Andalucía": (4, 11, 14, 18, 21, 23, 29, 41), "Aragón": (22, 44, 50), "Asturias": (33,), "Baleares": (7,), "Canarias": (35, 38), "Cantabria": (39,),
        "Castilla y León": (5, 9, 24, 34, 37, 40, 42, 47, 49), "Castilla-La Mancha": (2, 13, 16, 19, 45), "Cataluña": (8, 17, 25, 43),
        "Comunitat Valenciana": (3, 12, 46), "Extremadura": (6, 10), "Galicia": (15, 27, 32, 36), "Comunidad de Madrid": (28,), "Región de Murcia": (30,),
        "Navarra": (31,), "País Vasco": (1, 20, 48), "La Rioja": (26,), "Ceuta": (51,), "Melilla": (52,)}
PROV = {p: c for c, ps in CCAA.items() for p in ps}
SECTOR = {"A": "Agricultura, ganadería y pesca", "B": "Industrias extractivas", "C": "Industria manufacturera", "D": "Energía", "E": "Agua y residuos", "F": "Construcción",
          "G": "Comercio", "H": "Transporte y almacenamiento", "I": "Hostelería", "J": "Edición, radio, televisión y contenidos", "K": "Telecomunicaciones e informática",
          "L": "Finanzas y seguros", "M": "Actividades inmobiliarias", "N": "Actividades profesionales y técnicas", "O": "Actividades administrativas y auxiliares",
          "P": "Administración pública y defensa", "Q": "Educación", "R": "Sanidad y servicios sociales", "S": "Arte, deporte y entretenimiento", "T": "Otros servicios",
          "U": "Hogares como empleadores", "V": "Organismos internacionales"}


def exige(cond, msg):
    if not cond:
        raise SystemExit("COMPROBACIÓN FALLIDA: " + msg)


def bajar(url, nombre, cache):
    f = cache / nombre if cache else None
    if f and f.exists():
        return f.read_bytes()
    for intento in range(3):
        try:
            b = urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120).read()
            break
        except Exception as e:  # noqa: BLE001 - red: se reintenta
            if intento == 2:
                raise SystemExit(f"No se pudo descargar {url}: {e}")
    if f:
        f.write_bytes(b)
    return b


def excel(b):
    return openpyxl.load_workbook(io.BytesIO(b), data_only=True, read_only=True)


def siguiente(m):
    a, n = int(m[:4]), int(m[5:])
    return f"{a + n // 12}-{n % 12 + 1:02d}"


def continua(meses, que):
    exige(all(siguiente(a) == b for a, b in zip(meses, meses[1:])), f"faltan meses en la serie de {que}")


# ---------------------------------------------------------------- Afiliación
def serie_afiliacion(b):
    """[mes, total, general, autónomos, agrario por cuenta ajena, hogar, mar y carbón]"""
    filas = [list(r[:15]) for r in excel(b).worksheets[0].iter_rows(values_only=True)]
    cab = " ".join(str(c) for r in filas[1:3] for c in r if c)
    exige(re.sub(r"\s+", " ", str(filas[1][13])).strip() == "TOTAL SISTEMA" and "Autónomos (4)" in str(filas[2][4]) and "Hogar (3)" in str(filas[2][3]), "la TGSS ha cambiado las columnas: " + cab)
    out = []
    for r in filas[3:]:
        m = re.match(r"([A-Za-z]+)\s+(\d{4})$", str(r[0] or "").strip())
        if not m or not r[13]:
            continue
        v = [x if isinstance(x, (int, float)) else 0 for x in r]
        mes = f"{m[2]}-{MESES.index(m[1].lower()) + 1:02d}"
        partes = [v[1], v[4] + v[5] + v[12], v[2] + v[11], v[3] + v[9] + v[10], v[6] + v[7] + v[8]]
        exige(abs(sum(partes) - v[13]) < 5,  # la TGSS descuadra 3 personas en julio de 2013
              f"los regímenes de {mes} no suman el total")
        out.append([mes, *(round(x) for x in (v[13], *partes))])
    continua([x[0] for x in out], "afiliación")
    return out


def tabla(libro, hoja, columnas):
    it = libro[hoja].iter_rows(values_only=True)
    cab = [str(c) for c in next(it)[:len(columnas)]]
    exige(cab == columnas, f"la hoja {hoja} ha cambiado: {cab}")
    return (r for r in it if r[0])


def por_ccaa(libro, periodo):
    d = defaultdict(lambda: [0, 0])  # total, autónomos
    for r in tabla(libro, "Tabla_3_6", ["PERIODO", "PROVINCIA", "DesReg_RETA_SETA", "Descripcion_Sexo", "AUXILIAR", "SALDOS"]):
        if str(r[0]) == periodo:
            x = d[PROV[int(r[1])]]
            x[0] += r[5]
            x[1] += r[5] if "AUTONOMOS" in r[2] else 0
    return d


def detalle(b_act, b_prev, serie):
    mes = serie[-1][0]
    per, prev = mes.replace("-", ""), f"{int(mes[:4]) - 1}{mes[5:]}"
    tot = {x[0]: x for x in serie}
    act = excel(b_act)
    edad = defaultdict(lambda: {"Varón": 0, "Mujer": 0})
    aut = {"Varón": 0, "Mujer": 0}
    for r in tabla(act, "Tabla_1_5", ["PERIODO", "Descripcion_Sexo", "TramoEdad", "AUXILIAR", "DesRegimen", "SALDOS"]):
        if str(r[0]) == per and r[1] in aut:
            edad[r[2]][r[1]] += r[5]
            if "AUTONOMOS" in r[4]:
                aut[r[1]] += r[5]
    total = tot[mes][1]
    exige(abs(sum(sum(x.values()) for x in edad.values()) / total - 1) < 0.001, "las edades no suman el total")
    exige(abs(sum(aut.values()) / tot[mes][3] - 1) < 0.001, "los autónomos por sexo no suman el total")
    # «Entre 16 y 19 años» → «16-19»; «Mas de 64 años» → «65 o más»; los «no consta» no se muestran
    tramos = [["65 o más" if e.lower().startswith("m") else "-".join(re.findall(r"\d+", e)), round(x["Varón"]), round(x["Mujer"])] for e, x in edad.items() if re.search(r"\d", e)]
    tramos.sort(key=lambda x: int(x[0][:2]))
    exige(len(tramos) == 11, f"tramos de edad inesperados: {[x[0] for x in tramos]}")

    ca, cp = por_ccaa(act, per), por_ccaa(excel(b_prev) if prev[:4] != per[:4] else act, prev)
    mes_prev = f"{prev[:4]}-{prev[4:]}"
    for c, m in ((ca, mes), (cp, mes_prev)):
        exige(abs(sum(x[0] for x in c.values()) / tot[m][1] - 1) < 0.001, f"las comunidades de {m} no suman el total")

    sec = []
    for hoja in ("4.ACTIVIDADES PROVINCIA RG+RETA", "4. ACTIVIDADES PROVINCIA(RETA)"):
        filas = [[c for c in r if c is not None] for r in act[hoja].iter_rows(values_only=True, max_row=16)]
        exige(any(r and str(r[0]).strip().lower() == f"{MESES[int(mes[5:]) - 1]} {mes[:4]}" for r in filas), f"la hoja {hoja} no es de {mes}")
        letras = next(r for r in filas if r and r[0] == "A")
        exige(letras[:len(SECTOR)] == list(SECTOR) and letras[len(SECTOR):] in ([], [0]), f"las secciones CNAE han cambiado: {letras}")  # 0: actividad sin registrar
        nums = next(r for r in filas if r and str(r[0]).startswith("TOTAL") and len(r) > 20 and isinstance(r[1], (int, float)))
        exige(abs(sum(nums[2:]) / nums[1] - 1) < 0.001, f"los sectores no suman el total ({hoja})")
        sec.append(nums)
    exige(abs(sec[1][1] / tot[mes][3] - 1) < 0.001, "los autónomos por sector no suman el total")
    return {
        "edad_campos": ["edad", "hombres", "mujeres"], "edad": tramos, "sexo": {"h": sum(x[1] for x in tramos), "m": sum(x[2] for x in tramos)},
        "autonomos_sexo": {"h": round(aut["Varón"]), "m": round(aut["Mujer"])},
        "ccaa": sorted(({"n": c, "t": round(ca[c][0]), "aut": round(ca[c][1]), "hace1": round(cp[c][0]), "aut_hace1": round(cp[c][1])} for c in CCAA), key=lambda x: -x["t"]),
        "sectores_campos": ["sector", "total", "autónomos"], "sectores_total": round(sec[0][1]),
        "sectores": sorted(([SECTOR[k], round(sec[0][i + 2]), round(sec[1][i + 2])] for i, k in enumerate(SECTOR)), key=lambda x: -x[1])}


# ---------------------------------------------------------------- Paro registrado
def libro_sepe(b):
    b = bytearray(b)
    if b[28:30] == b"\xff\xff":  # algunos Excel del SEPE traen mal la marca de orden de bytes de la cabecera
        b[28:30] = b"\xfe\xff"
    return xlrd.open_workbook(file_contents=bytes(b))


def filas_mes(hoja, n):
    """{mes: primeros n valores}. Se guía por el año y el nombre del mes: los códigos de 2011 y 2012 faltan o están mal en el Excel."""
    d, anio = {}, None
    for i in range(hoja.nrows):
        r = [c for c in hoja.row_values(i) if c != ""]
        if r and (m := re.match(r"(20\d\d)(\.0| \(\d\))?$", str(r[0]).strip())):  # 2017.0 o «2008 (1)»
            anio = int(m[1])
        k = next((j for j, c in enumerate(r[:3]) if str(c).strip().lower() in MESES), None)
        if k is None or anio is None or len(r) < k + 1 + n:
            continue
        mes = f"{anio}-{MESES.index(r[k].strip().lower()) + 1:02d}"
        exige(mes not in d, f"mes repetido en el SEPE: {mes}")
        d[mes] = [round(x) for x in r[k + 1:k + 1 + n]]
    return d


def paro(viejo, nuevo, edades):
    s, x = {}, {}
    for b in (viejo, nuevo):
        w = libro_sepe(b)
        s.update(filas_mes(w.sheet_by_name("Sectores"), 6))
        x.update(filas_mes(w.sheet_by_name("Sexo y Edad"), 9))
    exige(s.keys() == x.keys(), "las dos hojas del SEPE no tienen los mismos meses")
    serie = []
    for m in sorted(s):
        exige(s[m][0] == x[m][0] == x[m][1] + x[m][2] and abs(sum(s[m][1:]) - s[m][0]) <= 5, f"el paro de {m} no suma el total")
        serie.append([m, x[m][0], x[m][1], x[m][2], x[m][3]])
    continua([r[0] for r in serie], "paro")
    u = serie[-1]
    h = libro_sepe(edades).sheet_by_index(0)
    filas = [[c for c in h.row_values(i) if c != ""] for i in range(h.nrows)]
    exige(any(f"{MESES[int(u[0][5:]) - 1]} de {u[0][:4]}" in str(r[0]).lower() for r in filas if r), "el paro por edad no es del último mes")
    cab = next(r for r in filas if r and r[0] == "TOTAL EDAD")
    exige(len(cab) == 6, f"los grupos de edad del SEPE han cambiado: {cab}")
    nums = next(r for r in filas if r and r[0] == "TOTAL SECTORES")[2:]
    exige(round(nums[0]) == u[1] == round(sum(nums[1:])), "el paro por edad no suma el total")
    return {"fecha": u[0], "campos": ["mes", "total", "hombres", "mujeres", "menores de 25"], "serie": serie,
            "sectores": [[n, v] for n, v in zip(("Agricultura", "Industria", "Construcción", "Servicios", "Sin empleo anterior"), s[u[0]][1:])],
            "edad": [[n, round(v)] for n, v in zip(("Menos de 20", "20-24", "25-29", "30-44", "45 o más"), nums[1:])]}


# ---------------------------------------------------------------- EPA
def epa(t_tasas, t_contratos):
    num = lambda s: float(s.replace(".", "").replace(",", ".")) if s.strip() not in ("", "..") else None
    leer = lambda b: csv.DictReader(io.StringIO(b.decode("utf-8-sig")), delimiter=";")
    d = defaultdict(dict)
    for r in leer(t_tasas):
        if r["Sexo"] == "Ambos sexos" and r["Provincias"] == "Total Nacional":
            d[r["Periodo"]][r["Tasas"]] = num(r["Total"])
    for r in leer(t_contratos):
        if r["Sexo"] == "Ambos sexos":
            d[r["Periodo"]][(r["Tipo de jornada"], r["Tipo de contrato o relación laboral"])] = num(r["Total"])
    serie = []
    for p in sorted(d):
        x = d[p]
        oc, asal, temp = x[("Total", "Total")], x[("Total", "Total asalariados")], x[("Total", "Asalariados con contrato temporal")]
        exige(abs(asal + x[("Total", "No asalariados")] - oc) < 1, f"EPA {p}: asalariados y no asalariados no suman los ocupados")
        serie.append([p, round(oc * 1000), x["Tasa de empleo de la población"], x["Tasa de paro de la población"], round(temp / asal * 100, 2), round(x[("Jornada a tiempo parcial", "Total")] / oc * 100, 2)])
    exige(all(None not in r for r in serie), "faltan datos en la EPA")
    return {"fecha": serie[-1][0], "campos": ["trimestre", "ocupados", "tasa de empleo", "tasa de paro", "% de asalariados con contrato temporal", "% de ocupados a tiempo parcial"], "serie": serie}


def gobiernos():  # misma regla que build_empleo_publico.py
    g = json.loads((RAIZ / "atalaya/data/gobiernos.json").read_text(encoding="utf8"))
    relevo = {2004: 2004.3, 2011: 2011.95, 2018: 2018.45}
    return [{"presidente": p["presidente"], "partido": p["partido"], "desde": relevo.get(p["desde"], p["desde"]), "hasta": relevo.get(p["hasta"], p["hasta"]) if p["hasta"] else 2100,
             "color": g["colorPartido"].get(p["partido"], "#94a3b8")} for p in g["periodos"] if p["hasta"] is None or p["hasta"] >= 2001]


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    enlaces = [html.unescape(h) for h in re.findall(r'href="([^"]+\.xlsx[^"]*)"', bajar(EST291, "est291.html", cache).decode("utf8", "replace"))]
    u_serie = next((h for h in enlaces if "19_Serie" in h), None)
    anuales = {int(m[1]): h for h in enlaces if (m := re.search(r"/Afiliaci%C3%B3n\+(20\d\d)", h))}
    exige(u_serie and len(anuales) >= 2, "no se encuentran los Excel de afiliados medios en la página de la TGSS")
    ult = max(anuales)
    pedidos = {"serie": (TGSS + u_serie, "serie.xlsx"), "act": (TGSS + anuales[ult], f"{ult}.xlsx"), "prev": (TGSS + anuales[ult - 1], f"{ult - 1}.xlsx"),
               "p1": (SEPE.format("evolparoseries2001"), "paro2001.xls"), "p2": (SEPE.format("evolparoseries"), "paro.xls"), "p3": (SEPE.format("parosectorsexoedad"), "paroedad.xls"),
               "e1": (INE.format(65349), "65349.csv"), "e2": (INE.format(65132), "65132.csv")}
    with ThreadPoolExecutor(4) as ex:
        b = dict(zip(pedidos, ex.map(lambda x: bajar(*x, cache), pedidos.values())))
    serie = serie_afiliacion(b["serie"])
    exige(int(serie[-1][0][:4]) == ult, "la serie y el detalle de afiliación son de años distintos")
    datos = json.loads(json.dumps({
        "afiliacion": {"fecha": serie[-1][0], "campos": ["mes", "total", "régimen general", "autónomos", "agrario (asalariados)", "empleadas de hogar", "mar y carbón"],
                       "serie": serie, **detalle(b["act"], b["prev"], serie)},
        "paro": paro(b["p1"], b["p2"], b["p3"]), "epa": epa(b["e1"], b["e2"]), "gobiernos": gobiernos(),
        "fuentes": {"afiliacion": "Tesorería General de la Seguridad Social, afiliados medios en alta", "paro": "SEPE, paro registrado",
                    "epa": "INE, Encuesta de Población Activa (tablas 65349 y 65132)", "url_afiliacion": EST291}}))
    if OUT.exists():
        previo = json.loads(OUT.read_text(encoding="utf8"))
        previo.pop("generado", None)
        if previo == datos:
            print("Sin cambios.")
            return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print("afiliación", serie[-1], "· paro", datos["paro"]["serie"][-1], "· EPA", datos["epa"]["serie"][-1])


if __name__ == "__main__":
    main()
