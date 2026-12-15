#!/usr/bin/env python3
"""Brújula: construye el ranking de las 50 mayores empresas por facturación consolidada.

Entrada: scripts/brujula/empresas/lote-*.json (cifras recopiladas de informes anuales y cuentas publicadas;
cada cifra con su documento fuente). Salida: brujula/data/empresas.json.

Reglas de calidad (no negociables):
  - Solo entran empresas con facturación verificada Y al menos una fuente con URL para esa cifra.
  - Las que no cumplen se listan en «excluidas» con el motivo (transparencia), nunca se rellenan.
  - El ranking ordena por facturacion_meur; el tipo de cifra (cifra de negocios, ingresos, margen bruto, primas)
    se muestra siempre, porque no son estrictamente comparables entre bancos, aseguradoras y el resto.

Uso (raíz del repo): python3 scripts/brujula/build_empresas.py
"""
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ENT = RAIZ / "scripts/brujula/empresas"
OUT = RAIZ / "brujula/data/empresas.json"
TOP = 50
EN_VENTAS = {"cifra_negocios", "ingresos"}  # solo para estas el margen neto sobre ventas es comparable


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-")


# Medios y agregadores: una cifra que solo se apoya en ellos no es verificable (se exige documento de la empresa, la CNMV u organismo oficial)
SECUNDARIAS = ("corresponsables.com", "expansion.com", "eleconomista.es", "cincodias.elpais.com", "europapress.es", "elpais.com", "elmundo.es",
               "lavanguardia.com", "abc.es", "larazon.es", "vozpopuli.com", "invertia", "bolsamania.com", "infobae.com", "wikipedia.org")
NOTA_PRENSA = re.compile(r"nota de prensa|comunicado|press release|comunicaci[oó]n", re.I)


# El sector lo escribió cada fuente con su propia descripción; para agrupar y comparar se normaliza a pocos grandes sectores (el original se conserva como «actividad»)
GRUPOS = [
    (r"^banca", "Banca"), (r"seguros", "Seguros"), (r"telecom", "Telecomunicaciones"),
    (r"sistema el[eé]ctrico|gas natural", "Energía"),
    (r"construcci|infraestructuras|ingenier|concesion", "Construcción e infraestructuras"),
    (r"energ", "Energía"),
    (r"transporte a|ferrov|aeroport", "Transporte"),
    (r"autom[oó]vil|automoci", "Automoción"),
    (r"distribuci|grandes almac|belleza", "Distribución y consumo"),
    (r"hemoderiv|diagn[oó]stico|farma", "Salud"),
    (r"tecnolog|defensa", "Tecnología y defensa"),
    (r"alimentaci|acero|aleaciones", "Industria y alimentación"),
]


def grupo_sector(s):
    for rx, g in GRUPOS:
        if re.search(rx, s, re.I):
            return g
    return "Otros"


def es_secundaria(url):
    return any(d in url for d in SECUNDARIAS)


def tiene_fuente(e, campo):
    """Hay al menos una fuente primaria (no medio) con URL que respalde ese campo (o que declare cubrir «todas» las cifras)."""
    return any(f.get("url") and not es_secundaria(f["url"]) and (campo in str(f.get("campo", "")).lower() or "todas" in str(f.get("campo", "")).lower())
               for f in e.get("fuentes", []) or [])


def base_documental(e):
    """«cuentas_informe» si la cifra de facturación sale de un informe anual o de cuentas; «nota_prensa» si solo sale de una nota de resultados de la empresa."""
    docs = [f for f in e.get("fuentes", []) or [] if f.get("url") and not es_secundaria(f["url"])
            and ("factur" in str(f.get("campo", "")).lower() or "todas" in str(f.get("campo", "")).lower())]
    return "nota_prensa" if docs and all(NOTA_PRENSA.search(f.get("documento") or "") for f in docs) else "cuentas_informe"


def provisional(e):
    return any(re.search(r"provisional", (f.get("documento") or ""), re.I) for f in e.get("fuentes", []) or [])


def contraste(validas, excluidas, crudas):
    """Cruza los rankings de prensa (scripts/brujula/empresas/contraste-externo.json) con el propio: solo nombres y posiciones,
    nunca cifras (la prensa no es fuente válida para una cifra). Marca las mencionadas que faltan aquí y por qué."""
    p = ENT / "contraste-externo.json"
    if not p.exists():
        return []
    por_slug = {e["slug"]: e for e in validas}
    excl = {slug(e["nombre"]): e["motivo"] for e in excluidas}
    cand = {slug(e["nombre"]) for e in crudas}
    salida = []
    for r in json.loads(p.read_text(encoding="utf8")):
        filas = []
        for m in r["menciones"]:
            s = slug(m["nombre"])
            e = por_slug.get(s)
            if e:
                estado, detalle = "en_ranking", f"Puesto {e['rank']} en Brújula"
            elif s in excl:
                estado, detalle = "excluida", excl[s]
            elif s in cand:
                estado, detalle = "fuera_del_top", "Candidata fuera del top"
            else:
                estado, detalle = "no_candidata", "No está entre las candidatas: pendiente de incorporar"
            filas.append(dict(m, slug=s, estado=estado, detalle=detalle, rank_brujula=e["rank"] if e else None))
        salida.append(dict(r, menciones=filas,
                           n_coinciden=sum(f["estado"] == "en_ranking" for f in filas), n_menciones=len(filas)))
    return salida


