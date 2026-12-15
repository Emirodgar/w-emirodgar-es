"""Construye gasto-publico-espana/data.json (Observatorio del Gasto Público).

Uso (Windows):  PYTHONUTF8=1 python scripts/gasto_publico/build_gasto.py

Fuentes:
  - Eurostat: gasto por función COFOG y por administración (gov_10a_exp),
    agregados de las AAPP (gov_10a_main), deuda PDE (gov_10dd_edpt1),
    deuda por tenedor (gov_10dd_ggd), población (nama_10_pe), PIB y deflactor (nama_10_gdp).
  - Fuentes españolas (Hacienda, IGAE, BDNS, Banco de España): módulo espana.py,
    si existe, que añade sus bloques al mismo JSON.
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import eurostat as es  # noqa: E402

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SALIDA = os.path.join(RAIZ, "gasto-publico-espana", "data.json")

DESDE = 1995

FUNCIONES = {
    "GF01": "Servicios públicos generales",
    "GF02": "Defensa",
    "GF03": "Orden público y seguridad",
    "GF04": "Asuntos económicos",
    "GF05": "Medio ambiente",
    "GF06": "Vivienda y servicios comunitarios",
    "GF07": "Sanidad",
    "GF08": "Ocio, cultura y religión",
    "GF09": "Educación",
    "GF10": "Protección social",
}

SUBFUNCIONES = {
    "GF0101": "Órganos ejecutivos y legislativos, Hacienda y Exteriores",
    "GF0102": "Ayuda económica al exterior",
    "GF0103": "Servicios generales",
    "GF0104": "Investigación básica",
    "GF0105": "I+D de servicios generales",
    "GF0106": "Otros servicios generales",
    "GF0107": "Intereses de la deuda",
    "GF0108": "Transferencias entre administraciones",
    "GF0201": "Defensa militar",
    "GF0202": "Defensa civil",
    "GF0203": "Ayuda militar al exterior",
    "GF0204": "I+D de defensa",
    "GF0205": "Otros gastos de defensa",
    "GF0301": "Policía",
    "GF0302": "Bomberos y protección civil",
    "GF0303": "Tribunales de justicia",
    "GF0304": "Prisiones",
    "GF0305": "I+D de orden público",
    "GF0306": "Otros de orden público",
    "GF0401": "Asuntos económicos, comerciales y laborales",
    "GF0402": "Agricultura, ganadería, pesca y caza",
    "GF0403": "Combustibles y energía",
    "GF0404": "Minería, industria y construcción",
    "GF0405": "Transporte",
    "GF0406": "Comunicaciones",
    "GF0407": "Otras industrias (turismo, comercio...)",
    "GF0408": "I+D de asuntos económicos",
    "GF0409": "Otros asuntos económicos",
    "GF0501": "Gestión de residuos",
    "GF0502": "Aguas residuales",
    "GF0503": "Reducción de la contaminación",
    "GF0504": "Biodiversidad y paisaje",
    "GF0505": "I+D de medio ambiente",
    "GF0506": "Otros de medio ambiente",
    "GF0601": "Urbanismo y vivienda",
    "GF0602": "Desarrollo comunitario",
    "GF0603": "Abastecimiento de agua",
    "GF0604": "Alumbrado público",
    "GF0605": "I+D de vivienda",
    "GF0606": "Otros de vivienda",
    "GF0701": "Farmacia y productos sanitarios",
    "GF0702": "Atención primaria y ambulatoria",
    "GF0703": "Hospitales",
    "GF0704": "Salud pública",
    "GF0705": "I+D en salud",
    "GF0706": "Otros de sanidad",
    "GF0801": "Deporte y ocio",
    "GF0802": "Cultura",
    "GF0803": "Radio, televisión y editoriales",
    "GF0804": "Religión y otros servicios comunitarios",
    "GF0805": "I+D de ocio y cultura",
    "GF0806": "Otros de ocio y cultura",
    "GF0901": "Infantil y primaria",
    "GF0902": "Secundaria",
    "GF0903": "Postsecundaria no terciaria",
    "GF0904": "Universidad y FP superior",
    "GF0905": "Enseñanza sin nivel definido",
    "GF0906": "Servicios auxiliares (comedor, transporte...)",
    "GF0907": "I+D en educación",
    "GF0908": "Otros de educación",
    "GF1001": "Enfermedad e incapacidad",
    "GF1002": "Vejez (pensiones de jubilación)",
    "GF1003": "Viudedad y orfandad",
    "GF1004": "Familia e hijos",
    "GF1005": "Desempleo",
    "GF1006": "Vivienda (ayudas)",
    "GF1007": "Exclusión social",
    "GF1008": "I+D de protección social",
    "GF1009": "Otros de protección social",
}

ADMINISTRACIONES = {
    "S13": "Total administraciones públicas",
    "S1311": "Administración central",
    "S1312": "Comunidades autónomas",
    "S1313": "Corporaciones locales",
    "S1314": "Seguridad Social",
}

# Desglose económico del gasto (qué se compra), gov_10a_main
ECONOMICA = {
    "D62PAY": "Prestaciones sociales en dinero (pensiones, paro...)",
    "D1PAY": "Sueldos de empleados públicos",
    "P2": "Compras de bienes y servicios",
    "D632PAY": "Prestaciones en especie compradas (conciertos, farmacia)",
    "P51G": "Inversión",
    "D41PAY": "Intereses",
    "D7PAY": "Transferencias corrientes",
    "D3PAY": "Subvenciones a la producción",
    "D9PAY": "Transferencias de capital",
}

TENEDORES = {
    "S121": "Banco de España / Eurosistema",
    "S122_S123": "Bancos y fondos del mercado monetario",
    "S124-S129": "Fondos, aseguradoras y otras financieras",
    "S11_S14_S15": "Empresas y hogares",
    "S13": "Otras administraciones",
    "S2": "Inversores extranjeros",
}

COMPARATIVA = {
    "ES": "España",
    "EU27_2020": "UE-27",
    "EA20": "Zona euro",
    "DE": "Alemania",
    "FR": "Francia",
    "IT": "Italia",
    "PT": "Portugal",
    "NL": "Países Bajos",
    "SE": "Suecia",
    "PL": "Polonia",
    "IE": "Irlanda",
}


def recorta(s, desde=DESDE, dec=0):
    return {str(a): (round(v, dec) if dec else int(round(v))) for a, v in sorted(s.items()) if a >= desde and v is not None}


def construye():
    fuentes = []

    # --- COFOG por administración -------------------------------------------------
    codigos = list(FUNCIONES) + list(SUBFUNCIONES)
    d = es.fetch("gov_10a_exp", geo="ES", unit="MIO_EUR", na_item="TE",
                 sector=list(ADMINISTRACIONES), cofog99=["TOTAL"] + codigos)
    fuentes.append({"id": "gov_10a_exp", "nombre": "Eurostat · Gasto de las AAPP por función (COFOG)",
                    "url": "https://ec.europa.eu/eurostat/databrowser/view/gov_10a_exp/default/table?lang=es",
                    "actualizado": es.updated(d)})
    s = es.series(d, "sector", "cofog99")
    cofog = {}
    for sector in ADMINISTRACIONES:
        cofog[sector] = {}
        for cod in ["TOTAL"] + codigos:
            # en los subsectores solo guardamos funciones y la GF0108 (para restar transferencias)
            if sector != "S13" and len(cod) == 6 and cod not in ("GF0108", "GF0107"):
                continue
            serie = recorta(s.get((sector, cod), {}))
            if serie:
                cofog[sector][cod] = serie

    # --- Comparativa europea (% PIB por función) ---------------------------------
    d = es.fetch("gov_10a_exp", geo=list(COMPARATIVA), unit="PC_GDP", na_item="TE",
                 sector="S13", cofog99=["TOTAL"] + list(FUNCIONES))
    s = es.series(d, "geo", "cofog99")
    ue = {geo: {cod: recorta(s.get((geo, cod), {}), 2005, 1) for cod in ["TOTAL"] + list(FUNCIONES)}
          for geo in COMPARATIVA}
    dp = es.fetch("nama_10_pe", geo=list(COMPARATIVA), unit="THS_PER", na_item="POP_NC")
    pob_ue = es.series(dp, "geo")
    dg = es.fetch("gov_10a_exp", geo=list(COMPARATIVA), unit="MIO_EUR", na_item="TE",
                  sector="S13", cofog99="TOTAL")
    gasto_ue = es.series(dg, "geo")
    per_capita_ue = {}
    for geo in COMPARATIVA:
        pc = {}
        for a, v in gasto_ue.get(geo, {}).items():
            p = pob_ue.get(geo, {}).get(a)
            if a >= 2005 and v and p:
                pc[str(a)] = int(round(v * 1e6 / (p * 1e3)))
        per_capita_ue[geo] = pc

    # --- Macro: población, PIB, deflactor ----------------------------------------
    d = es.fetch("nama_10_pe", geo="ES", unit="THS_PER", na_item="POP_NC")
    pob = recorta(es.series(d, "geo")["ES"], dec=1)
    d = es.fetch("nama_10_gdp", geo="ES", unit=["PD15_EUR", "CP_MEUR"], na_item="B1GQ")
    s = es.series(d, "unit")
    deflactor = recorta(s["PD15_EUR"], dec=3)
    pib = recorta(s["CP_MEUR"])
    fuentes.append({"id": "nama_10", "nombre": "Eurostat · PIB, deflactor y población (nama_10_gdp, nama_10_pe)",
                    "url": "https://ec.europa.eu/eurostat/databrowser/view/nama_10_gdp/default/table?lang=es",
                    "actualizado": es.updated(d)})

    # --- Agregados: ingresos, gastos, desglose económico -------------------------
    d = es.fetch("gov_10a_main", geo="ES", unit="MIO_EUR", sector=list(ADMINISTRACIONES),
                 na_item=["TE", "TR", "B9"] + list(ECONOMICA))
    s = es.series(d, "sector", "na_item")
    agregados = {sec: {it: recorta(s.get((sec, it), {})) for it in ["TE", "TR", "B9"] + list(ECONOMICA)}
                 for sec in ADMINISTRACIONES}
    fuentes.append({"id": "gov_10a_main", "nombre": "Eurostat · Cuentas de las AAPP (gov_10a_main)",
                    "url": "https://ec.europa.eu/eurostat/databrowser/view/gov_10a_main/default/table?lang=es",
                    "actualizado": es.updated(d)})

    # --- Deuda y déficit (PDE) ----------------------------------------------------
    d = es.fetch("gov_10dd_edpt1", geo="ES", sector="S13", unit=["MIO_EUR", "PC_GDP"],
                 na_item=["GD", "B9", "D41PAY"])
    s = es.series(d, "na_item", "unit")
    deuda = {
        "deuda_mio": recorta(s[("GD", "MIO_EUR")]),
        "deuda_pib": recorta(s[("GD", "PC_GDP")], dec=1),
        "deficit_mio": recorta(s[("B9", "MIO_EUR")]),
        "deficit_pib": recorta(s[("B9", "PC_GDP")], dec=1),
        "intereses_mio": recorta(s[("D41PAY", "MIO_EUR")]),
        "intereses_pib": recorta(s[("D41PAY", "PC_GDP")], dec=1),
    }
    fuentes.append({"id": "gov_10dd_edpt1", "nombre": "Eurostat · Déficit y deuda según el Protocolo de Déficit Excesivo",
                    "url": "https://ec.europa.eu/eurostat/databrowser/view/gov_10dd_edpt1/default/table?lang=es",
                    "actualizado": es.updated(d)})
    d = es.fetch("gov_10dd_ggd", geo="ES", unit="MIO_EUR", na_item="GD", maturity="TOTAL",
                 sector=list(ADMINISTRACIONES), sector2=["S1_S2"] + list(TENEDORES))
    s = es.series(d, "sector", "sector2")
    deuda["tenedores"] = {t: recorta(s.get(("S13", t), {})) for t in TENEDORES}
    # deuda de cada administración (no consolidada: incluye la que tiene otra administración).
    # gov_10dd_ggd solo la da desde 2020; la trimestral llega a 1995: se toma el cuarto trimestre.
    dq = es.fetch("gov_10q_ggdebt", geo="ES", unit="MIO_EUR", na_item="GD",
                  sector=[x for x in ADMINISTRACIONES if x != "S13"])
    por_admin = {}
    for c, v in es.rows(dq):
        if c["time"].endswith("Q4") and v is not None:
            por_admin.setdefault(c["sector"], {})[int(c["time"][:4])] = v
    deuda["por_admin"] = {sec: recorta(v) for sec, v in sorted(por_admin.items())}
    fuentes.append({"id": "gov_10dd_ggd", "nombre": "Eurostat · Deuda de las AAPP por subsector y tenedor",
                    "url": "https://ec.europa.eu/eurostat/databrowser/view/gov_10dd_ggd/default/table?lang=es",
                    "actualizado": es.updated(d)})

    datos = {
        "generado": datetime.date.today().isoformat(),
        "nombres": {
            "funciones": FUNCIONES,
            "subfunciones": SUBFUNCIONES,
            "administraciones": ADMINISTRACIONES,
            "economica": ECONOMICA,
            "tenedores": TENEDORES,
            "paises": COMPARATIVA,
        },
        "macro": {"poblacion_miles": pob, "pib_mio": pib, "deflactor_2015": deflactor},
        "cofog": cofog,
        "agregados": agregados,
        "deuda": deuda,
        "ue": {"pc_pib": ue, "per_capita": per_capita_ue},
        "fuentes": fuentes,
    }

    # --- Fuentes españolas (opcional) --------------------------------------------
    try:
        import espana  # noqa: E402
    except ImportError:
        espana = None
    if espana:
        espana.anade(datos)

    return datos


def valida(d):
    """Comprobaciones mínimas: si fallan, no se escribe el JSON."""
    c = d["cofog"]
    ult = max(int(a) for a in c["S13"]["TOTAL"])
    total = c["S13"]["TOTAL"][str(ult)]
    suma = sum(c["S13"][f][str(ult)] for f in FUNCIONES)
    assert abs(suma - total) / total < 0.01, f"COFOG: funciones {suma} != total {total}"
    te = d["agregados"]["S13"]["TE"][str(ult)]
    assert abs(te - total) / total < 0.01, f"COFOG {total} vs gov_10a_main {te}"
    # la suma de administraciones sin transferencias generales debe parecerse al total consolidado
    sub = sum(c[s]["TOTAL"][str(ult)] - c[s]["GF0108"][str(ult)] for s in ("S1311", "S1312", "S1313", "S1314"))
    assert abs(sub - total) / total < 0.03, f"subsectores {sub} vs total {total}"
    e = d.get("espana", {})
    for bloque in ("estado", "ccaa", "bdns"):
        assert e.get(bloque), f"falta el bloque espana.{bloque}"
    assert len(e["ccaa"]["cofog"][max(e["ccaa"]["cofog"])]) == 17, "faltan comunidades en el último año"
    return ult


if __name__ == "__main__":
    datos = construye()
    ult = valida(datos)
    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    # Si solo cambiaría la fecha de generación, no se reescribe (evita commits vacíos cada mes)
    if os.path.exists(SALIDA):
        with open(SALIDA, encoding="utf-8") as f:
            viejo = json.load(f)
        if {k: v for k, v in viejo.items() if k != "generado"} == {k: v for k, v in datos.items() if k != "generado"}:
            print(f"Sin cambios en los datos · último año COFOG {ult}")
            sys.exit(0)
    with open(SALIDA, "w", encoding="utf-8") as f:
        json.dump(datos, f, ensure_ascii=False, separators=(",", ":"))
    print(f"OK {SALIDA} · último año COFOG {ult} · {os.path.getsize(SALIDA)//1024} KB")
