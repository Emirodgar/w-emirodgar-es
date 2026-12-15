"""Fuentes españolas del Observatorio del Gasto Público. Añade datos["espana"].

- IGAE · Ejecución del presupuesto del Estado por sección (ministerio):
  créditos iniciales, definitivos y obligaciones reconocidas. Liquidación anual
  (Anexo I) cuando existe; si no, el mes de diciembre del informe mensual; y el
  último mes publicado del año en curso.
- IGAE · Gasto de las comunidades autónomas por función COFOG (contabilidad nacional).
- INE · Población por comunidad (Estadística Continua de Población, 1 de enero).
- Banco de España · Deuda PDE por comunidad (be1309, be1310).
- BDNS · Número de concesiones de subvenciones por tipo de administración y año.

Los ficheros descargados se guardan en scripts/gasto_publico/.cache/ (no se versiona).
"""
import csv
import datetime
import hashlib
import html
import io
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request

import pandas as pd

CACHE = os.path.join(os.path.dirname(__file__), ".cache")
UA = {"User-Agent": "Mozilla/5.0 (observatorio-gasto-publico)"}
IGAE = "https://www.igae.pap.hacienda.gob.es"
EJEC = IGAE + "/sitios/igae/es-ES/Contabilidad/ContabilidadPublica/CPE/EjecucionPresupuestaria/Paginas/"
MESES = ["ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO",
         "SEPTIEMBRE", "OCTUBRE", "NOVIEMBRE", "DICIEMBRE"]
HOY = datetime.date.today()

CCAA = {  # nombre normalizado en las tablas de la IGAE -> (código, nombre, serie INE)
    "andalucia": ("AN", "Andalucía", "ECP115502"),
    "aragon": ("AR", "Aragón", "ECP115501"),
    "asturias": ("AS", "Asturias", "ECP115500"),
    "balear": ("IB", "Illes Balears", "ECP115499"),
    "canarias": ("CN", "Canarias", "ECP115498"),
    "cantabria": ("CB", "Cantabria", "ECP115497"),
    "castillayleon": ("CL", "Castilla y León", "ECP115496"),
    "castillalamancha": ("CM", "Castilla-La Mancha", "ECP115495"),
    "cataluna": ("CT", "Cataluña", "ECP115494"),
    "valenciana": ("VC", "Comunitat Valenciana", "ECP115493"),
    "extremadura": ("EX", "Extremadura", "ECP115492"),
    "galicia": ("GA", "Galicia", "ECP115491"),
    "madrid": ("MD", "Comunidad de Madrid", "ECP115490"),
    "murcia": ("MC", "Región de Murcia", "ECP115489"),
    "navarra": ("NC", "Navarra", "ECP115488"),
    "paisvasco": ("PV", "País Vasco", "ECP115487"),
    "rioja": ("RI", "La Rioja", "ECP115486"),
}
FUN_COLS = ["GF01", "GF02", "GF03", "GF04", "GF05", "GF06", "GF07", "GF08", "GF09", "GF10"]


# ------------------------------------------------------------------ utilidades
def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z]", "", s)


def get(url, binary=True, cache=True, max_age_days=None):
    os.makedirs(CACHE, exist_ok=True)
    f = os.path.join(CACHE, hashlib.md5(url.encode()).hexdigest() + os.path.splitext(urllib.parse.urlparse(url).path)[1][:6])
    if cache and os.path.exists(f):
        edad = (time.time() - os.path.getmtime(f)) / 86400
        if max_age_days is None or edad < max_age_days:
            with open(f, "rb") as h:
                b = h.read()
            return b if binary else b.decode("utf-8", "replace")
    for i in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r:
                b = r.read()
            break
        except Exception:
            if i == 3:
                raise
            time.sleep(3 * (i + 1))
    if cache:
        with open(f, "wb") as h:
            h.write(b)
    return b if binary else b.decode("utf-8", "replace")


def enlaces(pagina, max_age_days=1):
    h = get(pagina, binary=False, max_age_days=max_age_days)
    return [html.unescape(l) for l in re.findall(r'href="([^"]+\.xlsx?)"', h, re.I)]


