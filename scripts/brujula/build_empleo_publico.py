#!/usr/bin/env python3
"""Brújula: datos reales de empleo público (plantilla y coste) y de salarios (SMI, salario medio y mediano).

Fuentes
  - Plantilla de las AAPP por tipo de puesto: Registro Central de Personal (Estadística/Boletín del personal al
    servicio de las AAPP), enero de cada año. 2009-2019 transcrito de los PDF (funcionarios/rcp_boletines_2009_2019.json);
    2020 en adelante de los microdatos (funcionarios/rcp_microdatos.json, generado con funcionarios/extraer_microdatos.py).
  - Coste: remuneración de asalariados (D.1) de las Administraciones Públicas (S13) por función COFOG, Eurostat gov_10a_exp.
  - PIB a precios corrientes: Eurostat nama_10_gdp. Inflación (IPCA, media anual): Eurostat prc_hicp_aind.
  - Salario medio, mediano y percentiles: INE, Encuesta Anual de Estructura Salarial, tabla 28191.
  - SMI: reales decretos anuales (BOE), contrastados con Eurostat earn_mw_cur; comparativa europea con earn_mw_cur.
  - Gobiernos: atalaya/data/gobiernos.json.

Salida: brujula/data/funcionarios.json y brujula/data/salarios.json
Uso (raíz del repo): PYTHONUTF8=1 python scripts/brujula/build_empleo_publico.py
"""
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

RAIZ = Path(__file__).resolve().parents[2]
AQUI = Path(__file__).resolve().parent / "funcionarios"
OUT = RAIZ / "brujula/data"
AHORA = datetime.now(timezone.utc).isoformat(timespec="seconds")
EUROSTAT = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"


def get(url):
    with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 (Brujula)"}), timeout=120) as r:
        return json.loads(r.read().decode("utf8"))


def eurostat(dataset, **filtros):
    """Devuelve {(valor de la dimensión libre, periodo): valor} para un dataset con una sola dimensión libre además de time."""
    d = get(EUROSTAT + dataset + "?" + "&".join(f"{k}={v}" for k, v in filtros.items()))
    ids, size = d["id"], d["size"]
    idx = {k: d["dimension"][k]["category"]["index"] for k in ids}
    libres = [k for k in ids if k != "time" and size[ids.index(k)] > 1]
    libre = libres[0] if libres else None
    out = {}
    for clave, v in d["value"].items():
        i, pos = int(clave), {}
        for k, s in reversed(list(zip(ids, size))):
            pos[k] = i % s
            i //= s
        t = next(c for c, j in idx["time"].items() if j == pos["time"])
        c = next(c for c, j in idx[libre].items() if j == pos[libre]) if libre else None
        out[(c, t)] = v
    return out


def guardar(nombre, datos):
    (OUT / nombre).write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf8")


# ---- Gobiernos (misma regla que build_maquetas.py: partido del presidente; relevo en el año afinado a mano)
G = json.loads((RAIZ / "atalaya/data/gobiernos.json").read_text(encoding="utf8"))
RELEVO = {2004: 2004.3, 2011: 2011.95, 2018: 2018.45}
gobiernos = [{"presidente": p["presidente"], "partido": p["partido"], "desde": RELEVO.get(p["desde"], p["desde"]),
              "hasta": RELEVO.get(p["hasta"], p["hasta"]) if p["hasta"] else 2100, "color": G["colorPartido"].get(p["partido"], "#94a3b8")}
             for p in G["periodos"] if p["hasta"] is None or p["hasta"] >= 2000]

# =================== Empleo público: efectivos por tipo de puesto ===================
CATS = [  # id, nombre, color, qué incluye
    ("sanidad", "Sanidad", "#34d399", "Instituciones sanitarias públicas: médicos, enfermería y personal no sanitario (técnico, administrativo, servicios)"),
    ("docentes", "Docentes (no universitarios)", "#f5b942", "Centros educativos públicos: profesorado y personal no docente"),
    ("local", "Ayuntamientos y diputaciones", "#fb923c", "Toda la administración local, incluida la Policía Local (el RCP no la desglosa)"),
    ("admin", "Administración general", "#94a3b8", "Ministerios, consejerías, organismos autónomos, Seguridad Social, Agencia Tributaria y entes públicos"),
    ("universidades", "Universidades", "#a78bfa", "Personal docente e investigador y de administración y servicios"),
    ("policia", "Policías", "#60a5fa", "Policía Nacional, Guardia Civil y policías autonómicas (Ertzaintza, Mossos, Policía Foral, Policía Canaria)"),
    ("ffaa", "Fuerzas Armadas", "#a3e635", "Militares profesionales"),
    ("justicia", "Justicia y prisiones", "#f472b6", "Personal de juzgados y tribunales y de centros penitenciarios"),
]


