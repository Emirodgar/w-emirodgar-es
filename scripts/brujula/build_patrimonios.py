#!/usr/bin/env python3
"""Brújula: patrimonio bursátil verificable de personas y familias en sociedades cotizadas españolas.

Método (todo auditable):
  valor de una participación = % de derechos de voto (IAGC/CNMV, con fecha) × nº de acciones del capital social × precio de cierre.
  El patrimonio bursátil verificable de una persona o familia es la suma de esas participaciones.
Es un MÍNIMO VERIFICABLE, no la fortuna total: no incluye empresas no cotizadas, inmuebles ni liquidez.

Entrada: scripts/brujula/patrimonios/pat-1..4.json (cotizadas y sus accionistas persona/familia, con documento fuente),
         pat-5.json (titulares de grandes no cotizadas, sin valoración de mercado) y aliases.json (unifica nombres de una misma persona).
Precios: yfinance (cierre diario); se guardan en precios.json para poder reproducir el cálculo.
Salida: brujula/data/patrimonios.json

Uso (raíz del repo): python3 scripts/brujula/build_patrimonios.py [--sin-red]
"""
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
ENT = RAIZ / "scripts/brujula/patrimonios"
OUT = RAIZ / "brujula/data/patrimonios.json"
PRECIOS = ENT / "precios.json"
SIN_RED = "--sin-red" in sys.argv
MIN_MEUR = 100  # umbral de interés público: no se publican patrimonios bursátiles verificables menores


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()).strip("-")


def J(p, defecto=None):
    return json.loads(Path(p).read_text(encoding="utf8")) if Path(p).exists() else defecto


def cargar_precios(tickers):
    cache = J(PRECIOS, {})
    if SIN_RED:
        return cache
    import yfinance as yf
    for t in sorted(tickers):
        try:
            tk = yf.Ticker(f"{t}.MC")
            h = tk.history(period="10d")
            if not len(h):
                cache[t] = None
                continue
            info = {}
            try:
                info = tk.info or {}
            except Exception:
                pass
            cache[t] = {"precio": round(float(h["Close"].iloc[-1]), 4), "fecha": h.index[-1].strftime("%Y-%m-%d"),
                        "nombre_yahoo": info.get("longName") or info.get("shortName"), "acciones_yahoo": info.get("sharesOutstanding")}
        except Exception as e:  # sin precio: la sociedad no se valora
            cache[t] = None
            print("  sin precio:", t, repr(e)[:80])
    PRECIOS.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf8")
    return cache


