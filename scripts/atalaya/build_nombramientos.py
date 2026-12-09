#!/usr/bin/env python3
"""Atalaya: junta los nombramientos de cargos públicos de designación política en atalaya/data/nombramientos.json.

Entrada: atalaya/data/nombramientos/*.json, un array por bloque con objetos
  {cargo, persona, desde, hasta, fecha_precision, nombrado_por?, propuesto_por?, procedencia,
   procedencia_nota, boe, fuente, nota, mismo_nombramiento?, turno?, propuesta_partido?}
  turno (CGPJ): judicial o juristas. propuesta_partido: partido que propuso o pactó la candidatura, según la fuente.
  mismo_nombramiento: id del cargo donde ya se cuenta ese mismo decreto (p. ej. la dirección única
  de Policía y Guardia Civil de 2006-2011); se dibuja en la línea temporal pero no se cuenta dos veces.
  interino: true si ejerció en funciones o por suplencia, sin nombramiento propio; tampoco cuenta como nombramiento.
Salida: atalaya/data/nombramientos.json (catálogo de bloques y cargos + todos los mandatos).

Repositorio histórico: nunca se borra un mandato. Si una entrada ya publicada deja de aparecer en las
fuentes, se conserva tal cual. La clave de un mandato es (cargo, persona, desde).
El Gobierno que nombró a cada persona lo calcula la página con atalaya/data/gobiernos.json (inicio/fin).
Uso (raíz del repo): python scripts/atalaya/build_nombramientos.py
"""
import json, re
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
D = RAIZ / "atalaya/data"; SRC = D / "nombramientos"; OUT = D / "nombramientos.json"

BLOQUES = [
    {"id": "seguridad", "nombre": "Seguridad e interior", "corto": "Seguridad"},
    {"id": "justicia", "nombre": "Justicia y órganos de control", "corto": "Justicia"},
    {"id": "tc", "nombre": "Tribunal Constitucional", "corto": "TC"},
    {"id": "cgpj", "nombre": "Consejo General del Poder Judicial", "corto": "CGPJ"},
    {"id": "economia", "nombre": "Economía y regulación", "corto": "Economía"},
    {"id": "empresas", "nombre": "Empresas y medios públicos", "corto": "Empresas"},
]
CARGOS = [
    {"id": "policia", "bloque": "seguridad", "nombre": "Director General de la Policía", "nombra": "Consejo de Ministros, a propuesta del Ministerio del Interior"},
    {"id": "guardia-civil", "bloque": "seguridad", "nombre": "Director General de la Guardia Civil", "nombra": "Consejo de Ministros, a propuesta del Ministerio del Interior"},
    {"id": "cni", "bloque": "seguridad", "nombre": "Director del CNI (antes CESID)", "nombra": "Consejo de Ministros, a propuesta del Ministerio de Defensa"},
    {"id": "fiscal-general", "bloque": "justicia", "nombre": "Fiscal General del Estado", "nombra": "Rey, a propuesta del Gobierno, oído el CGPJ"},
    {"id": "presidente-ts", "bloque": "justicia", "nombre": "Presidente del Tribunal Supremo y del CGPJ", "nombra": "Pleno del CGPJ (cuyos vocales eligen las Cortes)"},
    {"id": "presidente-tc", "bloque": "justicia", "nombre": "Presidente del Tribunal Constitucional", "nombra": "Pleno del Tribunal Constitucional"},
    {"id": "defensor-pueblo", "bloque": "justicia", "nombre": "Defensor del Pueblo", "nombra": "Cortes Generales"},
    {"id": "tribunal-cuentas", "bloque": "justicia", "nombre": "Presidente del Tribunal de Cuentas", "nombra": "Pleno del Tribunal de Cuentas (consejeros elegidos por las Cortes)"},
    {"id": "consejo-estado", "bloque": "justicia", "nombre": "Presidente del Consejo de Estado", "nombra": "Consejo de Ministros"},
    {"id": "magistrado-tc", "bloque": "tc", "nombre": "Magistrados del TC", "nombra": "Rey, a propuesta del Congreso (4), Senado (4), Gobierno (2) y CGPJ (2)"},
    {"id": "vocal-cgpj", "bloque": "cgpj", "nombre": "Vocales del CGPJ", "nombra": "Rey, tras la elección de 10 vocales por el Congreso y 10 por el Senado (12 del turno judicial y 8 juristas)"},
    {"id": "banco-espana", "bloque": "economia", "nombre": "Gobernador del Banco de España", "nombra": "Rey, a propuesta del presidente del Gobierno"},
    {"id": "cnmc", "bloque": "economia", "nombre": "Presidente de la CNMC", "nombra": "Consejo de Ministros, con comparecencia en el Congreso"},
    {"id": "airef", "bloque": "economia", "nombre": "Presidente de la AIReF", "nombra": "Consejo de Ministros, con comparecencia en el Congreso"},
    {"id": "cis", "bloque": "economia", "nombre": "Presidente del CIS", "nombra": "Consejo de Ministros"},
    {"id": "rtve", "bloque": "empresas", "nombre": "Presidente de RTVE", "nombra": "Gobierno hasta 2006; desde entonces, las Cortes"},
    {"id": "sepi", "bloque": "empresas", "nombre": "Presidente de la SEPI", "nombra": "Consejo de Ministros"},
    {"id": "correos", "bloque": "empresas", "nombre": "Presidente de Correos", "nombra": "Consejo de administración, a propuesta de la SEPI"},
    {"id": "efe", "bloque": "empresas", "nombre": "Presidente de la Agencia EFE", "nombra": "Consejo de administración, a propuesta del Gobierno"},
]
CRITERIOS = [
    "<b>Qué recoge.</b> Cargos clave del Estado que no se cubren por oposición o antigüedad, sino por decisión del Gobierno, de las Cortes o de órganos cuyos miembros eligen las Cortes. Cada mandato se atribuye al Gobierno en ejercicio el día del nombramiento, también si estaba en funciones.",
    "<b>Procedencia</b>, con criterio solo factual sobre la trayectoria previa: <i>de carrera</i>, funcionario del propio cuerpo u organismo (o, en justicia, juez o fiscal) sin cargos políticos previos; <i>política</i>, tuvo antes cargos políticos; <i>mixta</i>, de carrera pero con cargos políticos previos; <i>externa</i>, profesional o académico sin cargos políticos previos. No es un juicio sobre la idoneidad de nadie.",
    "<b>Qué cuenta como cargo político:</b> cargos electos (diputado, senador, concejal...), cargos orgánicos de partido y puestos de confianza del Gobierno central o autonómico: ministro o consejero, secretario de Estado, subsecretario, director general, delegado del Gobierno, asesor de gabinete o fiscal general del Estado. No cuentan la militancia sin cargo, haber sido propuesto por un partido para un órgano colegiado (CGPJ, consejo de RTVE...), los puestos internos del propio organismo ni la renovación en el mismo cargo. Cuando no hay datos fiables de la trayectoria, la persona queda sin clasificar.",
    "<b>Hay grados.</b> El Gobierno nombra directamente a la mayoría de estos cargos; otros (presidentes del Supremo o del Constitucional, Defensor del Pueblo, RTVE) los eligen órganos colegiados o las Cortes, donde el peso de los partidos es indirecto. La ficha de cada mandato dice quién nombra.",
]
CAMPOS = ["cargo", "persona", "desde", "hasta", "fecha_precision", "nombrado_por", "propuesto_por", "turno", "propuesta_partido", "procedencia", "procedencia_nota", "boe", "fuente", "nota", "mismo_nombramiento", "interino"]
PROC = {"carrera", "politica", "mixta", "externa"}
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