def de_boletin(a):
    return {"policia": a["fcse"] + a["ccaa_policia"], "ffaa": a["ffaa"], "docentes": a["age_docencia"] + a["ccaa_docencia"],
            "sanidad": a["age_sanidad"] + a["ccaa_sanidad"], "universidades": a["universidades"],
            "justicia": a["estado_justicia"] + a["ccaa_justicia"] + a["age_penitenciarios"],
            "admin": a["age"] - a["age_docencia"] - a["age_penitenciarios"] - a["age_sanidad"] + a["epe"] + a["ccaa_admin"], "local": a["local"]}


def categoria(adm, subtipo, area):
    if "ENTIDADES LOCALES" in adm:
        return "local"
    if area.startswith("UNIVERSITARIA") or "UNIVERSIDADES" in subtipo:  # ojo: «DOCENCIA NO UNIVERSITARIA» no
        return "universidades"
    if area in ("GUARDIA CIVIL", "POLICIA NACIONAL", "POLICIA"):
        return "policia"
    if area == "FUERZAS ARMADAS":
        return "ffaa"
    if "DOCENCIA" in area:
        return "docentes"
    if "SANITARIAS" in area:
        return "sanidad"
    if "PENITENCIARI" in area or "JUSTICIA" in area or "JUDICIAL" in area or "FISCAL" in area or "TRIBUNALES" in subtipo:
        return "justicia"
    return "admin"


bol = json.loads((AQUI / "rcp_boletines_2009_2019.json").read_text(encoding="utf8"))["anios"]
mic = json.loads((AQUI / "rcp_microdatos.json").read_text(encoding="utf8"))
efectivos, fuentes = [], {}
for anio, a in sorted(bol.items()):
    partes = de_boletin(a)
    estado = a["age"] + a["fcse"] + a["ffaa"] + a["estado_justicia"] + a["epe"]
    ccaa = a["ccaa_admin"] + a["ccaa_docencia"] + a["ccaa_sanidad"] + a["ccaa_justicia"] + a["ccaa_policia"]
    assert estado + ccaa + a["local"] + a["universidades"] == a["total"] == sum(partes.values()), anio
    efectivos.append({"anio": int(anio), "total": a["total"], **partes})
    fuentes[anio] = a["fuente"]
for anio, m in sorted(mic.items()):
    partes = {c[0]: 0 for c in CATS}
    for adm, sub, area, n in m["areas"]:
        partes[categoria(adm, sub, area)] += n
    assert sum(partes.values()) == m["total"], anio
    efectivos.append({"anio": int(anio), "total": m["total"], **partes})
    fuentes[anio] = "Microdatos de enero de %s (RCP)" % anio

ult = mic[max(mic)]
TIPO = {"PERSONAL FUNCIONARIO DE CARRERA": "Funcionarios de carrera", "PERSONAL FUNCIONARIO INTERINO": "Funcionarios interinos",
        "PERSONAL LABORAL FIJO": "Laborales fijos", "PERSONAL LABORAL FIJO DISCONTINUO": "Laborales fijos discontinuos",
        "PERSONAL LABORAL TEMPORAL": "Laborales temporales"}
tipo = {}
for k, v in ult["tipo_personal"].items():
    tipo[TIPO.get(k, "Otros (en prácticas, eventuales, varios)")] = tipo.get(TIPO.get(k, "Otros (en prácticas, eventuales, varios)"), 0) + v
sub = ult["subareas"]
pick = lambda *claves: sum(v for k, v in sub.items() if all(c in k for c in claves))
areas_ult = {(adm, s, ar): n for adm, s, ar, n in ult["areas"]}
detalle = [
    {"grupo": "Sanidad", "parte": "Personal sanitario (medicina, enfermería, técnicos sanitarios)", "n": pick("SANITARIAS", "PERSONAL SANITARIO")},
    {"grupo": "Sanidad", "parte": "Personal no sanitario", "n": pick("SANITARIAS", "NO SANITARIO")},
    {"grupo": "Docentes", "parte": "Profesorado", "n": pick("DOCENCIA", "PERSONAL DOCENTE EN")},
    {"grupo": "Docentes", "parte": "Personal no docente en centros", "n": pick("DOCENCIA", "NO DOCENTE")},
    {"grupo": "Policías", "parte": "Guardia Civil", "n": sum(n for (a_, s, ar), n in areas_ult.items() if ar == "GUARDIA CIVIL")},
    {"grupo": "Policías", "parte": "Policía Nacional", "n": sum(n for (a_, s, ar), n in areas_ult.items() if ar == "POLICIA NACIONAL")},
    {"grupo": "Policías", "parte": "Policías autonómicas", "n": sum(n for (a_, s, ar), n in areas_ult.items() if ar == "POLICIA")},
    {"grupo": "Universidades", "parte": "Personal docente e investigador", "n": pick("UNIVERSITARIA DOCENTE")},
    {"grupo": "Universidades", "parte": "Administración, servicios e investigadores", "n": pick("UNIVERSITARIA NO DOCENTE")},
]

