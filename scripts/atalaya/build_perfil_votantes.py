#!/usr/bin/env python3
"""Atalaya: perfil sociodemográfico del votante de cada partido, según las tabulaciones cruzadas del barómetro del CIS.

Fuente: cis.es, «Tabulaciones XLSX» de cada barómetro (fichero «Resultados y cruces horizontales», *-multi_fila.xlsx), documento
público; no usa microdatos ni registro. En cada hoja de cruce (sexo, edad, estudios…) se lee la pregunta VOTO+SIMPATÍA sobre la
población que menciona un partido concreto (19aR en 2026): son porcentajes horizontales, es decir, cómo se reparten los votantes de
cada partido entre las categorías de la variable. Es el electorado declarado en la encuesta, antes de las elecciones, no el voto real.

Toma el barómetro más reciente de atalaya/data/cis.json que tenga estudio completo con tabulaciones y lo añade a
atalaya/data/perfil_votantes.json. Nunca borra estudios anteriores: los guarda en «estudios» y marca el último en «ultimo».
Uso (raíz del repo): python3 scripts/atalaya/build_perfil_votantes.py [--estudio 3582]
"""
import argparse, io, json, re, subprocess, sys, zipfile
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from xml.etree import ElementTree as ET

sys.path.insert(0, str(Path(__file__).resolve().parent))
from manifest import marcar   # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
CIS = RAIZ / "atalaya/data/cis.json"
SALIDA = RAIZ / "atalaya/data/perfil_votantes.json"
UA = "Mozilla/5.0 (compatible; EmirodgarBot/1.0; +https://emirodgar.es/atalaya)"
# hoja del XLSX -> clave en el JSON
HOJAS = {"Sexo": "sexo", "Edad": "edad", "Nivel de estudios": "estudios", "Tamaño de municipio": "habitat", "Ocupación": "ocupacion",
         "Clase social": "clase", "Escala de ideología": "ideologia", "Religiosidad": "religiosidad", "RV EG23": "voto_2023"}
# etiqueta del CIS -> id de atalaya/data/partidos.json (el resto se guarda con su etiqueta)
IDS = {"PP": "PP", "PSOE": "PSOE", "VOX": "VOX", "Sumar": "SUMAR", "Podemos": "PODEMOS", "ERC": "ERC", "Junts": "JUNTS", "EH Bildu": "BILDU",
       "EAJ-PNV": "PNV", "BNG": "BNG", "CCa": "CC", "UPN": "UPN"}
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main", "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}


def curl(url, binario=False):
    r = subprocess.run(["curl", "-s", "-L", "-m", "120", "-A", UA, "-w", "\n%{http_code}", url], capture_output=True)
    cuerpo, _, code = r.stdout.rpartition(b"\n")
    return int(code or 0), (cuerpo if binario else cuerpo.decode("utf8", "replace"))


# ---------- XLSX sin dependencias ----------
def leer_xlsx(data):
    z = zipfile.ZipFile(io.BytesIO(data))
    ss = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
            ss.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    hojas = {}
    for s in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", NS):
        t = rels[s.get("{%s}id" % NS["r"])].lstrip("/")
        hojas[s.get("name")] = t if t.startswith("xl/") else "xl/" + t

    def col(ref):
        n = 0
        for ch in re.match(r"[A-Z]+", ref).group(0): n = n * 26 + ord(ch) - 64
        return n - 1

    def filas(nombre):
        out = []
        for row in ET.fromstring(z.read(hojas[nombre])).iter("{%s}row" % NS["m"]):
            r = {}
            for c in row.findall("m:c", NS):
                v = c.find("m:v", NS); typ = c.get("t")
                if typ == "s" and v is not None: val = ss[int(v.text)]
                elif typ == "inlineStr": val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
                elif v is not None:
                    try: val = float(v.text)
                    except ValueError: val = v.text
                else: continue
                r[col(c.get("r"))] = val
            if r: out.append([r.get(i) for i in range(max(r) + 1)])
        return out
    return hojas, filas


# ---------- localizar el fichero ----------
def url_fila(url_estudio):
    code, t = curl(url_estudio)
    if code != 200: return None
    m = re.search(r'"contentUrl":"([^"]+)","@type":"DataDownload","name":"Tabulaciones XLSX"', t)
    if not m: return None
    code, t = curl(m.group(1))
    if code != 200: return None
    m = re.search(r'href="([^"]+multi_fila\.xlsx[^"]*)"', t)
    return unescape(m.group(1)) if m else None


