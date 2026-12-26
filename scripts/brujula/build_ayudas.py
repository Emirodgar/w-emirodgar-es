#!/usr/bin/env python3
"""Brújula: ayudas y subvenciones públicas → brujula/data/ayudas.json.

  - Base de Datos Nacional de Subvenciones (BDNS, Intervención General de la Administración del Estado): convocatorias
    del Estado de los últimos 12 meses, número de convocatorias por año y grandes beneficiarios (100.000 € o más al año).
    La API corta si se va deprisa (error 429): se hace una petición por segundo y el detalle ya leído se guarda en
    scripts/brujula/ayudas/convocatorias.json, así que cada semana solo se piden las nuevas y las que siguen abiertas.
    Su aviso legal permite reutilizar los datos citando el origen y la fecha, sin datos personales: aquí solo se publican
    nombres de empresas y entidades, nunca de personas físicas.
  - Eurostat (gov_10a_exp): ayudas en dinero a hogares, subvenciones a la producción y ayudas a la inversión

Uso (raíz del repo): python3 scripts/brujula/build_ayudas.py [--cache CARPETA]
"""
import hashlib
import json
import re
import sys
import time
import urllib.request
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from build_energia import EURO, euro
from build_trabajadores import RAIZ, UA, bajar, exige, gobiernos

OUT = RAIZ / "brujula/data/ayudas.json"
GUARDADO = RAIZ / "scripts/brujula/ayudas/convocatorias.json"
BDNS = "https://www.infosubvenciones.es/bdnstrans/api/"
HOY = date.today()
# erratas de la BDNS comprobadas en el extracto oficial de la convocatoria: código → importe correcto en euros
ERRATAS = {"931934": 80_000_000}  # figura con 80.000 M€; el extracto (apartado cuarto) dice 80.000.000,00 €
TOPE = 10_000_000_000  # un importe mayor no es creíble para una convocatoria: no se suma hasta revisarlo
DEST = {"PERSONAS FÍSICAS QUE NO": "Particulares", "PYME": "Pymes y autónomos", "GRAN EMPRESA": "Grandes empresas", "PERSONAS JURÍDICAS QUE NO": "Entidades sin ánimo de lucro y administraciones"}
TIPOS = {"Empresas": "AB", "Ayuntamientos y diputaciones": "P", "Universidades y otros organismos públicos": "Q", "Asociaciones, fundaciones y partidos": "G", "Estado y comunidades": "S", "Otros": ""}
HOGAR = {"Enfermedad e incapacidad": ["GF1001"], "Paro": ["GF1005"], "Familia e hijos": ["GF1004"], "Pobreza y exclusión": ["GF1007"]}
SECTOR = {"GF0405": "Transporte", "GF0401": "Comercio, empleo y economía general", "GF0403": "Combustibles y energía", "GF0402": "Agricultura, ganadería y pesca", "GF0404": "Industria, minería y construcción",
          "GF0406": "Comunicaciones", "GF0407": "Turismo y otros sectores", "GF0408": "Investigación económica", "GF08": "Cultura, deporte y ocio", "GF06": "Vivienda y urbanismo", "GF05": "Medio ambiente"}


def clave(x):
    """Huella para reconocer una misma ayuda registrada varias veces: mismo órgano, importe y título, sin contar el reglamento europeo que se cita al final."""
    t = re.sub(r"(?:\dª ?)?\b(?:reg\.?|reglamento) *\(?ue\)?.*$", "", re.sub(r"\s+", " ", x["descripcion"]).strip().lower())
    return hashlib.md5(json.dumps([x["organo"]["nivel3"], x["presupuestoTotal"], re.sub(r"\W+", "", t)], ensure_ascii=False).encode("utf8")).hexdigest()[:10]


