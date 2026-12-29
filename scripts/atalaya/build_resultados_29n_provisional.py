#!/usr/bin/env python3
"""Atalaya: resultados PROVISIONALES del 29N por provincia, desde las páginas provinciales de The Objective.

Es el «camino 2» mientras no se descarguen los ficheros oficiales de Interior (build_interior.py). Escribe
atalaya/data/resultados/congreso-2026-11/circunscripciones.json con el MISMO esquema que congreso-2023-07, más `escrutado` por provincia
(las páginas son capturas de la noche electoral y no todas llegan al 100 %: Canarias y Melilla, sobre todo). No hay nivel municipal.
Cuando se importen los datos de Interior, build_interior.py reescribe este fichero con el dato oficial y desaparece el aviso.
Uso (raíz del repo): python3 scripts/atalaya/build_resultados_29n_provisional.py [carpeta_cache]
"""
import html, json, re, subprocess, sys, time, unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
D23 = RAIZ / "atalaya/data/resultados/congreso-2023-07/circunscripciones.json"
SALIDA = RAIZ / "atalaya/data/resultados/congreso-2026-11/circunscripciones.json"
BASE = "https://theobjective.com/elecciones-generales/provincias/"
OV = {"Araba": ["alava", "araba"], "Alacant": ["alicante", "alacant"], "Castelló": ["castellon", "castello"], "Illes Balears": ["baleares", "illes-balears"],
      "València": ["valencia"], "Gipuzkoa": ["guipuzcoa", "gipuzkoa"], "Bizkaia": ["vizcaya", "bizkaia"], "A Coruña": ["a-coruna", "la-coruna"],
      "Ourense": ["orense", "ourense"], "Lleida": ["lleida", "lerida"], "Girona": ["gerona", "girona"]}
RX = re.compile(r"(?:(?<=\s)|^)(?P<key>[A-ZÁÉÍÓÚÑ][^\s]*(?: [A-Z\-]{2,})?(?: \([^)]*\))?)(?: i (?P<name>.*?))? (?P<seats>\d+)(?: (?:baja|sube) \d+)? "
                r"(?P<votes>\d{1,3}(?:\.\d{3})*) (?P<pct>\d+,\d+) %")
FIJOS = {"PP": "PP", "VOX": "VOX", "UPN-PP": "U.P.N.", "FA": "SUMAR", "COMUNS": "SUMAR", "AMPLIO": "SUMAR", "EH BILDU": "EH Bildu", "BILDU": "EH Bildu",
         "ERC": "ERC", "JUNTS": "JxCAT - JUNTS", "EAJ-PNV": "EAJ-PNV", "BNG": "B.N.G.", "B.N.G.": "B.N.G.", "CC": "CCa", "COMPROMÍS": "COMPROMÍS",
         "ANDALUCÍA": "ADELANTE ANDALUCÍA", "TERUEL EXISTE": "EXISTE", "OTROS": "Otros"}


def slug(n):
    return re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", n).encode("ascii", "ignore").decode().lower()).strip("-")


def clave(key, name):
    u = key.upper()
    if u in FIJOS: return FIJOS[u]
    if "PSOE" in (key + " " + (name or "")).upper() or u == "PSC": return "PSOE"
    return key


def bajar(pc, nombre, cache):
    f = cache / f"{pc}.html"
    if not f.exists():
        for s in OV.get(nombre, [slug(nombre)]):
            r = subprocess.run(["curl", "-s", "-m", "30", "-A", "Mozilla/5.0", "-o", str(f), "-w", "%{http_code}", BASE + s + "/"], capture_output=True, text=True)
            if r.stdout == "200": break
            f.unlink(missing_ok=True)
        time.sleep(0.7)
    return f.read_text(encoding="utf8", errors="ignore")


def parsear(t):
    t = re.sub(r"<style.*?</style>|<script.*?</script>", "", t, flags=re.S)
    t = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t)))
    seg = re.search(r"Partido Escaños Votos(.*?)Partido más votado", t).group(1)
    v = {}
    for m in RX.finditer(seg):
        k = clave(m.group("key"), m.group("name")); a = v.setdefault(k, [0, 0])
        a[0] += int(m.group("votes").replace(".", "")); a[1] += int(m.group("seats"))
    esc = float(re.search(r"29 de noviembre de 2026 ([\d,]+) % Escrutado", t).group(1).replace(",", "."))
    part = float(re.search(r"Participación ([\d,]+) %", t[t.find("Jornada electoral"):]).group(1).replace(",", "."))
    censo = int(re.search(r"Censo ([\d.]+) electores", t).group(1).replace(".", ""))
    return v, esc, part, censo


# La captura de Santa Cruz de Tenerife está al 59 % de votos y sus escaños son anteriores al reparto final; se usa el reparto de la tabla de
# resultados de The Objective (95,14 % escrutado) para que el total nacional cuadre (PSOE 116, PP 132, Vox 52).
ESCANOS_OVERRIDE = {"38": ({"PSOE": 3, "PP": 2, "VOX": 1, "CCa": 1}, 95.14)}


def main():
    cache = Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "data-private/the-objective-29n"
    cache.mkdir(parents=True, exist_ok=True)
    base = json.loads(D23.read_text(encoding="utf8"))["prov"]
    idx = json.loads((RAIZ / "atalaya/data/indice.json").read_text(encoding="utf8"))["prov"]
    prov = {}
    for pc, p in sorted(base.items()):
        v, esc, part, censo = parsear(bajar(pc, idx[pc], cache))
        ov = pc in ESCANOS_OVERRIDE and esc < 100   # con la captura al 100 % ya trae el reparto final
        if ov:
            for k in v: v[k][1] = ESCANOS_OVERRIDE[pc][0].get(k, 0)
        validos = sum(x[0] for x in v.values())
        prov[pc] = {"n": p["n"], "censo": censo, "votantes": round(part / 100 * censo), "validos": validos, "blanco": 0, "nulos": 0, "escrutado": esc,
                    **({"escrutado_escanos": ESCANOS_OVERRIDE[pc][1]} if ov else {}),
                    "v": {k: v[k] for k in sorted(v, key=lambda k: -v[k][0])}}
    prov["15"]["v"]["PSOE"][1], prov["15"]["v"]["B.N.G."][1] = 3, 1   # voto CERA: ver cambios_cera en resultados-29n.json
    total = sum(x[1] for p in prov.values() for x in p["v"].values())
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps({"eleccion": "congreso-2026-11", "provisional": True,
        "aviso": "Provisional: capturas de The Objective (escrutado por provincia en cada una). Sin votos en blanco ni nulos. No es el dato oficial de Interior.",
        "capturado": time.strftime("%Y-%m-%d"),
        "fuente": "https://theobjective.com/elecciones-generales/provincias/", "prov": prov}, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    print("Escaños sumados:", total, "| escrutado mínimo:", min(p["escrutado"] for p in prov.values()))


if __name__ == "__main__":
    main()
