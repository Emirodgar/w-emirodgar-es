#!/usr/bin/env python3
"""Brújula: precio del oro en euros y dólares → brujula/data/oro.json.

Fuentes:
  - Oro: futuro de COMEX (GC=F) en Yahoo Finance, $/onza troy. No es el precio al contado ni la referencia LBMA.
  - Cambio euro/dólar: tipo de referencia diario del BCE (EXR.D.USD.EUR.SP00.A).
  - IBEX 35: cierre de Yahoo Finance (índice de precios, sin dividendos).
  - Precios de consumo: IPCA de España, Eurostat (prc_hicp_minr, índice 2025=100).

Solo usa sesiones terminadas y solo escribe si cambia algún dato. Si una fuente falla o los datos no son
coherentes, termina con error y deja el archivo anterior intacto.
Uso (raíz del repo): python3 scripts/brujula/build_oro.py
Después: python3 scripts/brujula/build_fichas.py --solo oro
"""
import csv
import io
import json
import time
import urllib.request
from bisect import bisect_right
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

DESTINO = Path(__file__).resolve().parents[2] / "brujula/data/oro.json"
ONZA = 31.1034768  # gramos por onza troy
LEY_18K = 0.75
BCE = "https://data-api.ecb.europa.eu/service/data/EXR/D.USD.EUR.SP00.A?startPeriod=2000-08-01&format=csvdata&detail=dataonly"
IPCA = ("https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/prc_hicp_minr"
        "?geo=ES&coicop18=TOTAL&unit=I25&sinceTimePeriod=2000-08")


def reintentar(f):
    for intento in range(3):
        try:
            return f()
        except Exception as e:  # noqa: BLE001 - red: se reintenta
            ultimo = e
            time.sleep(4 * (intento + 1))
    raise SystemExit(f"No se pudo descargar una fuente: {ultimo}")


def leer(url):
    pet = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (compatible; brujula-bot)"})
    return reintentar(lambda: urllib.request.urlopen(pet, timeout=40).read().decode("utf8"))


def cierres(ticker):
    """Cierres diarios [(fecha, precio)] de toda la serie."""
    import yfinance as yf

    def bajar():
        s = yf.download(ticker, period="max", interval="1d", auto_adjust=False, progress=False, threads=False)["Close"][ticker].dropna()
        if s.empty:
            raise ValueError(f"{ticker} sin datos")
        return [(d.date(), float(v)) for d, v in s.items()]
    return reintentar(bajar)


def terminada(d, ahora):
    """La sesión de COMEX acaba a las 17:00 de Nueva York; antes, el «cierre» es un precio provisional."""
    return ahora >= datetime(d.year, d.month, d.day, 17, tzinfo=ahora.tzinfo)