def main():
    cache = Path(sys.argv[sys.argv.index("--cache") + 1]) if "--cache" in sys.argv else None

    def bdns(ruta, nombre):
        if cache and (cache / nombre).exists():
            return json.loads((cache / nombre).read_text(encoding="utf8"))
        for i in range(4):
            time.sleep(1.1)
            try:
                return json.load(urllib.request.urlopen(urllib.request.Request(BDNS + ruta, headers=UA), timeout=90))
            except (OSError, ValueError) as e:  # si avisa de exceso (429) u otra avería, se espera cada vez más
                if i == 3:
                    raise SystemExit(f"No se pudo descargar {ruta}: {e}")
                time.sleep(30 * (i + 1))

    previo = json.loads(OUT.read_text(encoding="utf8")) if OUT.exists() else {}
    previo.pop("generado", None)

    # ---- convocatorias del Estado de los últimos 12 meses
    desde, f = HOY - timedelta(days=364), "%d/%m/%Y"
    lista, p = [], 0
    while True:
        r = bdns(f"convocatorias/busqueda?vpd=GE&page={p}&pageSize=1000&tipoAdministracion=C&fechaDesde={desde:{f}}&fechaHasta={HOY:{f}}&order=numeroConvocatoria&direccion=desc", f"lista-{p}.json")
        lista += [x["numeroConvocatoria"] for x in r["content"]]
        p += 1
        if r["last"]:
            break
    exige(len(set(lista)) == r["totalElements"] > 1000, f"la lista de convocatorias está incompleta: {len(set(lista))} de {r['totalElements']}")
    det = json.loads(GUARDADO.read_text(encoding="utf8")) if GUARDADO.exists() else {}
    for c in lista:
        d = det.get(c)
        reciente = d and d["comp"] and (d["fecha"] >= str(HOY - timedelta(days=45)) or (d["fin"] or "") >= str(HOY) or d["abierta"])
        if d and not reciente:
            continue
        x = bdns(f"convocatorias?vpd=GE&numConv={c}", f"det-{c}.json")
        comp = "competitiva" in x["tipoConvocatoria"]
        exige(comp or "directa" in x["tipoConvocatoria"], f"{c}: tipo de convocatoria desconocido, {x['tipoConvocatoria']}")
        det[c] = {"fecha": x["fechaRecepcion"], "org": re.sub(r"\s+", " ", x["organo"]["nivel2"]).strip(), "imp": x["presupuestoTotal"] or 0, "comp": comp, "fin": x["fechaFinSolicitud"], "ini": x["fechaInicioSolicitud"],
                  "abierta": bool(x["abierto"]), "para": sorted({n for b in x["tiposBeneficiarios"] for k, n in DEST.items() if b["descripcion"].startswith(k)}), "obj": x["descripcionFinalidad"],
                  "clave": clave(x), "subv": any("SUBVENCI" in i["descripcion"] for i in x["instrumentos"]), **({"tit": re.sub(r"\s+", " ", x["descripcion"]).strip(), "plazo": x["textFin"], "plazoini": x["textInicio"]} if comp else {})}
    det = {c: det[c] for c in lista}
    GUARDADO.parent.mkdir(exist_ok=True)
    texto = "{\n" + ",\n".join(f"{json.dumps(c)}:{json.dumps(d, ensure_ascii=False, separators=(',', ':'))}" for c, d in det.items()) + "\n}\n"
    if not GUARDADO.exists() or GUARDADO.read_text(encoding="utf8") != texto:
        GUARDADO.write_bytes(texto.encode("utf8"))

    def frase(s):  # MINISTERIO DE X Y Z → X y z
        s = re.sub(r"^MINISTERIO (?:DE LA|PARA LA|DEL|DE) ", "", s).lower().replace("unión europea", "Unión Europea").replace("las cortes", "las Cortes").replace("agenda 2030", "Agenda 2030").replace("y el reto", "y reto")
        return s[0].upper() + s[1:]
    dudosas = [c for c, d in det.items() if c not in ERRATAS and d["imp"] > TOPE]
    imp = {c: 0 if c in dudosas else ERRATAS.get(c, d["imp"]) / 1e6 for c, d in det.items()}
    # una misma ayuda registrada varias veces en menos de 60 días cuenta una sola vez en los importes (en julio de 2026, Interior registró 28 veces la misma de 200 M€)
    vistas, repetidas = {}, []
    for c, d in sorted(det.items(), key=lambda x: (x[1]["fecha"], x[0])):
        antes = vistas.get(d["clave"])
        if antes and (date.fromisoformat(d["fecha"]) - date.fromisoformat(antes)).days <= 60:
            repetidas.append([c, round(imp[c], 3)])
            imp[c] = 0
        vistas[d["clave"]] = d["fecha"]
    org, obj, para = defaultdict(lambda: [0, 0, 0]), defaultdict(lambda: [0, 0]), defaultdict(int)
    for c, d in det.items():
        o = org[frase(d["org"])]
        o[0] += imp[c] if d["comp"] else 0
        o[1] += 0 if d["comp"] else imp[c]
        o[2] += 1
        obj[d["obj"] or "Sin especificar"][0] += imp[c]
        obj[d["obj"] or "Sin especificar"][1] += 1
        for b in d["para"]:
            para[b] += 1
    total = sum(imp.values())
    conv = {"desde": str(desde), "hasta": str(HOY), "n": len(det), "importe": round(total), "directa": round(sum(o[1] for o in org.values())), "n_directa": sum(not d["comp"] for d in det.values()),
            "prestamos": round(sum(imp[c] for c, d in det.items() if not d["subv"])), "dudosas": dudosas, "repetidas": [len(repetidas), round(sum(x[1] for x in repetidas))], "erratas": [c for c in ERRATAS if c in det],
            "organos": sorted(([k, round(a, 1), round(b, 1), n] for k, (a, b, n) in org.items()), key=lambda x: -x[1] - x[2]), "objetos": sorted(([k, round(v, 1), n] for k, (v, n) in obj.items()), key=lambda x: -x[1]),
            "para": sorted(para.items(), key=lambda x: -x[1])}
    # para pedir: por concurso, publicadas hace poco o con plazo aún sin vencer
    abiertas = [[c, d["fecha"], d["tit"][:260] + ("…" if len(d["tit"]) > 260 else ""), frase(d["org"]), d["para"], round(ERRATAS.get(c, d["imp"]) / 1e6, 3), d["ini"], d["fin"], None if d["fin"] else d["plazo"], d["abierta"]]
                for c, d in det.items() if d["comp"] and ((d["fin"] or "") >= str(HOY) or d["abierta"] or (not d["fin"] and d["fecha"] >= str(HOY - timedelta(days=60))))]

    # ---- número de convocatorias por año (los años cerrados no se vuelven a pedir)
    viejo = {x[0]: x for x in previo.get("numero", [])}
    numero = []
    for a in range(2016, HOY.year + 1):
        numero.append(viejo[a] if a in viejo and a < HOY.year - 1 else [a, *(bdns(f"convocatorias/busqueda?vpd=GE&page=0&pageSize=1&tipoAdministracion={t}&fechaDesde=01/01/{a}&fechaHasta=31/12/{a}", f"n-{t}-{a}.json")["totalElements"] for t in "CALO")])

    # ---- grandes beneficiarios
    vg = {x[0]: x for x in previo.get("beneficiarios", {}).get("serie", [])}
    serie, tops, n_ben = [], previo.get("beneficiarios", {}).get("tops"), {}
    for a in range(2022, HOY.year + 1):
        if a in vg and a < HOY.year - 1:
            serie.append(vg[a])
            continue
        L, p = [], 0
        while True:
            r = bdns(f"grandesbeneficiarios/busqueda?vpd=GE&anios={a}&page={p}&pageSize=10000&order=ayudaETotal&direccion=desc", f"gb-{a}-{p}.json")
            L += r["content"]
            p += 1
            if r["last"]:
                break
        exige(len(L) == r["totalElements"] and all(x["ejercicio"] == a and x["ayudaETotal"] >= 99_999 for x in L), f"{a}: la lista de grandes beneficiarios no es la esperada")
        s, top = dict.fromkeys(TIPOS, 0), {"Empresas": [], "Ayuntamientos, universidades y otros organismos": [], "Asociaciones, fundaciones y partidos": []}
        for x in L:
            m = re.match(r"([A-W])\d{7}[0-9A-J]\s+(.+)", x["beneficiario"].strip())
            k = next((n for n, l in TIPOS.items() if m and m[1] in l), list(TIPOS)[-1])
            s[k] += x["ayudaETotal"] / 1e6
            t = {"A": "Empresas", "B": "Empresas", "P": "Ayuntamientos, universidades y otros organismos", "Q": "Ayuntamientos, universidades y otros organismos", "G": "Asociaciones, fundaciones y partidos"}.get(m[1]) if m else None
            if t and len(top[t]) < 15:
                top[t].append([re.sub(r"\s+", " ", m[2]).strip(" ."), round(x["ayudaETotal"] / 1e6, 1)])
        serie.append([a, len(L), *(round(v) for v in s.values())])
        if a == HOY.year - 1:
            tops = {"anio": a, "datos": top}
    exige(serie[-2][1] > 20000 and tops["anio"] == HOY.year - 1, "faltan grandes beneficiarios del último año completo")

    # ---- Eurostat
    E = defaultdict(dict)
    url = EURO.format("gov_10a_exp", "geo=ES&sector=S13&unit=MIO_EUR&na_item=D3&na_item=D92&na_item=D62&sinceTimePeriod=2004")
    for c, v in euro(bajar(url, "eurostat.json", cache)):
        E[(c["na_item"], c["cofog99"])][int(c["time"])] = v or 0
    anios = sorted(E[("D3", "TOTAL")])
    v = lambda i, k, a: E[(i, k)].get(a, 0)
    hogar = []
    for a in anios:
        x = [sum(v("D62", k, a) for k in ks) for ks in HOGAR.values()]
        pens = v("D62", "GF1002", a) + v("D62", "GF1003", a)
        hogar.append([a, *x, v("D62", "TOTAL", a) - pens - sum(x), pens])
        exige(hogar[-1][5] >= -5, f"{a}: las ayudas a hogares no cuadran")
    u = anios[-1]
    sect = [[n, v("D3", k, u), v("D92", k, u)] for k, n in SECTOR.items()]
    sect.append(["Resto", v("D3", "TOTAL", u) - sum(x[1] for x in sect), v("D92", "TOTAL", u) - sum(x[2] for x in sect)])
    exige(min(sect[-1][1:]) >= -5, "los sectores suman más que el total")

    datos = json.loads(json.dumps({
        "hogares": {"campos": ["año", *HOGAR, "Vivienda, sanidad y otras", "pensiones de jubilación y supervivencia (no se suman)"], "serie": hogar},
        "produccion": {"campos": ["año", "subvenciones a la producción", "ayudas a la inversión"], "serie": [[a, v("D3", "TOTAL", a), v("D92", "TOTAL", a)] for a in anios]},
        "sectores": {"anio": u, "datos": sorted(sect[:-1], key=lambda x: -x[1] - x[2]) + sect[-1:]},
        "convocatorias": conv, "abiertas": {"campos": ["código", "fecha", "título", "ministerio", "para quién", "M€", "inicio", "fin", "plazo", "abierta"], "datos": abiertas}, "numero": numero,
        "beneficiarios": {"campos": ["año", "beneficiarios", *TIPOS], "serie": serie, "tops": tops}, "gobiernos": gobiernos()}))
    if previo == datos:
        print("Sin cambios.")
        return
    OUT.write_text(json.dumps({"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print({k: x for k, x in conv.items() if k != "objetos"}, conv["objetos"], len(abiertas), numero[-1], *serie, hogar[-1], datos["produccion"]["serie"][-1], datos["sectores"], sep="\n")


if __name__ == "__main__":
    main()
