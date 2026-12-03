#!/usr/bin/env python3
"""Atalaya: valida atalaya/data/organos_partidos.json (órganos de dirección de cada partido y sus reuniones).

Cada partido tiene su «comité federal» con otro nombre (Junta Directiva Nacional del PP, Consejo Ciudadano Estatal de
Podemos, Consell Nacional de ERC y Junts…). Los datos se redactan a mano con fuente por reunión; este script NO borra
nada: comprueba el esquema, ordena las reuniones por fecha (más reciente primero) y marca la frescura en el manifiesto.
Una reunión convocada se conserva y pasa a «celebrado» cuando ocurre; si se desconvoca, estado = «desconvocado».
Uso (raíz del repo): python3 scripts/atalaya/build_organos.py
"""
import json, re, sys
from pathlib import Path

RUTA = Path(__file__).resolve().parents[2] / "atalaya/data/organos_partidos.json"
TIPOS = {"ordinario", "extraordinario", "congreso", "consulta", "ejecutiva", "acuerdo"}
ESTADOS = {"celebrado", "convocado", "desconvocado"}


def main():
    d = json.loads(RUTA.read_text(encoding="utf8"))
    err = []
    for pid, p in d["partidos"].items():
        o = p.get("organo") or {}
        if not o.get("nombre"): err.append(f"{pid}: órgano sin nombre")
        if not str(o.get("fuente", "")).startswith("http"): err.append(f"{pid}: órgano sin fuente")
        vistos = set()
        for r in p.get("reuniones", []):
            k = f"{pid}/{r.get('fecha')}/{r.get('organo')}"
            if not re.match(r"^\d{4}(-\d{2}(-\d{2})?)?$", str(r.get("fecha", ""))): err.append(f"{k}: fecha inválida")
            if r.get("tipo") not in TIPOS: err.append(f"{k}: tipo «{r.get('tipo')}» inválido")
            if r.get("estado") not in ESTADOS: err.append(f"{k}: estado «{r.get('estado')}» inválido")
            if not str(r.get("fuente", "")).startswith("http"): err.append(f"{k}: sin fuente")
            if not r.get("motivo"): err.append(f"{k}: sin motivo")
            if k in vistos: err.append(f"{k}: duplicada")
            vistos.add(k)
        p["reuniones"].sort(key=lambda r: r["fecha"], reverse=True)
    if err:
        print("\n".join(err)); sys.exit(1)
    RUTA.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    sys.path.insert(0, str(Path(__file__).parent)); from manifest import marcar; marcar("organos")
    print(f"organos_partidos.json OK: {len(d['partidos'])} partidos, {sum(len(p['reuniones']) for p in d['partidos'].values())} reuniones")


if __name__ == "__main__":
    main()