# ---------- interpretar ----------
def bloque_voto(rows):
    """Cabecera y filas de la pregunta VOTO+SIMPATÍA sobre quienes mencionan un partido."""
    for i, r in enumerate(rows):
        if r and isinstance(r[0], str) and r[0].startswith("Pregunta"):
            q = " ".join(str(x) for x in (rows[i + 1] if i + 1 < len(rows) else []) if x).upper()
            if "VOTO+SIMPAT" in q and "MENCIONA UN PARTIDO" in q:
                j = i + 2
                while j < len(rows) and not (rows[j] and rows[j][0] == ""): j += 1   # fila de cabecera: «'' TOTAL cat1 cat2…»
                cab = [str(x) for x in rows[j][2:]]
                datos = []
                for r2 in rows[j + 1:]:
                    if not r2 or not isinstance(r2[0], str): break
                    datos.append(r2)
                    if r2[0] == "(N)": break
                return cab, datos
    return None, None


def media_ideologia(d):
    pares = [(int(k.split()[0]), v) for k, v in d.items() if re.match(r"^\d+", k)]
    s = sum(v for _, v in pares)
    return round(sum(k * v for k, v in pares) / s, 2) if s else None


def procesar(data):
    _, filas = leer_xlsx(data)
    partidos, total, sin = {}, {}, []
    for hoja, clave in HOJAS.items():
        try: rows = filas(hoja)
        except KeyError: sin.append(hoja); continue
        cab, datos = bloque_voto(rows)
        if not cab: sin.append(hoja); continue
        for r in datos:
            dist = {c: round(v, 1) for c, v in zip(cab, r[2:]) if isinstance(v, float)}
            if r[0] == "(N)":
                total[clave] = dist; total["n"] = round(r[1]); continue
            pid = IDS.get(r[0], r[0])
            p = partidos.setdefault(pid, {"etiqueta_cis": r[0], "n": round(r[1])})
            p[clave] = dist
    for p in list(partidos.values()) + [total]:
        if "ideologia" in p: p["ideologia_media"] = media_ideologia(p["ideologia"])
    return partidos, total, sin


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--estudio", type=int); a = ap.parse_args()
    baros = [b for b in json.loads(CIS.read_text(encoding="utf8"))["barometros"] if b.get("fuente") == "estudio"]
    baros = [b for b in baros if b["estudio"] == a.estudio] if a.estudio else sorted(baros, key=lambda b: (b["anio"], b["mes_n"]), reverse=True)
    prev = json.loads(SALIDA.read_text(encoding="utf8")) if SALIDA.exists() else {"estudios": {}}
    for b in baros[:4]:
        if str(b["estudio"]) in prev["estudios"]:
            print("ya guardado", b["estudio"]); prev["ultimo"] = prev.get("ultimo") or str(b["estudio"]); break
        u = url_fila(b["url"])
        if not u: print("sin tabulaciones", b["estudio"], b["mes"]); continue
        code, data = curl(u, True)
        if code != 200 or not data.startswith(b"PK"): print("no se pudo descargar", u, code); continue
        partidos, total, sin = procesar(data)
        if not partidos: print("sin pregunta de voto+simpatía", b["estudio"]); continue
        prev["estudios"][str(b["estudio"])] = {"estudio": b["estudio"], "mes": b["mes"], "url": b["url"], "xlsx": u.split("?")[0],
                                               "fecha_estudio": b.get("fecha_estudio"), "fecha_publicacion": b.get("fecha_publicacion"),
                                               "hojas_sin_dato": sin, "total": total, "partidos": partidos}
        prev["ultimo"] = str(b["estudio"])
        print(f"{b['mes']} (estudio {b['estudio']}): {len(partidos)} partidos, N={total.get('n')}, sin dato: {sin or '-'}")
        break
    prev.update({"actualizado": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
                 "fuente": "Centro de Investigaciones Sociológicas (cis.es), barómetros: tabulaciones cruzadas (porcentajes horizontales)",
                 "pregunta": "Voto + simpatía en elecciones generales, sobre la población que menciona un partido concreto",
                 "aviso": "Perfil del electorado declarado en la encuesta del CIS antes de las elecciones, no del voto real. Porcentajes horizontales: cómo se reparten los votantes de cada partido entre las categorías. Con pocos entrevistados (n) el perfil es poco fiable."})
    prev = {k: prev[k] for k in ["actualizado", "fuente", "pregunta", "aviso", "ultimo", "estudios"] if k in prev}
    SALIDA.write_text(json.dumps(prev, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    marcar("perfil_votantes")


if __name__ == "__main__":
    main()