def main():
    sociedades = []
    for p in sorted(ENT.glob("pat-[1-4].json")):
        sociedades += J(p, [])
    no_cot = J(ENT / "pat-5.json", [])
    cur = J(ENT / "curacion.json", {"excluir": [], "ajustes": [], "alias": []})

    def coincide(regla, ticker, nombre):
        return nombre.startswith(regla["nombre_prefijo"]) and (not regla.get("ticker") or regla["ticker"] == ticker)

    def canonico(nombre):
        for r in cur["alias"]:
            if nombre.startswith(r["prefijo"]):
                return r["canonico"]
        return nombre
    excluidos = []
    tickers = {s["ticker"] for s in sociedades if s.get("accionistas") and s.get("ticker")}
    precios = cargar_precios(tickers)

    personas, avisos = {}, []
    for s in sociedades:
        t = s.get("ticker")
        pr = precios.get(t) if t else None
        for a in s.get("accionistas", []) or []:
            regla = next((r for r in cur["excluir"] if coincide(r, t, a["nombre"])), None)
            if regla:
                if regla.get("sin_nombre"):  # privacidad: no se publica quién es
                    excluidos.append({"nombre": "Persona sin mayoría de edad acreditada", "sociedad": s["empresa"], "motivo": regla["motivo"]})
                else:
                    excluidos.append({"nombre": a["nombre"], "sociedad": s["empresa"], "motivo": regla["motivo"]})
                continue
            ajuste = next((r for r in cur["ajustes"] if coincide(r, t, a["nombre"])), None)
            pct = a.get("pct_total")
            if ajuste:
                pct = ajuste["pct_total"]
                a = dict(a, notas=((a.get("notas") or "") + " | Ajuste de Brújula: " + ajuste["motivo"]).strip(" |"))
            if pct is None and not ajuste and (a.get("pct_directo") is not None or a.get("pct_indirecto") is not None):
                pct = (a.get("pct_directo") or 0) + (a.get("pct_indirecto") or 0)
            fuente = a.get("fuente") or {}
            if pct is None or not s.get("n_acciones_total") or not (fuente.get("url") and (s.get("fuente_capital") or {}).get("url")):
                avisos.append(f"{a.get('nombre')} en {s['empresa']}: falta % o capital o fuente")
                continue
            if not pr:
                avisos.append(f"{a.get('nombre')} en {s['empresa']}: sin precio de mercado ({t})")
                continue
            if pr["fecha"] < (max(v["fecha"] for v in precios.values() if v)[:8] + "01"):  # precio de otro mes: la sociedad ya no cotiza o no hay dato reciente
                avisos.append(f"{a.get('nombre')} en {s['empresa']}: precio no reciente ({pr['fecha']}), no se valora")
                continue
            nombre = canonico(a["nombre"])
            valor = pct / 100 * s["n_acciones_total"] * pr["precio"] / 1e6
            ysh = pr.get("acciones_yahoo")
            if ysh and abs(ysh / s["n_acciones_total"] - 1) > 0.1:
                avisos.append(f"capital de {s['empresa']}: {s['n_acciones_total']:,} (fuente) vs {ysh:,} (Yahoo): revisar")
            p = personas.setdefault(slug(nombre), {"nombre": nombre, "slug": slug(nombre), "tipo": a.get("tipo"), "participaciones": [], "roles": [], "notas": []})
            if a.get("tipo") == "familia":
                p["tipo"] = "familia"
            p["participaciones"].append({
                "empresa": s["empresa"], "ticker": t, "pct": round(pct, 3), "vehiculo": a.get("vehiculo"), "fecha_dato": a.get("fecha_dato"),
                "n_acciones_sociedad": s["n_acciones_total"], "fecha_capital": s.get("fecha_capital"), "precio": pr["precio"], "fecha_precio": pr["fecha"],
                "valor_meur": round(valor, 1), "fuente": fuente, "fuente_capital": s.get("fuente_capital"), "notas": a.get("notas")})
            if a.get("rol_en_empresa"):
                p["roles"].append({"empresa": s["empresa"], "rol": a["rol_en_empresa"]})
            if a.get("nacionalidad_o_residencia"):
                p["nacionalidad_o_residencia"] = a["nacionalidad_o_residencia"]
            if a.get("notas"):
                p["notas"].append(f"{s['empresa']}: {a['notas']}")

    lista, bajo_umbral = [], 0
    for p in personas.values():
        p["participaciones"].sort(key=lambda x: -x["valor_meur"])
        p["total_meur"] = round(sum(x["valor_meur"] for x in p["participaciones"]), 1)
        p["n_sociedades"] = len(p["participaciones"])
        if p["total_meur"] < MIN_MEUR:
            bajo_umbral += 1  # solo se cuenta: no se publica el nombre de quien está por debajo del umbral de interés público
            continue
        lista.append(p)
    lista.sort(key=lambda x: -x["total_meur"])
    for i, p in enumerate(lista, 1):
        p["rank"] = i
    top = lista[:50]

    # vínculos con no cotizadas (informativo, sin valoración de mercado)
    emp = J(RAIZ / "brujula/data/empresas.json", {"empresas": []})["empresas"]
    por_nombre = {e["nombre"].lower(): e for e in emp}
    nocot, nc_omitidas = [], []
    cfg_nc = cur.get("no_cotizadas", {})
    for e in no_cot:
        if e["empresa"] in cfg_nc.get("no_publicar", {}):
            nc_omitidas.append({"empresa": e["empresa"], "motivo": cfg_nc["no_publicar"][e["empresa"]]})
            continue
        if e["empresa"] in cfg_nc.get("sin_valor_contable", []):
            e = dict(e, valor_contable=None)
        if e["empresa"] in cfg_nc.get("titulares", {}):
            e = dict(e, titulares=[dict(t, fuente=(e.get("titulares") or [{}])[0].get("fuente")) for t in cfg_nc["titulares"][e["empresa"]]])
        ref = por_nombre.get(str(e.get("empresa", "")).lower())
        nocot.append({**e, "facturacion_meur": ref["facturacion_meur"] if ref else None, "ejercicio": ref.get("ejercicio") if ref else None,
                      "ficha_empresa": f"/brujula/fichas/gran-empresa/{ref['slug']}/" if ref else None})
        for t in e.get("titulares", []) or []:
            nombre = canonico(t["nombre"])
            if slug(nombre) in personas:
                personas[slug(nombre)].setdefault("no_cotizadas", []).append({"empresa": e["empresa"], "pct_total": t.get("pct_total"), "vehiculo": t.get("vehiculo"), "fuente": t.get("fuente")})

    fecha_precios = max((v["fecha"] for v in precios.values() if v), default=None)
    salida = {
        "generado": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fecha_precios": fecha_precios,
        "criterio": ("Patrimonio bursátil verificable: suma de las participaciones de cada persona o familia en sociedades cotizadas españolas, calculada como % de derechos de voto "
                     "(informe de gobierno corporativo o CNMV, con su fecha) × acciones del capital × precio de cierre. Es un mínimo verificable, no la fortuna total: no incluye empresas "
                     "no cotizadas, inmuebles ni liquidez, por lo que puede infravalorar mucho los patrimonios con peso fuera de bolsa. Las participaciones pueden haber cambiado desde su fecha."),
        "n_sociedades_revisadas": len(sociedades),
        "n_ranking": len(top),
        "total_meur": round(sum(p["total_meur"] for p in top), 1),
        "ranking": top,
        "no_cotizadas": nocot,
        "no_cotizadas_omitidas": nc_omitidas,
        "criterios_curacion": cur.get("criterios", []),
        # Transparencia sin señalar a personas concretas: se publica cuántas participaciones se descartaron y por qué (los nombres quedan en curacion.json, en el repositorio)
        "excluidos_por_motivo": [{"motivo": m, "n": n_} for m, n_ in sorted(__import__("collections").Counter(e["motivo"] for e in excluidos).items(), key=lambda kv: -kv[1])],
        "n_bajo_umbral": bajo_umbral,
        "umbral_meur": MIN_MEUR,
        "avisos": [],  # los avisos internos (nombres de personas sin interés público) solo se imprimen por consola
    }
    for p in top:
        p["no_cotizadas"] = p.get("no_cotizadas", [])
    OUT.write_text(json.dumps(salida, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(f"sociedades {len(sociedades)} · personas/familias {len(lista)} · ranking {len(top)} · avisos {len(avisos)}")
    for a in avisos:
        print("  aviso:", a)
    print("Nombres (revisar duplicados / alias):")
    for p in lista:
        print(f"  {p['rank']:>2} {p['nombre']} — {p['total_meur']:,.0f} M€ en {p['n_sociedades']} sociedades")


if __name__ == "__main__":
    main()
