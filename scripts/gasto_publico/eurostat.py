"""Descarga de Eurostat (API JSON-stat 1.0) para el Observatorio del Gasto Público.

Cada función devuelve diccionarios simples {clave: {año: valor}} y deja la
interpretación al script principal (build_gasto.py).
"""
import json
import time
import urllib.parse
import urllib.request

BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
UA = {"User-Agent": "observatorio-gasto-publico/1.0"}


def fetch(dataset, **params):
    """Descarga un dataset filtrado. Los valores lista generan parámetros repetidos."""
    q = [("format", "JSON"), ("lang", "EN")]
    for k, v in params.items():
        for item in (v if isinstance(v, (list, tuple)) else [v]):
            q.append((k, item))
    url = BASE + dataset + "?" + urllib.parse.urlencode(q)
    for intento in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                d = json.load(r)
            if "error" in d:
                raise RuntimeError(f"{dataset}: {d['error']}")
            return d
        except Exception:
            if intento == 3:
                raise
            time.sleep(3 * (intento + 1))


def rows(d):
    """Itera (dict de dimensiones, valor) sobre un JSON-stat de Eurostat."""
    dims, size = d["id"], d["size"]
    inv = {k: {i: c for c, i in d["dimension"][k]["category"]["index"].items()} for k in dims}
    for pos, val in d["value"].items():
        pos = int(pos)
        coords = {}
        for k, s in zip(reversed(dims), reversed(size)):
            coords[k] = inv[k][pos % s]
            pos //= s
        yield coords, val


def series(d, *keys):
    """{(clave1, clave2...): {año: valor}} agrupando por las dimensiones indicadas."""
    out = {}
    for c, v in rows(d):
        k = tuple(c[x] for x in keys) if len(keys) != 1 else c[keys[0]]
        out.setdefault(k, {})[int(c["time"])] = v
    return out


def updated(d):
    return d.get("updated", "")[:10]
