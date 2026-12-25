#!/usr/bin/env python3
"""Brújula: población extranjera y su empleo en España → brujula/data/inmigracion.json.

Fuentes (todas oficiales):
  - INE 56944  Población por sexo, comunidad, nacionalidad y país de nacimiento (desde 2002)
  - TGSS       Afiliados medios extranjeros por mes, comunidad, país y régimen desde 2022 (Excel de la página EST292)
  - INE EPA    65336 (tasa de paro por nacionalidad) y 65112 (ocupados por nacionalidad), desde 2002
  - brujula/data/poblacion.json (nacionalidades) y trabajadores.json (total de afiliados, para calcular porcentajes)

Antes de escribir comprueba que las sumas cuadran con los totales oficiales; si no, termina con error.
El JSON solo se escribe si cambia algún dato.
Uso (raíz del repo), después de build_poblacion.py y build_trabajadores.py:
    python3 scripts/brujula/build_inmigracion.py [--cache CARPETA]   (descarga unos 50 MB)
Necesita openpyxl y xlrd.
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

from build_trabajadores import CCAA, INE, PROV, SECTOR, TGSS, UA, bajar, continua, excel, exige, gobiernos

DATOS = Path(__file__).resolve().parents[2] / "brujula/data"
OUT = DATOS / "inmigracion.json"
EST292 = TGSS + "/wps/portal/wss/internet/EstadisticasPresupuestosEstudios/Estadisticas/EST8/EST10/EST290/EST292"
CCAA_INE = dict(zip((f"{i:02d}" for i in range(1, 20)), ("Andalucía", "Aragón", "Asturias", "Baleares", "Canarias", "Cantabria", "Castilla y León", "Castilla-La Mancha", "Cataluña",
                "Comunitat Valenciana", "Extremadura", "Galicia", "Comunidad de Madrid", "Región de Murcia", "Navarra", "País Vasco", "La Rioja", "Ceuta", "Melilla")))
# El INE da la UE con el Reino Unido (UE28) hasta un año y sin él (UE27_2020) después: nunca las dos a la vez
ORIGEN = {"Unión Europea": ("País de la UE27_2020 sin España", "País de la UE28 sin España"), "Resto de Europa": ("País de Europa menos UE27_2020", "País de Europa menos UE28"), "África": ("De Africa",), "Sudamérica": ("De Sudamérica",),
          "Centroamérica, Caribe y Norteamérica": ("De Centro América y Caribe", "De América del Norte"), "Asia, Oceanía y apátridas": ("De Asia", "De Oceanía", "Apátridas")}
# Código ISO del país (el que usa la TGSS) para los nombres del INE
ISO = {"Marruecos": 504, "Colombia": 170, "Rumanía": 642, "Venezuela": 862, "Italia": 380, "Perú": 604, "Reino Unido": 826, "China": 156, "Ucrania": 804, "Honduras": 340, "Argentina": 32,
       "Alemania": 276, "Ecuador": 218, "Francia": 250, "Paraguay": 600, "Pakistán": 586, "Portugal": 620, "Senegal": 686, "Rusia": 643, "Brasil": 76, "Bulgaria": 100, "Bolivia": 68,
       "República Dominicana": 214, "Cuba": 192, "Nicaragua": 558, "Polonia": 616, "Argelia": 12, "India": 356, "Países Bajos": 528, "Bélgica": 56, "Estados Unidos de América": 840, "Mali": 466}
REG = {"REGIMEN GENERAL": "Régimen General", "R.G.(S.E.AGRARIO)": "Asalariados del campo", "R.G.(S.E. EM. HOGAR)": "Empleadas de hogar"}
# Dato puntual de la nota de prensa del Ministerio (16-12-2026): explica parte del salto de 2026
REGULARIZACION = {"afiliados": 544810, "fecha": "2026-11-30", "url": "https://www.lamoncloa.gob.es/serviciosdeprensa/notasprensa/inclusion/Paginas/2026/161226-extranjeros-afiliados-ss.aspx"}


def espera(mes, mes_total, que):
    """El total se publica a primeros de mes y los extranjeros unas dos semanas después: ese desfase no es un error."""
    n = lambda m: int(m[:4]) * 12 + int(m[5:])
    if n(mes) == n(mes_total):
        return
    exige(n(mes_total) - n(mes) == 1, f"{que} es de {mes} y el total de {mes_total}")
    print(f"Sin cambios: {que} de {mes_total} aún no se ha publicado.")
    sys.exit(0)


def poblacion_ine(cache):
    """Lee 56944 solo hasta que terminan las filas de ambos sexos (el primer tercio del fichero)."""
    f = cache / "56944.csv" if cache else None
    if f and f.exists():
        flujo = f.open("rb")
    else:
        flujo = urllib.request.urlopen(urllib.request.Request(INE.format(56944), headers=UA), timeout=120)
    d = {}
    with flujo:
        lineas = io.TextIOWrapper(flujo, encoding="utf-8-sig", newline="")
        exige(next(lineas).strip() == "Sexo;Comunidades y ciudades autónomas;Nacionalidad;País de Nacimiento;Periodo;Total", "el INE ha cambiado las columnas de 56944")
        for ca, nac, nacim, periodo, v in (r[1:6] for r in iter_total(lineas)):
            if periodo.startswith("1 de enero") and nacim in ("Total", "Extranjero") and v.strip() not in ("", ".."):
                d[("ES" if ca == "Total Nacional" else CCAA_INE[ca[:2]], nac, nacim, int(periodo[-4:]))] = int(v.replace(".", ""))
    return d


def iter_total(lineas):
    for r in csv.reader(lineas, delimiter=";"):
        if r[0] != "Total":
            return
        yield r


def poblacion(d):
    anios = sorted({k[3] for k in d})
    exige(anios == list(range(anios[0], anios[-1] + 1)), "faltan años de población")
    an = anios[-1]
    serie, origen = [], []
    ue27 = [a for a in anios if ("ES", "País de la UE27_2020 sin España", "Total", a) in d]
    exige(ue27 and ue27 == anios[-len(ue27):] and not any(("ES", "País de la UE28 sin España", "Total", a) in d for a in ue27), "el INE ha cambiado los grupos de la UE")
    for a in anios:
        t, ex, nacidos, nacional = d[("ES", "Total", "Total", a)], d[("ES", "Extranjera", "Total", a)], d[("ES", "Total", "Extranjero", a)], d[("ES", "Española", "Extranjero", a)]
        o = [sum(d.get(("ES", n, "Total", a), 0) for n in ns) for ns in ORIGEN.values()]
        exige(abs(d[("ES", "Española", "Total", a)] + ex - t) <= 5,  # redondeos del INE
              f"españoles y extranjeros no suman el total en {a}")
        exige(abs(sum(o) - ex) <= 10, f"los orígenes no suman los extranjeros en {a}: {sum(o)} y {ex}")
        serie.append([a, t, ex, nacidos, nacional])
        origen.append([a, *o])
    ca = {}
    for c in CCAA:
        o = {k: sum(d.get((c, n, "Total", an), 0) for n in ns) for k, ns in ORIGEN.items()}
        ca[c] = {"n": c, "pob": d[(c, "Total", "Total", an)], "ext": d[(c, "Extranjera", "Total", an)], "nacidos": d[(c, "Total", "Extranjero", an)], "origen": max(o, key=o.get)}
    exige(abs(sum(x["ext"] for x in ca.values()) - serie[-1][2]) <= 20, "las comunidades no suman los extranjeros")
    return {"fecha": f"{an}-01-01", "campos": ["año", "población", "nacionalidad extranjera", "nacidos en el extranjero", "nacidos en el extranjero con nacionalidad española"], "serie": serie,
            "ruptura_ue": ue27[0], "origenes": list(ORIGEN), "origen": origen}, ca


def tabla(libro, nombres, *columnas):
    """Filas de la hoja que exista, con las columnas pedidas en ese orden (cambian de sitio según el año)."""
    it = libro[next(n for n in nombres if n in libro.sheetnames)].iter_rows(values_only=True)
    cab = list(next(it))
    idx = [cab.index(c) for c in columnas]
    return ([r[i] for i in idx] for r in it if r[0])


def afiliacion(libros, tra):
    total = {x[0]: x for x in tra["afiliacion"]["serie"]}
    meses, ca = defaultdict(lambda: [0, 0]), defaultdict(float)
    for w in libros.values():
        for p, prov, cont, v in tabla(w, ("Tabla 1", "DATOS PEST9"), "PERIODO", "PROVINCIA", "CONTINENTE", "SALDOS"):
            if cont == "NO CONSTA" or v is None:  # seis personas como máximo
                continue
            exige(cont in ("UNION EUROPEA", "NO UNION"), f"continente inesperado en la TGSS: {cont}")
            m = f"{str(p)[:4]}-{str(p)[4:]}"
            meses[m][cont == "NO UNION"] += v
            ca[(m, PROV[int(prov)])] += v
    serie = [[m, round(sum(x)), round(x[0]), round(x[1])] for m, x in sorted(meses.items())]
    continua([x[0] for x in serie], "afiliación extranjera")
    mes = serie[-1][0]
    espera(mes, tra["afiliacion"]["fecha"], "la afiliación extranjera")
    prev = f"{int(mes[:4]) - 1}{mes[4:]}"
    paises, reg = {mes: defaultdict(float), prev: defaultdict(float)}, defaultdict(lambda: [0, 0])
    sexo = defaultdict(float)
    for m in (mes, prev):
        for p, r, s, c, v in tabla(libros[int(m[:4])], ("Tabla 3", "DATOS PEST15"), "PERIODO", "DesReg_RETA_SETA", "Descripcion_Sexo", "codigo_act", "SALDOS"):
            if str(p) != m.replace("-", "") or v is None:
                continue
            paises[m][int(c or 0)] += v  # 0: país sin registrar
            if m == mes:
                k = "Autónomos" if "AUTONOMOS" in r else REG.get(r, "Mar y carbón")
                reg[k][0] += v
                if int(c or 0) not in (0, 724):
                    reg[k][1] += v
                    sexo[s] += v
    # El total de la hoja por países incluye a España: tiene que coincidir con el total de afiliados
    exige(abs(sum(paises[mes].values()) / total[mes][1] - 1) < 0.001, "los países no suman el total de afiliados")
    exige(abs((sum(paises[mes].values()) - paises[mes][724]) / serie[-1][1] - 1) < 0.001, "los países no suman los afiliados extranjeros")
    filas = [[c for c in r if c is not None] for r in libros[int(mes[:4])]["4. RG+RETA PROV CCAA SECCION"].iter_rows(values_only=True, max_row=80)]
    n_mes = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()[int(mes[5:]) - 1]
    exige(any(r and str(r[0]).strip().lower() == f"{n_mes} {mes[:4]}" for r in filas), "los sectores no son del último mes")
    exige(next(r for r in filas if r and r[0] == "A")[:22] == list(SECTOR), "las secciones CNAE han cambiado")
    t = next(r for r in filas if r and r[0] == "TOTAL")
    exige(abs(sum(t[2:]) / t[1] - 1) < 0.001, "los sectores no suman el total")
    por_sector = {x[0]: x[1] for x in tra["afiliacion"]["sectores"]}
    sectores = sorted(([n, round(t[i + 2]), round(t[i + 2] / por_sector[n] * 100, 1)] for i, n in enumerate(SECTOR.values()) if por_sector[n] >= 10000), key=lambda x: -x[1])
    return {"fecha": mes, "campos": ["mes", "extranjeros", "Unión Europea", "resto del mundo"], "serie": serie, "total": total[mes][1], "total_hace1": total[prev][1],
            "sexo": {"h": round(sexo["Varón"]), "m": round(sexo["Mujer"])}, "regimenes_campos": ["régimen", "afiliados", "extranjeros"],
            "regimenes": sorted(([k, round(a), round(b)] for k, (a, b) in reg.items()), key=lambda x: -x[1]),
            "sectores_campos": ["sector", "extranjeros", "% de los afiliados del sector"], "sectores": sectores}, {c: round(ca[(mes, c)]) for c in CCAA}, paises[mes], paises[prev]


def epa(t_paro, t_ocup):
    num = lambda s: float(s.replace(".", "").replace(",", "."))
    leer = lambda b: csv.DictReader(io.StringIO(b.decode("utf-8-sig")), delimiter=";")
    paro, ocup = defaultdict(dict), defaultdict(dict)
    for r in leer(t_paro):
        if r["Sexo"] == "Ambos sexos" and r["Comunidades y Ciudades Autónomas"] == "Total Nacional":
            paro[r["Periodo"]][r["Nacionalidad"]] = num(r["Total"])
    for r in leer(t_ocup):
        if r["Sexo"] == "Ambos sexos" and r["Edad"] == "Total":
            ocup[r["Periodo"]][r["Nacionalidad"]] = round(num(r["Total"]) * 1000)
    exige(paro.keys() == ocup.keys(), "las dos tablas de la EPA no tienen los mismos trimestres")
    s = [[p, paro[p]["Española"], paro[p]["Extranjera: Total"], paro[p]["Extranjera: Unión Europea"], paro[p]["Extranjera: No pertenecientes a la Unión Europea"],
          ocup[p]["Extranjera: Total"], ocup[p]["Doble nacionalidad"], ocup[p]["Total"]] for p in sorted(paro)]
    return {"fecha": s[-1][0], "campos": ["trimestre", "paro españoles", "paro extranjeros", "paro UE", "paro no UE", "ocupados extranjeros", "ocupados con doble nacionalidad", "ocupados"], "serie": s}


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    tra, pob = (json.loads((DATOS / f).read_text(encoding="utf8")) for f in ("trabajadores.json", "poblacion.json"))
    enlaces = {int(m[1]): h for h in re.findall(r'href="([^"]+\.xlsx[^"]*)"', bajar(EST292, "est292.html", cache).decode("utf8", "replace"))
               if (m := re.search(r"Extranjeros\+?(20\d\d)", h))}
    exige(len(enlaces) >= 5 and min(enlaces) == 2022, f"han cambiado los Excel de afiliados extranjeros: {sorted(enlaces)}")
    with ThreadPoolExecutor(4) as ex:
        f_pob = ex.submit(poblacion_ine, cache)
        f_epa = [ex.submit(bajar, INE.format(t), f"{t}.csv", cache) for t in (65336, 65112)]
        xls = {a: ex.submit(bajar, TGSS + html.unescape(h), f"ext{a}.xlsx", cache) for a, h in enlaces.items()}
        libros = {a: excel(f.result()) for a, f in sorted(xls.items())}
        p, ca = poblacion(f_pob.result())
        e = epa(*(f.result() for f in f_epa))
    a, afi_ca, pais, pais_prev = afiliacion(libros, tra)
    exige(pob["fecha"] == p["fecha"] and pob["nacionalidad"]["serie"][-1][1] == p["serie"][-1][2], "poblacion.json no coincide: ejecuta antes build_poblacion.py")
    afi_tot = {x["n"]: x["t"] for x in tra["afiliacion"]["ccaa"]}
    paises = []
    for x in pob["nacionalidad"]["paises"]:
        c = ISO.get(x["n"])
        if c is None:
            print("AVISO: falta el código ISO de", x["n"])
        paises.append({"n": x["n"], "pob": x["t"], "pob_hace1": x["hace1"], "afi": round(pais[c]) if c else None, "afi_hace1": round(pais_prev[c]) if c else None})
    datos = json.loads(json.dumps({
        "poblacion": p, "afiliacion": a, "epa": e, "paises": paises, "regularizacion": REGULARIZACION, "gobiernos": gobiernos(),
        "ccaa": sorted(({**ca[c], "afi": afi_ca[c], "afi_total": afi_tot[c]} for c in CCAA), key=lambda x: -x["ext"]),
        "fuentes": {"poblacion": "INE, Estadística Continua de Población (tablas 56944 y 56936)", "afiliacion": "Tesorería General de la Seguridad Social, afiliados medios extranjeros",
                    "epa": "INE, Encuesta de Población Activa (tablas 65336 y 65112)", "url_afiliacion": EST292}}))
    if OUT.exists():
        previo = json.loads(OUT.read_text(encoding="utf8"))
        previo.pop("generado", None)
        if previo == datos:
            print("Sin cambios.")
            return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print("población", p["serie"][-1], "· afiliación", a["serie"][-1], "· EPA", e["serie"][-1])


if __name__ == "__main__":
    main()