def hace_meses(d, n):
    m = d.year * 12 + d.month - 1 - n
    anio, mes = m // 12, m % 12 + 1
    fin = (date(anio + mes // 12, mes % 12 + 1, 1) - timedelta(days=1)).day
    return date(anio, mes, min(d.day, fin))


def ultimo_hasta(fechas, valores, d):
    i = bisect_right(fechas, d) - 1
    return valores[i] if i >= 0 else None


def construir(oro, cambio, ibex, ipca):
    """oro, cambio, ibex: listas (fecha, valor) ordenadas; ipca: {'AAAA-MM': índice}."""
    fc, vc = zip(*cambio)
    fechas = [d for d, _ in oro]
    usd = [v for _, v in oro]
    eur = [v / ultimo_hasta(fc, vc, d) for d, v in oro]
    hoy = fechas[-1]
    if (hoy - fc[bisect_right(fc, hoy) - 1]).days > 7:
        raise SystemExit("El tipo de cambio del BCE está desfasado más de una semana")

    def resumen(serie):
        def var(desde):
            base = ultimo_hasta(fechas, serie, desde)
            return None if base is None else round((serie[-1] / base - 1) * 100, 3)  # 3 decimales: panel y ficha redondean igual

        def pico(s, f, fn):
            i = s.index(fn(s))
            return {"valor": round(s[i], 2), "fecha": f[i].isoformat()}
        i52 = bisect_right(fechas, hace_meses(hoy, 12))
        mx = pico(serie, fechas, max)
        return {
            "onza": round(serie[-1], 2), "d1": round((serie[-1] / serie[-2] - 1) * 100, 3),
            "m1": var(hace_meses(hoy, 1)), "m6": var(hace_meses(hoy, 6)), "ytd": var(date(hoy.year - 1, 12, 31)),
            "a1": var(hace_meses(hoy, 12)), "a5": var(hace_meses(hoy, 60)), "a10": var(hace_meses(hoy, 120)),
            "max52": pico(serie[i52:], fechas[i52:], max), "min52": pico(serie[i52:], fechas[i52:], min),
            "maximo": mx, "desde_maximo": round((serie[-1] / mx["valor"] - 1) * 100, 1),
        }

    e = resumen(eur)
    e["gramo"] = round(eur[-1] / ONZA, 2)
    e["gramo18"] = round(eur[-1] / ONZA * LEY_18K, 2)

    ixf, ixv = zip(*ibex)
    fin = {d.strftime("%Y-%m"): i for i, d in enumerate(fechas)}  # última sesión de cada mes
    mensual = [[m, round(usd[i], 2), round(eur[i], 2), round(ultimo_hasta(ixf, ixv, fechas[i]), 1), ipca.get(m)] for m, i in fin.items()]
    corte = bisect_right(fechas, hace_meses(hoy, 60))
    return {
        "fecha": hoy.isoformat(), "cambio": ultimo_hasta(fc, vc, hoy), "fecha_cambio": fc[bisect_right(fc, hoy) - 1].isoformat(),
        "eur": e, "usd": resumen(usd), "inicio": fechas[0].isoformat(), "ipca_hasta": max(ipca),
        "diario_campos": ["fecha", "usd_onza", "eur_onza"],
        "diario": [[fechas[i].isoformat(), round(usd[i], 2), round(eur[i], 2)] for i in range(corte, len(fechas))],
        "mensual_campos": ["mes", "usd_onza", "eur_onza", "ibex35", "ipca_es_2025=100"],
        "mensual": mensual,
        "fuentes": {
            "oro": "Yahoo Finance, futuro del oro en COMEX (GC=F), cierre diario en dólares por onza troy",
            "cambio": "Banco Central Europeo, tipo de cambio de referencia euro/dólar",
            "ibex": "Yahoo Finance, IBEX 35 (sin dividendos)",
            "ipca": "Eurostat, IPCA de España (prc_hicp_minr)"},
    }


def main():
    ahora = datetime.now(ZoneInfo("America/New_York"))
    oro = [(d, v) for d, v in cierres("GC=F") if terminada(d, ahora)]
    ibex = [(d, v) for d, v in cierres("^IBEX") if terminada(d, ahora)]
    cambio = [(date.fromisoformat(r["TIME_PERIOD"]), float(r["OBS_VALUE"])) for r in csv.DictReader(io.StringIO(leer(BCE))) if r["OBS_VALUE"] not in ("", "NaN")]
    j = json.loads(leer(IPCA))
    meses = j["dimension"]["time"]["category"]["index"]
    ipca = {m: j["value"][str(i)] for m, i in meses.items() if str(i) in j["value"]}

    if len(oro) < 6500 or len(cambio) < 6500 or len(ibex) < 6500 or len(ipca) < 300:
        raise SystemExit(f"Series incompletas: oro {len(oro)}, cambio {len(cambio)}, ibex {len(ibex)}, ipca {len(ipca)}")
    if abs(oro[-1][1] / oro[-2][1] - 1) > 0.2:
        raise SystemExit(f"Salto diario inverosímil en el oro: {oro[-2:]}")

    datos = construir(oro, cambio, ibex, ipca)
    previo = json.loads(DESTINO.read_text(encoding="utf8")) if DESTINO.exists() else {}
    previo.pop("generado", None)
    if previo.get("fecha", "") > datos["fecha"]:
        raise SystemExit(f"La fuente devuelve una sesión anterior ({datos['fecha']}) a la publicada ({previo['fecha']})")
    if previo == datos:
        print(f"Sin cambios (sesión {datos['fecha']})")
        return
    datos = {"generado": datetime.now(timezone.utc).isoformat(timespec="seconds"), **datos}
    DESTINO.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print(f"oro {datos['fecha']}: {datos['usd']['onza']} $/oz · {datos['eur']['onza']} €/oz · {datos['eur']['gramo']} €/g")


if __name__ == "__main__":
    main()