def abs_url(l):
    return l if l.startswith("http") else IGAE + l


# ------------------------------------------------------------------ IGAE: Estado por sección
def lee_secciones(contenido):
    """Busca en cualquier hoja las filas «NN-NOMBRE» con tres importes (iniciales, definitivos, ORN)."""
    hojas = pd.read_excel(io.BytesIO(contenido), sheet_name=None, header=None)
    orden = sorted(hojas, key=lambda n: (n.upper() != "S5", n))
    for nombre in orden:
        df = hojas[nombre]
        filas, unidad = {}, 1.0
        cab = " ".join(str(x) for x in df.head(6).values.ravel() if isinstance(x, str)).lower()
        if "miles de euros" in cab:
            unidad = 1e3
        elif "millones" in cab:
            unidad = 1e6
        if "iniciales" not in cab or "obligaciones" not in cab:
            continue
        for row in df.itertuples(index=False):
            txt = next((str(c) for c in row if isinstance(c, str)), "")
            m = re.match(r"^\s*(\d{2})\s*[-–]\s*(.+?)\s*$", txt)
            nums = [c for c in row if isinstance(c, (int, float)) and not pd.isna(c)]
            if m and len(nums) >= 3:
                filas[m.group(1)] = {"nombre": m.group(2).strip(), "ini": nums[0] * unidad / 1e6,
                                     "def": nums[1] * unidad / 1e6, "orn": nums[2] * unidad / 1e6}
        if len(filas) >= 15:
            return filas
    return None


def igae_estado(desde=2012):
    """{año: {"fuente", "mes", "provisional", "secciones": {...}}}"""
    out = {}
    liq = {}
    for l in enlaces(EJEC + "ialiquidacionestado.aspx"):
        u = urllib.parse.unquote(l).upper()
        m = re.search(r"ANEXO I LIQUIDACI.N (20\d\d)", u)
        if m:
            liq[int(m.group(1))] = abs_url(l)
    for anio in range(desde, HOY.year + 1):
        url, mes, prov = liq.get(anio), 12, False
        if not url:
            pag = EJEC + ("imejecucionpresupuesto.aspx" if anio == HOY.year else f"imejecucionpresupuesto{anio}.aspx")
            try:
                ls = enlaces(pag, max_age_days=1 if anio >= HOY.year - 1 else None)
            except Exception:
                continue
            cands = []
            for l in ls:
                u = urllib.parse.unquote(l).upper()
                if "ANEXO I" not in u or "ANEXO II" in u or str(anio) not in u:
                    continue
                for i, nm in enumerate(MESES):
                    if nm in u or (nm == "SEPTIEMBRE" and "SEPTIEMPRE" in u):
                        cands.append((i + 1, l))
            if not cands:
                continue
            mes, l = max(cands)
            url, prov = abs_url(l), True
        try:
            sec = lee_secciones(get(url, max_age_days=None if not prov or anio < HOY.year - 1 else 1))
        except Exception as e:
            print(f"  IGAE {anio}: {e}")
            continue
        if not sec:
            print(f"  IGAE {anio}: no se encontró la tabla por secciones")
            continue
        out[anio] = {"fuente": url, "mes": mes, "provisional": prov,
                     "secciones": {k: {"nombre": v["nombre"].title().replace(" De ", " de ").replace(" Y ", " y ").replace(" La ", " la ").replace(" Del ", " del ").replace(" Para ", " para ").replace(" Con ", " con ").replace(" Las ", " las ").replace(" Los ", " los ").replace(" E ", " e "),
                                       "ini": round(v["ini"], 1), "def": round(v["def"], 1), "orn": round(v["orn"], 1)}
                                   for k, v in sorted(sec.items())}}
        print(f"  IGAE {anio}: {len(sec)} secciones, mes {mes}{' (provisional)' if prov else ''}")
    return out


