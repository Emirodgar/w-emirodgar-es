#!/usr/bin/env python3
"""Brújula: sindicatos, su financiación pública y las huelgas → brujula/data/sindicatos.json.

  - BDNS (Intervención General de la Administración del Estado): convocatoria anual del Ministerio de Trabajo que reparte
    dinero a los sindicatos en proporción a sus delegados, otras ayudas del Estado y quién recibió cada importe. La BDNS solo
    guarda unos cuatro años de concesiones: los repartos ya leídos se conservan en el propio JSON.
    De un reparto proporcional se deduce cuántos delegados se contaron a cada sindicato: todos los importes son múltiplos
    enteros de una misma cantidad por delegado. Si no cuadra al céntimo, el script termina con error.
  - Ministerio de Trabajo: huelgas (HUE, serie desde 2005) y convenios colectivos (CCT, serie desde 2013)
  - Agencia Tributaria: cuotas sindicales declaradas en el IRPF desde 2013 (sin País Vasco ni Navarra, que tienen su impuesto)
  - OCDE: porcentaje de asalariados afiliados a un sindicato. Eurostat (prc_hicp_aind): inflación media anual

Uso (raíz del repo): python3 scripts/brujula/build_sindicatos.py [--cache CARPETA]      Necesita xlrd.
"""
import csv
import html
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import xlrd

from build_energia import EURO, euro
from build_trabajadores import RAIZ, UA, bajar, exige, gobiernos

OUT = RAIZ / "brujula/data/sindicatos.json"
HOY = date.today()
BDNS = "https://www.infosubvenciones.es/bdnstrans/api/"
MITES = "https://www.mites.gob.es/estadisticas/"
PAG = "https://www.mites.gob.es/es/estadisticas/condiciones_trabajo_relac_laborales/{}/welcome.htm"
IRPF = "https://sede.agenciatributaria.gob.es/AEAT/Contenidos_Comunes/La_Agencia_Tributaria/Estadisticas/Publicaciones/sites/irpf/{}/"
OCDE = "https://sdmx.oecd.org/public/rest/data/OECD.ELS.SAE,DSD_TUD_CBC@DF_TUD,/all?startPeriod=1980&format=csvfilewithlabels"
PAISES = {"ESP": "España", "OECD": "Media de la OCDE", "SWE": "Suecia", "DNK": "Dinamarca", "BEL": "Bélgica", "ITA": "Italia", "GBR": "Reino Unido", "AUT": "Austria", "IRL": "Irlanda",
          "DEU": "Alemania", "PRT": "Portugal", "NLD": "Países Bajos", "POL": "Polonia", "GRC": "Grecia", "FRA": "Francia", "USA": "Estados Unidos"}
# nombre corto por NIF: en la BDNS cada sindicato aparece escrito de varias formas
SIGLAS = {"G28496131": "CCOO", "G28474898": "UGT", "G28567402": "USO", "G79514378": "CSIF", "G48090096": "ELA", "G28803153": "Fetico", "G79196614": "CGT", "G28838894": "FSIE (enseñanza concertada)", "G31137482": "LAB",
          "G36706927": "CIG", "V84839786": "FSES (sanidad y educación)", "G28804292": "Valorian", "G79488383": "Confederación Intersindical", "G59792226": "Intersindical-CSC", "G50938901": "OSTA (Aragón)", "G96047881": "Sindicato Independiente (C. Valenciana)"}
OTRAS = [("consultiv", "Participar en órganos consultivos del Ministerio de Trabajo (la comparten con las patronales)"), ("Mesas Generales", "Negociar en las mesas generales de la función pública"), ("docente", "Representar a los profesores de la enseñanza pública"),
         ("Polic", "Representar a los policías nacionales"), ("Guardia Civil", "Representar a los guardias civiles"), ("igualdad", "Negociar planes de igualdad en las empresas"), ("Mujeres", "Negociar planes de igualdad en las empresas")]