def main():
    crudas = []
    for p in sorted(ENT.glob("lote-*.json")):
        crudas += json.loads(p.read_text(encoding="utf8"))
    ibex = {e["ticker"]: e["slug"] for e in json.loads((RAIZ / "brujula/data/ibex.json").read_text(encoding="utf8"))["empresas"]}

    validas, excluidas, vistos = [], [], set()
    for e in crudas:
        s = slug(e["nombre"])
        if s in vistos:
            continue
        vistos.add(s)
        f = e.get("facturacion_meur")
        if f is None:
            excluidas.append({"nombre": e["nombre"], "motivo": "Sin cifra de facturación verificada", "notas": e.get("notas")})
            continue
        if not tiene_fuente(e, "factur"):
            excluidas.append({"nombre": e["nombre"], "motivo": "La facturación no tiene una fuente primaria con URL (solo medios de comunicación)", "notas": e.get("notas")})
            continue
        if provisional(e):
            excluidas.append({"nombre": e["nombre"], "motivo": "Cifra provisional: se publicará cuando haya cuentas aprobadas", "notas": e.get("notas")})
            continue
        e = dict(e, slug=s, base_documental=base_documental(e), actividad=e["sector"], sector_grupo=grupo_sector(e["sector"]))
        prev = e.get("facturacion_anterior_meur")
        e["variacion_pct"] = round((f / prev - 1) * 100, 1) if prev else None
        rn = e.get("resultado_neto_meur")
        e["margen_neto_pct"] = round(rn / f * 100, 1) if rn is not None and e.get("tipo_cifra") in EN_VENTAS else None
        emp = e.get("empleados")
        e["facturacion_por_empleado_keur"] = round(f * 1000 / emp) if emp else None
        e["ibex_slug"] = ibex.get(e.get("ticker")) if e.get("ticker") else None
        validas.append(e)

    validas.sort(key=lambda x: -x["facturacion_meur"])
    for i, e in enumerate(validas, 1):
        e["rank"] = i
    top = validas[:TOP]
    fuera = validas[TOP:]

    def agrega(clave):
        d = {}
        for e in top:
            k = e.get(clave) or "Sin dato"
            a = d.setdefault(k, {"n": 0, "facturacion_meur": 0.0, "empleados": 0})
            a["n"] += 1
            a["facturacion_meur"] += e["facturacion_meur"]
            a["empleados"] += e.get("empleados") or 0
        return dict(sorted(d.items(), key=lambda kv: -kv[1]["facturacion_meur"]))

    total = sum(e["facturacion_meur"] for e in top)
    top10 = sum(e["facturacion_meur"] for e in top[:10])
    salida = {
        "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "criterio": ("Ranking propio, no exhaustivo, de las grandes empresas con cifra verificada: se parte de una lista de candidatas y solo entran las que tienen "
                     "la facturación respaldada por un documento oficial; puede haber empresas grandes todavía sin incorporar. Se ordena por facturación consolidada del último ejercicio cerrado. "
                     "La cifra es la línea de ventas totales del grupo (cifra de negocios o ingresos); en bancos, margen bruto; en aseguradoras, primas. "
                     "El perímetro es el de cada empresa (grupo consolidado o, en filiales de multinacionales, el perímetro España publicado)."),
        "n_candidatas": len(crudas),
        "n_ranking": len(top),
        "total_facturacion_meur": round(total, 1),
        "top10_pct": round(top10 / total * 100, 1) if total else None,
        "total_empleados": sum(e.get("empleados") or 0 for e in top),
        "por_sector": agrega("sector_grupo"),
        "por_propiedad": agrega("propiedad"),
        "por_ccaa": agrega("sede_ccaa"),
        "empresas": top,
        "fuera_del_top": [{"nombre": e["nombre"], "facturacion_meur": e["facturacion_meur"], "rank": e["rank"]} for e in fuera],
        "excluidas": excluidas,
        "contraste_externo": contraste(validas, excluidas, crudas),
    }
    OUT.write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(f"candidatas {len(crudas)} · válidas {len(validas)} · ranking {len(top)} · excluidas {len(excluidas)}")
    for e in excluidas:
        print("  excluida:", e["nombre"], "-", e["motivo"])


if __name__ == "__main__":
    main()