# ------------------------------------------------------------------ IGAE: COFOG por comunidad
def igae_cofog_ccaa():
    pag = IGAE + "/sitios/igae/es-ES/Contabilidad/ContabilidadNacional/Publicaciones/Paginas/iacofogCA.aspx"
    urls = {}
    for l in enlaces(pag, max_age_days=7):
        m = re.search(r"COFOG_A_Detalle_CCAA_(20\d\d)\.xlsx", l)
        if m:
            urls[int(m.group(1))] = abs_url(l)
    out = {}
    for anio, url in sorted(urls.items()):
        hojas = pd.read_excel(io.BytesIO(get(url, max_age_days=30 if anio >= HOY.year - 2 else None)), sheet_name=None, header=None)
        datos = {}
        for nombre, df in hojas.items():
            if not re.match(r"Tabla\d+a$", nombre) or nombre == "Tabla1a":
                continue
            clave = next((k for k in CCAA if k in norm(df.iat[0, 0])), None)
            if not clave:
                continue
            fila = df[df.iloc[:, 1].astype(str).str.strip().str.upper() == "GASTO TOTAL"]
            if fila.empty:
                continue
            v = [float(x) for x in fila.iloc[0, 2:13].tolist()]
            datos[CCAA[clave][0]] = dict(zip(FUN_COLS + ["TOTAL"], [round(x, 1) for x in v]))
        if len(datos) == 17:
            out[anio] = datos
            print(f"  COFOG CCAA {anio}: ok")
        else:
            print(f"  COFOG CCAA {anio}: solo {len(datos)} comunidades, descartado")
    return out, pag


# ------------------------------------------------------------------ INE: población
def ine_poblacion():
    out = {}
    for clave, (cod, _, serie) in CCAA.items():
        url = f"https://servicios.ine.es/wstempus/js/ES/DATOS_SERIE/{serie}?nult=200"
        d = json.loads(get(url, binary=False, max_age_days=30))
        for p in d["Data"]:
            # FK_Periodo 19 = 1 de enero
            if p.get("FK_Periodo") == 19 and p.get("Valor") and p["Anyo"] >= 2010:
                out.setdefault(cod, {})[str(p["Anyo"])] = int(p["Valor"])
    return out


# ------------------------------------------------------------------ Banco de España: deuda por comunidad
def bde_deuda():
    res = {}
    for tabla, clave in (("be1309", "miles"), ("be1310", "pib")):
        url = f"https://www.bde.es/webbe/es/estadisticas/compartido/datos/csv/{tabla}.csv"
        filas = list(csv.reader(io.StringIO(get(url, max_age_days=7).decode("cp1252"))))
        desc = filas[3]
        cods = []
        for d in desc[1:]:
            k = next((c for c in CCAA if c in norm(d)), None)
            cods.append(CCAA[k][0] if k else ("ES" if "total" in d.lower() or "comunidades autonomas" in norm(d) and not k else None))
        for r in filas[6:]:
            if not r or not re.match(r"^(DIC|MAR|JUN|SEP) \d{4}$", r[0]):
                continue
            mes, anio = r[0].split()
            if mes != "DIC" and int(anio) < HOY.year - 1:
                continue
            for cod, v in zip(cods, r[1:]):
                if cod and v not in ("_", ""):
                    val = float(v.replace(",", "."))
                    res.setdefault(clave, {}).setdefault(cod, {})[r[0]] = round(val / 1e3, 1) if clave == "miles" else round(val, 1)
    # serie anual (diciembre) + último dato disponible
    out = {"anual_mio": {}, "anual_pib": {}, "ultimo": {}}
    for clave, dest in (("miles", "anual_mio"), ("pib", "anual_pib")):
        for cod, s in res.get(clave, {}).items():
            out[dest][cod] = {k.split()[1]: v for k, v in s.items() if k.startswith("DIC")}
    per = sorted(res["miles"].get("ES", {}), key=lambda k: (k.split()[1], ["MAR", "JUN", "SEP", "DIC"].index(k.split()[0])))
    out["ultimo"]["periodo"] = per[-1] if per else None
    return out