def clave(n): return (n["cargo"], n["persona"].strip().lower(), n.get("desde") or "")

def main():
    ids = {c["id"] for c in CARGOS}
    previo = json.loads(OUT.read_text(encoding="utf8"))["nombramientos"] if OUT.exists() else []
    todos = {clave(n): n for n in previo}
    avisos = []
    for f in sorted(SRC.glob("*.json")):
        for n in json.loads(f.read_text(encoding="utf8")):
            n = {k: n.get(k) for k in CAMPOS}
            if n["cargo"] not in ids: avisos.append(f"{f.name}: cargo desconocido {n['cargo']}"); continue
            for k in ("desde", "hasta"):
                if n[k] and not FECHA.match(n[k]): avisos.append(f"{f.name}: {n['persona']} {k}={n[k]}"); n[k] = None
            if n["procedencia"] not in PROC: n["procedencia"] = None
            n["fecha_precision"] = n["fecha_precision"] if n["fecha_precision"] in ("dia", "mes", "año") else "dia"
            todos[clave(n)] = {k: v for k, v in n.items() if v not in (None, "")}
    L = sorted(todos.values(), key=lambda n: (n["cargo"], n.get("desde") or ""))
    out = {
        "aviso": "Mandatos recopilados de Wikipedia, el BOE y las webs de cada institución. Las fechas son las del nombramiento y el cese; cuando no se conoce el día se indica la precisión (mes o año).",
        "actualizado": date.today().isoformat(),
        "criterios": CRITERIOS, "bloques": BLOQUES, "cargos": CARGOS, "nombramientos": L,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
    print(f"{len(L)} mandatos en {OUT.relative_to(RAIZ)}")
    for a in avisos: print("AVISO", a)

if __name__ == "__main__":
    main()