# ---- Coste: remuneración de asalariados de las AAPP por función (COFOG), millones de euros
D1 = eurostat("gov_10a_exp", geo="ES", na_item="D1", sector="S13", unit="MIO_EUR")
PIB = eurostat("nama_10_gdp", geo="ES", na_item="B1GQ", unit="CP_MEUR")
FUN = [("policia", "Policía", ["GF0301"], "#60a5fa"), ("defensa", "Defensa", ["GF02"], "#a3e635"),
       ("justicia", "Justicia y prisiones", ["GF0303", "GF0304"], "#f472b6"), ("sanidad", "Sanidad", ["GF07"], "#34d399"),
       ("educacion", "Educación (incl. universidades)", ["GF09"], "#f5b942"), ("social", "Protección social", ["GF10"], "#22d3ee"),
       ("generales", "Servicios generales", ["GF01"], "#94a3b8")]
coste = []
for y in range(2000, 2100):
    t = D1.get(("TOTAL", str(y)))
    if t is None:
        continue
    fila = {"anio": y, "total": round(t)}
    for k, _, cods, _ in FUN:
        fila[k] = round(sum(D1[(c, str(y))] for c in cods))
    fila["resto"] = fila["total"] - sum(fila[k] for k, *_ in FUN)
    p = PIB.get((None, str(y)))
    fila["pct_pib"] = round(t / p * 100, 2) if p else None
    coste.append(fila)

guardar("funcionarios.json", {
    "generado": AHORA,
    "fuente": {"efectivos": "Registro Central de Personal: Estadística del Personal al Servicio de las Administraciones Públicas (antes BEPSAP), datos a 1 de enero",
               "efectivos_url": "https://digital.gob.es/funcion-publica/dgfp/registro-central-personal/boletin",
               "coste": "Eurostat gov_10a_exp: remuneración de asalariados (D.1, sueldos y cotizaciones sociales a cargo del empleador) de las Administraciones Públicas (S13) por función COFOG; PIB de nama_10_gdp",
               "coste_url": "https://ec.europa.eu/eurostat/databrowser/view/gov_10a_exp/default/table"},
    "gobiernos": gobiernos,
    "categorias": [{"id": i, "nombre": n, "color": c, "incluye": d} for i, n, c, d in CATS],
    "efectivos": efectivos,
    "fuentes_anio": fuentes,
    "rupturas": [
        {"anio": 2012, "texto": "Desde 2012 se cuenta todo el personal universitario; antes solo el inscrito en el Registro Central de Personal (unos 52.000 efectivos menos)."},
        {"anio": 2023, "texto": "Desde 2023 se cuentan todos los contratos temporales (antes solo los de más de seis meses) y el personal en formación o prácticas; se excluyen jueces y fiscales."}],
    "ultimo": {"anio": int(max(mic)), "tipo_personal": [{"tipo": k, "n": v} for k, v in sorted(tipo.items(), key=lambda x: -x[1])], "detalle": detalle},
    "coste_funciones": [{"id": k, "nombre": n, "color": c, "cofog": cods} for k, n, cods, c in FUN] + [{"id": "resto", "nombre": "Resto de funciones", "color": "#5d6a86", "cofog": []}],
    "coste": coste,
})

# =================== Salarios: SMI, salario medio y mediano ===================
# SMI mensual en 14 pagas vigente a 31 de diciembre de cada año (reales decretos anuales, BOE). Contrastado con
# Eurostat earn_mw_cur (que lo expresa en 12 pagas: × 14 / 12).
SMI = {2000: 424.80, 2001: 433.45, 2002: 442.20, 2003: 451.20, 2004: 490.80, 2005: 513.00, 2006: 540.90, 2007: 570.60,
       2008: 600.00, 2009: 624.00, 2010: 633.30, 2011: 641.40, 2012: 641.40, 2013: 645.30, 2014: 645.30, 2015: 648.60,
       2016: 655.20, 2017: 707.70, 2018: 735.90, 2019: 900.00, 2020: 950.00, 2021: 965.00, 2022: 1000.00, 2023: 1080.00,
       2024: 1134.00, 2025: 1184.00, 2026: 1221.00, 2027: 1286.00}