# ------------------------------------------------------------------ BDNS: número de concesiones
def bdns_conteos(desde=2022):  # la BDNS solo muestra las concesiones de los últimos cuatro años
    base = "https://www.infosubvenciones.es/bdnstrans/api/concesiones/busqueda"
    out = {}
    for anio in range(desde, HOY.year + 1):
        fin = f"31/12/{anio}" if anio < HOY.year else HOY.strftime("%d/%m/%Y")
        for tipo in ("C", "A", "L", "O"):
            q = urllib.parse.urlencode({"vpd": "GE", "fechaDesde": f"01/01/{anio}", "fechaHasta": fin,
                                        "tipoAdministracion": tipo, "page": 0, "pageSize": 1})
            try:
                d = json.loads(get(base + "?" + q, binary=False, max_age_days=None if anio < HOY.year - 1 else 7))
                out.setdefault(tipo, {})[str(anio)] = d.get("totalElements")
            except Exception as e:
                print(f"  BDNS {anio} {tipo}: {e}")
    return out


# ------------------------------------------------------------------ ensamblado
def fusiona(viejo, nuevo):
    """Mezcla recursiva: lo nuevo gana, pero no se pierde lo que solo estaba en lo viejo
    (un año o una comunidad que esta vez no se pudo descargar)."""
    if not isinstance(viejo, dict) or not isinstance(nuevo, dict):
        return nuevo if nuevo is not None else viejo
    out = dict(viejo)
    for k, v in nuevo.items():
        out[k] = fusiona(viejo.get(k), v)
    return out


def anterior():
    ruta = os.path.join(os.path.dirname(__file__), "..", "..", "gasto-publico-espana", "data.json")
    try:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f).get("espana", {})
    except Exception:
        return {}


def anade(datos):
    """Añade datos["espana"]. Si una fuente falla (las webs de la Administración a veces cortan
    las IP de GitHub Actions), se conservan sus datos de la versión publicada."""
    print("Fuentes españolas:")
    prev = anterior()
    esp = {}

    def bloque(clave, fn):
        try:
            nuevo = fn()
            esp[clave] = fusiona(prev.get(clave), nuevo)
        except Exception as e:
            print(f"  {clave} falló ({e}); se conservan los datos anteriores")
            if clave in prev:
                esp[clave] = prev[clave]

    bloque("estado", lambda: {str(k): v for k, v in igae_estado().items()})

    def ccaa():
        cof, _ = igae_cofog_ccaa()
        return {"nombres": {v[0]: v[1] for v in CCAA.values()}, "cofog": {str(k): v for k, v in cof.items()},
                "poblacion": ine_poblacion(), "deuda": bde_deuda()}
    bloque("ccaa", ccaa)
    bloque("bdns", lambda: {"concesiones": bdns_conteos(),
                            "tipos": {"C": "Estado", "A": "Comunidades autónomas", "L": "Entidades locales", "O": "Otros órganos"}})

    datos["fuentes"] += [
        {"id": "igae_ejecucion", "nombre": "IGAE · Ejecución y liquidación del presupuesto del Estado (Anexo I, por secciones)",
         "url": EJEC + "ialiquidacionestado.aspx", "actualizado": ""},
        {"id": "igae_cofog_ccaa", "nombre": "IGAE · Gasto de las comunidades autónomas por función (COFOG)",
         "url": IGAE + "/sitios/igae/es-ES/Contabilidad/ContabilidadNacional/Publicaciones/Paginas/iacofogCA.aspx", "actualizado": ""},
        {"id": "ine_ecp", "nombre": "INE · Estadística Continua de Población (tabla 56940)", "url": "https://www.ine.es/jaxiT3/Tabla.htm?t=56940", "actualizado": ""},
        {"id": "bde_ccaa", "nombre": "Banco de España · Deuda de las comunidades autónomas según el PDE (be1309, be1310)",
         "url": "https://www.bde.es/webbe/es/estadisticas/temas/administraciones-publicas.html", "actualizado": ""},
        {"id": "bdns", "nombre": "Sistema Nacional de Publicidad de Subvenciones y Ayudas Públicas (BDNS)",
         "url": "https://www.infosubvenciones.es/bdnstrans/GE/es/concesiones", "actualizado": ""},
    ]
    datos["espana"] = esp