# por el nombre y no por la letra: el fichero de 2025 usa la clasificación CNAE 2009 y los siguientes la de 2025, con otras letras
SECTOR = {"Agricultura": "Agricultura, ganadería y pesca", "Industrias extractivas": "Industrias extractivas", "Industria manufacturera": "Industria manufacturera", "Suministro de energía": "Energía", "Suministro de agua": "Agua y residuos",
          "Construcción": "Construcción", "Comercio": "Comercio", "Transporte": "Transporte y almacenamiento", "Hostelería": "Hostelería", "Información y com": "Información y comunicaciones", "Activ. edición": "Edición, radio, televisión y contenidos",
          "Teleco": "Telecomunicaciones e informática", "Actividades financieras": "Finanzas y seguros", "Actividades inmob": "Actividades inmobiliarias", "Actividades profesionales": "Actividades profesionales y técnicas",
          "Actividades administrativas": "Actividades administrativas y auxiliares", "Admón. pública": "Administración pública y defensa", "Administración P": "Administración pública y defensa", "Educación": "Educación",
          "Actividades sanitarias": "Sanidad y servicios sociales", "Actividades artísticas": "Arte, deporte y entretenimiento", "Otros servicios": "Otros servicios", "Activ. hogares": "Hogares como empleadores",
          "Actividades de organizaciones": "Organismos internacionales", "Organismos extra": "Organismos internacionales"}
TRAMOS = {"Negativo y Cero": "0 € o menos", "(0 - 1,5]": "Hasta 1.500 €", "(1,5 - 6]": "1.500 a 6.000 €", "(6 - 12]": "6.000 a 12.000 €", "(12 - 21]": "12.000 a 21.000 €", "(21 - 30]": "21.000 a 30.000 €", "(30 - 60]": "30.000 a 60.000 €",
          "(60 - 150]": "60.000 a 150.000 €", "(150 - 601]": "150.000 a 601.000 €", "Mayor de 601": "Más de 601.000 €"}