NOTAS_SMI = {2004: "460,50 € hasta junio; 490,80 € desde el 1 de julio (RDL 3/2004)", 2021: "950 € hasta agosto; 965 € desde el 1 de septiembre",
             2026: "Real Decreto 126/2026 (BOE-A-2026-3815)", 2027: "Real Decreto 1013/2026 (BOE-A-2026-24189), aprobado para 2027"}
MW = eurostat("earn_mw_cur", currency="EUR")
for y, v in SMI.items():  # comprobación contra Eurostat (semestre 2: 1 de julio)
    e = MW.get(("ES", f"{y}-S2"))
    if e and y not in (2021,):
        assert abs(e - v * 14 / 12) < 1.5, (y, v, e)

ees = get("https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/28191?nult=40")
EES = {}
for s in ees:
    nom = s["Nombre"]
    if "Ambos sexos" in nom and "Total Nacional" in nom and "Dato base" in nom:
        clave = {"Media": "media", "Mediana": "mediana", "Percentil 10": "p10", "Percentil 90": "p90"}.get(nom.split("Dato base.")[1].strip(" ."))
        if clave:
            for p in s["Data"]:
                if p.get("Valor") is not None:
                    EES.setdefault(p["Anyo"], {})[clave] = round(p["Valor"], 2)
IPCA = {int(t): v for (c, t), v in eurostat("prc_hicp_aind", geo="ES", coicop="CP00", unit="RCH_A_AVG").items() if t.isdigit()}

serie = []
for y in range(2000, max(SMI) + 1):
    f = {"anio": y, "smi_mes": SMI[y], "smi_anual": round(SMI[y] * 14, 2), "ipca": IPCA.get(y)}
    if y in EES:
        f.update({k: EES[y].get(k) for k in ("media", "mediana", "p10", "p90")})
        f["smi_pct_media"] = round(f["smi_anual"] / f["media"] * 100, 1)
        f["smi_pct_mediana"] = round(f["smi_anual"] / f["mediana"] * 100, 1)
    if y in NOTAS_SMI:
        f["nota"] = NOTAS_SMI[y]
    serie.append(f)

ult_sem = max(t for (g, t), v in MW.items() if g == "ES" and v)
NOMBRES = {"BE": "Bélgica", "BG": "Bulgaria", "CZ": "Chequia", "DE": "Alemania", "EE": "Estonia", "IE": "Irlanda", "EL": "Grecia", "ES": "España",
           "FR": "Francia", "HR": "Croacia", "CY": "Chipre", "LV": "Letonia", "LT": "Lituania", "LU": "Luxemburgo", "HU": "Hungría", "MT": "Malta",
           "NL": "Países Bajos", "PL": "Polonia", "PT": "Portugal", "RO": "Rumanía", "SI": "Eslovenia", "SK": "Eslovaquia"}
europa = sorted([{"pais": NOMBRES[g], "codigo": g, "eur_mes_12": v} for (g, t), v in MW.items() if t == ult_sem and g in NOMBRES and v],
                key=lambda x: -x["eur_mes_12"])

guardar("salarios.json", {
    "generado": AHORA,
    "fuente": {"smi": "Reales decretos anuales del SMI (BOE); importe mensual en 14 pagas vigente a 31 de diciembre",
               "salario": "INE, Encuesta Anual de Estructura Salarial (tabla 28191): ganancia bruta anual por trabajador, ambos sexos, total nacional",
               "salario_url": "https://www.ine.es/jaxiT3/Tabla.htm?t=28191",
               "ipca": "Eurostat prc_hicp_aind (IPCA, tasa media anual)",
               "europa": "Eurostat earn_mw_cur: salario mínimo mensual en euros expresado en 12 pagas, a 1 de julio",
               "europa_url": "https://ec.europa.eu/eurostat/databrowser/view/earn_mw_cur/default/table"},
    "gobiernos": gobiernos,
    "serie": serie,
    "europa": {"periodo": ult_sem, "paises": europa},
})
print("funcionarios.json:", efectivos[0]["anio"], "-", efectivos[-1]["anio"], "| coste", coste[0]["anio"], "-", coste[-1]["anio"])
print("salarios.json: EES", min(EES), "-", max(EES), "| europa", ult_sem, len(europa))