MES = {m: i + 1 for i, m in enumerate("enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split())}


def limpio(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def enlaces(t):
    return [(h, limpio(x)) for h, x in re.findall(r"""(?s)<a[^>]+href=["']([^"']+)["'][^>]*>(.*?)</a>""", t)]


# ------------------------------------------------------------------ Subvenciones
def delegados(importes):
    """Delegados de cada importe: el mayor valor por delegado del que todos los importes son múltiplo entero (con error de un céntimo)."""
    m = min(importes)
    for k in range(1, 301):
        u = m / k
        for x in sorted(importes):  # el valor se afina con cada importe mayor
            u = x / round(x / u) if abs(x / u - round(x / u)) < .2 else 0
            if not u:
                break
        if u and all(abs(round(x / u) * u - x) < .011 for x in importes):
            return u, [round(x / u) for x in importes]
    raise SystemExit("COMPROBACIÓN FALLIDA: el reparto no es proporcional a un número entero de delegados")


def subvenciones(previo, cache):
    def bdns(ruta, nombre):
        if cache and (cache / nombre).exists():
            return json.loads((cache / nombre).read_text(encoding="utf8"))
        for i in range(4):
            time.sleep(1.1)  # la API corta si se va deprisa (error 429)
            try:
                b = urllib.request.urlopen(urllib.request.Request(BDNS + ruta, headers=UA), timeout=90).read()
                break
            except OSError as e:
                if i == 3:
                    raise SystemExit(f"No se pudo descargar {ruta}: {e}")
                time.sleep(30 * (i + 1))
        if cache:
            (cache / nombre).write_bytes(b)
        return json.loads(b)

    r = bdns("convocatorias/busqueda?vpd=GE&page=0&pageSize=500&descripcion=organizaciones%20sindicales&tipoAdministracion=C&order=fechaRecepcion&direccion=desc", "lista.json")
    exige(r["totalElements"] == len(r["content"]) > 60, "la lista de convocatorias para sindicatos está incompleta")
    serie, otras, codigos = {str(x[0]): x for x in previo.get("serie", [])}, {}, {}
    for x in r["content"]:
        f, t = x["fechaRecepcion"], limpio(x["descripcion"])
        c = x["numeroConvocatoria"]
        if x["nivel2"].startswith("MINISTERIO DE TRABAJO") and re.search(r"en proporción a su representatividad|sindicales más representativas", t) and f >= "2016":
            a = (re.search(r"ejercicio (20\d\d)", t) or [0, f[:4]])[1]
            codigos.setdefault(a, c)
        elif f >= str(HOY - timedelta(days=730)):
            k = next((n for p, n in OTRAS if p.lower() in t.lower()), t)
            if k not in otras:  # vienen de la más reciente a la más antigua
                otras[k] = [k, f, c]
    for a, c in codigos.items():
        d = bdns(f"convocatorias?vpd=GE&numConv={c}", f"conv-{c}.json")
        serie[a] = [int(a), d["presupuestoTotal"], c, d["fechaRecepcion"]]
    for x in otras.values():
        x.append(bdns(f"convocatorias?vpd=GE&numConv={x[2]}", f"conv-{x[2]}.json")["presupuestoTotal"])
    anios = sorted(int(a) for a in serie)
    exige(anios == list(range(2016, anios[-1] + 1)) and anios[-1] >= HOY.year - 1, f"faltan convocatorias anuales: {anios}")
    exige(all(5e6 < x[1] < 1e8 for x in serie.values()), "el importe de una convocatoria anual no es verosímil")

    reparto = dict(previo.get("repartos", {}))
    for a in anios[-4:]:
        if str(a) in reparto and a < anios[-1] - 1:  # los antiguos ya no cambian
            continue
        L = bdns(f"concesiones/busqueda?vpd=GE&page=0&pageSize=500&numeroConvocatoria={serie[str(a)][2]}", f"conc-{a}.json")
        v = L["content"]
        if not v:  # sin resolver todavía, o ya borrado de la base: vale lo guardado
            continue
        exige(len(v) == L["totalElements"] and len({x["beneficiario"][:9] for x in v}) == len(v), f"{a}: reparto incompleto o con sindicatos repetidos")
        T = sum(x["importe"] for x in v)
        exige(.99 * serie[str(a)][1] < T <= serie[str(a)][1] + 1, f"{a}: el reparto suma {T:.0f} € y se convocaron {serie[str(a)][1]}")
        u, n = delegados([x["importe"] for x in v])
        filas = []
        for x, k in zip(v, n):
            nif, nombre = x["beneficiario"][:9], x["beneficiario"][9:].strip(" ,.")
            nombre = SIGLAS.get(nif) or re.sub(r"\b(De|Del|La|Las|Los|El|Y|En|E)\b", lambda m: m[0].lower(), limpio(nombre).title())
            filas.append([nif, nombre[0].upper() + nombre[1:], k, round(x["importe"], 2)])
        reparto[str(a)] = {"por_delegado": round(u, 2), "delegados": sum(n), "importe": round(T, 2), "fecha": max(x["fechaConcesion"] for x in v), "datos": sorted(filas, key=lambda x: -x[2])}
        exige(filas and 200000 < sum(n) < 400000, f"{a}: {sum(n)} delegados no es verosímil")
    exige(str(anios[-1]) in reparto or str(anios[-1] - 1) in reparto, "no hay ningún reparto reciente")
    return {"serie": [serie[str(a)] for a in anios], "repartos": reparto, "otras": sorted(otras.values(), key=lambda x: -x[3])}


# ------------------------------------------------------------------ Ministerio de Trabajo
def huelgas(baja):
    L = {(int(a), int(m)): h for h, _ in enlaces(baja(PAG.format("HUE"), "hue.html").decode("utf8", "replace")) for m, a in re.findall(r"/hue_(\d\d)_(\d\d)\.xls$", h)}
    ult = max(L)
    ent = max(k for k in L if k[1] == 12)
    usa = {k: xlrd.open_workbook(file_contents=baja(L[k], f"hue-{k[0]}-{k[1]}.xls")) for k in sorted({(14, 12), (16, 12), ent, ult})}
    serie, avance = {}, {}
    for k, b in usa.items():  # de más antiguo a más nuevo: vale la última revisión
        zona = None
        for f in (b.sheet_by_name("HUE-E1").row_values(r) for r in range(b.sheet_by_name("HUE-E1").nrows)):
            t = str(f[0]).strip()
            m = re.match(r"(20\d\d)(\(\d\))*\.{3,}", t)
            zona = re.match(r"(20\d\d):", t)[1] if re.match(r"20\d\d:", t) else zona
            if m:
                serie[int(m[1])] = [int(m[1]), *(round(x) for x in f[1:4])]
            elif re.match(r"\(\w+-\w+\)$", t) and k == ult:
                avance[zona] = [t.strip("()").lower(), *(round(x) for x in f[1:4])]
    s = [serie[a] for a in sorted(serie)]
    exige([x[0] for x in s] == list(range(2005, 2000 + ent[0] + 1)), "faltan años en la serie de huelgas")
    exige(all(300 < x[1] < 1500 and 100000 < x[2] < x[3] < 2e6 for x in s), "alguna cifra de huelgas no es verosímil")
    b, tot = usa[ent], s[-1]
    exige(re.search(rf"Enero-Diciembre 20{ent[0]}", " ".join(str(c) for r in range(3, 6) for c in b.sheet_by_name("HUE-R1").row_values(r))), "el fichero de huelgas no es el del año completo")

    def cuadro(hoja):
        """[etiqueta, huelgas, participantes, jornadas] según las columnas de la fila TOTAL."""
        h = b.sheet_by_name(hoja)
        F = [h.row_values(r) for r in range(h.nrows)]
        t = next(f for f in F if str(f[0]).strip() == "TOTAL" or str(f[1]).strip() == "TOTAL")
        cab = F[5]
        cols = [next(i for i, c in enumerate(cab) if str(c).strip().startswith(n)) for n in ("HUELGAS", "PARTICIPANTES", "JORNADAS")]
        exige([round(t[c]) for c in cols] == tot[1:], f"{hoja}: el total no coincide con la serie")
        return [[*(str(c).strip() for c in f[:2]), *(round(f[c]) for c in cols)] for f in F if all(isinstance(f[c], float) for c in cols) and f is not t]
    sect = [[next((v for k, v in SECTOR.items() if x[1].startswith(k)), x[1]), *x[2:]] for x in cuadro("HUE-R2") if re.match("[A-V]$", x[0])]
    exige(len(sect) in (21, 22) and {x[0] for x in sect} <= set(SECTOR.values()) and abs(sum(x[2] for x in sect) - tot[2]) < 5 and abs(sum(x[3] for x in sect) - tot[3]) < 5, "los sectores no suman el total de huelgas")
    com = [[re.sub(r" \(.*\)|\(.*\)", "", x[0]).replace("Balears", "Baleares").replace("Rioja", "La Rioja").strip(), *x[2:]] for x in cuadro("HUE-R3")]
    exige(len(com) == 18 and abs(sum(x[2] for x in com) - tot[2]) < 5 and abs(sum(x[3] for x in com) - tot[3]) < 5, "las comunidades no suman el total de huelgas")
    R1 = {x[0]: x[2:] for x in cuadro("HUE-R1")}
    mot = [[n, *next(v for k, v in R1.items() if k.startswith(p))] for p, n in (("Derivados del proceso", "Negociación del convenio"), ("No derivados del proceso", "Otros motivos laborales"), ("Motivos no estrictamente", "Motivos no laborales"))]
    exige([sum(x[i] for x in mot) for i in (1, 2, 3)] == tot[1:], "los motivos no suman el total de huelgas")
    amb = [[n, *next(v for k, v in R1.items() if k.startswith(p))] for p, n in (("Sector privado y", "Las dos a la vez"), ("Sector público", "Sector público"), ("Sector privado", "Empresa privada"))]
    amb[2] = ["Empresa privada", *R1["Sector privado"]]
    exige([sum(x[i] for x in amb) for i in (1, 2, 3)] == tot[1:], "público y privado no suman el total de huelgas")
    av = avance if ult[1] != 12 else {}
    exige(not av or {str(2000 + ult[0]), str(1999 + ult[0])} <= set(av), "falta el avance del año en curso")
    return {"campos": ["año", "huelgas", "participantes", "jornadas no trabajadas"], "serie": s, "avance": av, "sectores": sect, "comunidades": com, "motivos": mot, "ambito": amb}


def convenios(baja):
    L = {(int(a), int(m)): h for h, _ in enlaces(baja(PAG.format("CCT"), "cct.html").decode("utf8", "replace")) for m, a in re.findall(r"cct\d\d\w+/CCT_(\d\d)_(20\d\d)\.xls$", h, re.I)}
    u = max(L)
    h = xlrd.open_workbook(file_contents=baja(L[u], f"cct-{u[0]}-{u[1]}.xls")).sheet_by_name("CCT-2.1")
    s, parcial, zona = [], None, 0
    for f in (h.row_values(r) for r in range(12, h.nrows)):
        t = str(f[0]).strip()
        m = re.match(r"(20\d\d)(\.0)?\s*((?:\(.\)\s*)*)$", t)
        if m and isinstance(f[3], float):
            s.append([int(m[1]), round(f[1]), round(f[3]), round(f[4], 2), round(f[5], 2), "*" in m[3]])
        elif m:
            zona = int(m[1])
        elif zona == u[0] and isinstance(f[3], float):
            parcial = [zona, u[1], round(f[1]), round(f[3]), round(f[4], 2)]
    exige([x[0] for x in s] == list(range(2013, u[0])) and all(8e6 < x[2] < 2e7 and 0 < x[3] <= x[4] < 12 for x in s), f"la serie de convenios no es verosímil: {s}")
    return {"campos": ["año", "convenios", "trabajadores", "subida pactada %", "subida con revisión %", "provisional"], "serie": s, "avance": parcial}


# ------------------------------------------------------------------ Afiliación
def irpf(previo, cache):
    pasos = [r"(?i)cuotas satisfechas a sindicatos", r"(?i)^rendimientos del trabajo$", r"Detalle de partidas|tramos de rendimiento$", r"ESTAD.STICA POR PARTIDAS"]

    def anio(a):
        f = cache / f"irpf-{a}.html" if cache else None
        if f and f.exists():
            return a, f.read_text(encoding="utf8")
        pide = lambda p: urllib.request.urlopen(urllib.request.Request(IRPF.format(a) + p, headers=UA), timeout=90).read().decode("utf8", "replace")
        try:
            t = pide("home.html")
        except urllib.error.HTTPError as e:
            if e.code == 404:  # aún sin publicar
                return a, None
            raise
        salto = re.search(r"home[0-9a-f]{20,}\.html", t)
        if salto and not any(re.search(pasos[3], x) for _, x in enlaces(t)):
            t = pide(salto[0])
        visto = set()
        for _ in range(8):  # la web cambia de estructura cada pocos años: se busca en cada página el paso más avanzado
            i, u = next(((i, h) for i, p in enumerate(pasos) for h, x in enlaces(t) if re.search(p, x) and not h.startswith("#") and h not in visto), (None, None))
            exige(u, f"IRPF {a}: no se encuentra la partida de cuotas sindicales")
            visto.add(u)
            t = pide(u)
            if i == 0:
                if f:
                    f.write_text(t, encoding="utf8")
                return a, t
        raise SystemExit(f"COMPROBACIÓN FALLIDA: IRPF {a}: no se llega a la partida de cuotas sindicales")

    s = {x[0]: x for x in previo.get("serie", [])}
    tramos, nuevos = previo.get("tramos"), [a for a in range(2013, HOY.year) if a not in s]
    with ThreadPoolExecutor(3) as ex:
        paginas = list(ex.map(anio, nuevos))
    num = lambda v: float(v.replace(".", "").replace(",", "."))
    for a, t in paginas:
        if not t:
            continue
        t = limpio(re.sub(r"(?is)<(script|style).*?</\1>", "", t))
        exige("satisfechas a sindicatos" in t, f"IRPF {a}: la página no es la de cuotas sindicales")
        F = {k: [num(v) for v in re.search(re.escape(k) + r" ((?:[\d.,]+ ){7})", t[t.rfind("Distribución Media"):] + " ")[1].split()] for k in [*TRAMOS, "Total"]}
        T = F.pop("Total")
        exige(abs(sum(x[0] for x in F.values()) - T[0]) < 5 and abs(sum(x[2] for x in F.values()) - T[2]) < 5 and abs(sum(x[4] for x in F.values()) - T[4]) < 20, f"IRPF {a}: los tramos no suman el total")
        exige(1.5e6 < T[2] < 4e6 and 100 < T[4] / T[2] < 250, f"IRPF {a}: cuotas no verosímiles")
        s[a] = [a, round(T[0]), round(T[2]), round(T[4])]
        if a == max(s):
            tramos = {"anio": a, "datos": [[TRAMOS[k], round(x[0]), round(x[2])] for k, x in F.items()]}
    anios = sorted(s)
    exige(anios == list(range(2013, anios[-1] + 1)) and anios[-1] >= HOY.year - 3, f"faltan años del IRPF: {anios}")
    return {"campos": ["año", "declaraciones", "con cuota sindical", "importe en euros"], "serie": [s[a] for a in anios], "tramos": tramos}


def ocde(b):
    d = {}
    for x in csv.DictReader(io.StringIO(b.decode("utf8"))):
        if x["REF_AREA"] in PAISES and x["UNIT_MEASURE"] == "PT_SAL" and x["OBS_VALUE"]:
            d.setdefault(x["REF_AREA"], {})[int(x["TIME_PERIOD"])] = round(float(x["OBS_VALUE"]), 1)
    exige(set(d) == set(PAISES), "faltan países en los datos de la OCDE")
    s = [[a, d["ESP"][a], d["OECD"].get(a)] for a in sorted(d["ESP"])]
    exige(s[-1][0] >= HOY.year - 4 and all(5 < x[1] < 25 for x in s), "la tasa de afiliación no es verosímil")
    return {"serie": s, "paises": sorted(([PAISES[k], max(v), v[max(v)]] for k, v in d.items() if max(v) >= 2019), key=lambda x: -x[2])}


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    previo = json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {}
    previo.pop("generado", None)
    baja = lambda url, nombre: bajar(url, nombre, cache)
    with ThreadPoolExecutor(6) as ex:  # cada fuente, a la vez que las demás
        F = {"subvenciones": ex.submit(subvenciones, previo.get("subvenciones", {}), cache), "huelgas": ex.submit(huelgas, baja), "convenios": ex.submit(convenios, baja), "irpf": ex.submit(irpf, previo.get("irpf", {}), cache),
             "afiliacion": ex.submit(lambda: ocde(baja(OCDE, "ocde.csv"))), "ipc": ex.submit(lambda: [[int(c["time"]), v] for c, v in euro(baja(EURO.format("prc_hicp_aind", "geo=ES&unit=RCH_A_AVG&coicop=CP00&sinceTimePeriod=2013"), "ipc.json"))])}
        datos = {k: f.result() for k, f in F.items()}
    exige([x[0] for x in datos["ipc"]] == list(range(2013, datos["ipc"][-1][0] + 1)) and datos["ipc"][-1][0] >= HOY.year - 2, "faltan años de inflación")
    datos = json.loads(json.dumps({**datos, "gobiernos": gobiernos()}))
    if previo == datos:
        print("Sin cambios.")
        return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    S = datos["subvenciones"]
    print(*S["serie"], *S["otras"], sep="\n")
    for a, r in S["repartos"].items():
        print(a, r["delegados"], r["por_delegado"], r["importe"], len(r["datos"]), r["datos"][:16])
    print(datos["huelgas"], datos["convenios"], datos["irpf"], datos["afiliacion"]["serie"][-1], datos["afiliacion"]["paises"], datos["ipc"], sep="\n")


if __name__ == "__main__":
    main()
