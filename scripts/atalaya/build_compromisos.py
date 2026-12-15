#!/usr/bin/env python3
"""Atalaya: Observatorio de compromisos de gobierno. Valida los compromisos de cada mandato, calcula su estado con una regla
única para todos los partidos y genera el índice que lee /atalaya/compromisos/.

Fuentes (curadas a mano, una por Gobierno):  atalaya/data/compromisos/<mandato>.json
    {"id": "xv-sanchez-2023", "nombre": "...", "presidente": "...", "partidos": ["PSOE", "SUMAR"], "legislatura": "XV",
     "estado": "en_formacion" | "en_curso" | "cerrado", "inicio": "AAAA-MM-DD", "fin": "AAAA-MM-DD" o null, "fecha_corte": "AAAA-MM-DD",
     "fuentes": [{"tipo", "titulo", "url", "fecha"}], "nota": "...", "compromisos": [...]}
Salida:  atalaya/data/compromisos.json  (resumen de todos los mandatos + criterios) y el propio fichero de cada mandato, al que solo se
    le añaden el id que falte, el estado calculado y una línea de historial cuando el estado cambia.

Un compromiso nuevo se añade al final de la lista sin id ni estado; el script le da el siguiente id libre del mandato.
Cuando entra un Gobierno nuevo: rellenar presidente, partidos, inicio y estado "en_curso" en su fichero; el anterior pasa a "cerrado"
con su fin y fecha_corte. Los compromisos del Gobierno saliente se quedan donde están, nunca se mueven ni se borran.

Regla de estado (la misma para todos, en este orden):
  verificable = false                         -> no_verificable
  sin ninguna fase evaluada                   -> sin_evaluar
  ejecución = si                              -> cumplido
  descartado con prueba                       -> incumplido   (salvo que haya ejecución parcial: entonces en_ejecucion)
  aprobación, financiación o ejecución hechas o parciales -> en_ejecucion
  mandato cerrado (solo hubo anuncio o nada)  -> incumplido
  plazo vencido a la fecha de corte           -> incumplido
  en otro caso                                -> pendiente
Uso (raíz del repo): python3 scripts/atalaya/build_compromisos.py        Sale con error si algún fichero no valida.
"""
import json, re, sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from manifest import marcar   # noqa: E402

RAIZ = Path(__file__).resolve().parents[2]
CARPETA = RAIZ / "atalaya/data/compromisos"
SALIDA = RAIZ / "atalaya/data/compromisos.json"
HOY = date.today().isoformat()

FASES = ["anuncio", "aprobacion", "financiacion", "ejecucion"]
VALORES_FASE = {"si", "parcial", "no", "no_aplica"}
ESTADOS = ["cumplido", "en_ejecucion", "pendiente", "incumplido", "no_verificable", "sin_evaluar"]
ORIGENES = {"acuerdo_coalicion", "investidura", "programa", "anuncio_gobierno"}
TEMAS = {"Vivienda", "Sanidad", "Educación", "Impuestos", "Empleo", "Pensiones", "Energía", "Inmigración", "Derechos", "Igualdad", "Justicia",
         "Defensa", "Política exterior", "Modelo territorial", "Modelo de Estado", "Medio ambiente", "Economía", "Infraestructuras", "Otros"}
COMPETENCIAS = {"estatal", "compartida", "autonomica"}
FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")

CRITERIOS = {
    "estados": {
        "cumplido": "La medida está en vigor y se aplica como se prometió (cifra, alcance y plazo).",
        "en_ejecucion": "Hay pasos comprobables más allá del anuncio: norma aprobada, dinero asignado o aplicación parcial. En un mandato cerrado significa que quedó a medias.",
        "pendiente": "Solo hay anuncio o nada, pero el plazo prometido no ha vencido y el mandato sigue.",
        "incumplido": "Con prueba: se descartó (votación perdida, retirada, renuncia), venció el plazo sin hacerse o terminó el mandato sin pasar del anuncio.",
        "no_verificable": "No hay información pública suficiente para saber en qué punto está.",
        "sin_evaluar": "Compromiso registrado pero todavía no revisado.",
    },
    "fases": {
        "anuncio": "El Gobierno lo presenta formalmente: anteproyecto o proyecto aprobado en Consejo de Ministros, plan presentado o acuerdo firmado. Una declaración en un mitin no cuenta.",
        "aprobacion": "La norma o decisión queda aprobada en su rango definitivo: ley o real decreto en el BOE, real decreto-ley convalidado. Parcial si solo se aprobó una parte o sigue en las Cortes.",
        "financiacion": "Hay dinero asignado y comprobable: crédito presupuestario, dotación en un real decreto-ley, transferencia o convocatoria con importe. No aplica si la medida es solo normativa.",
        "ejecucion": "El efecto real está en vigor y aplicándose. Parcial si se aplica por debajo de lo prometido o solo en parte.",
    },
    "valores_fase": {"si": "Hecho", "parcial": "Parcial", "no": "No", "no_aplica": "No aplica"},
    "reglas": [
        "La misma tabla se aplica a todos los Gobiernos y partidos. El estado no se elige a mano: se calcula con las cuatro fases y la fecha de corte.",
        "Solo entran compromisos concretos y comprobables (una ley, una cifra, un plazo, un servicio), sacados del acuerdo de gobierno, del discurso de investidura o del programa del partido que gobierna, con cita literal y enlace.",
        "Se distingue entre anunciar, aprobar, financiar y ejecutar: un anuncio no es un cumplimiento, y una ley aprobada sin aplicar tampoco.",
        "Un incumplimiento exige prueba. Si no hay información suficiente, el compromiso va a «no verificable», no a «incumplido».",
        "Cada cambio de estado queda en el historial del compromiso con su fecha. Nada se borra: cuando entra un Gobierno nuevo, el anterior se cierra y se conserva con su evaluación final.",
        "Una proposición de ley registrada por los grupos de los partidos del Gobierno cuenta como anuncio, igual que un proyecto del Consejo de Ministros. Un proyecto que decae al disolverse las Cortes cuenta como no aprobado.",
        "Si la norma que fija el objetivo es anterior al mandato, la aprobación no aplica y se mide solo el resultado.",
        "Se mide si se hizo lo prometido, no si era buena idea. Que dependa de las Cortes no exime: un compromiso que el Congreso tumba queda incumplido, con la votación como prueba.",
    ],
}


def calcular_estado(c, mandato):
    if c.get("verificable") is False: return "no_verificable"
    f = c.get("fases") or {}
    if not any(f.get(k) for k in FASES): return "sin_evaluar"
    v = {k: (f.get(k) or {}).get("estado") for k in FASES}
    if v["ejecucion"] == "si": return "cumplido"
    if c.get("descartado") and v["ejecucion"] != "parcial": return "incumplido"
    if any(v[k] in ("si", "parcial") for k in ("aprobacion", "financiacion", "ejecucion")): return "en_ejecucion"
    if mandato.get("estado") == "cerrado": return "incumplido"
    corte = mandato.get("fecha_corte") or HOY
    if c.get("plazo_fecha") and c["plazo_fecha"] < corte: return "incumplido"
    return "pendiente"


def validar(c, i, errores, mid):
    donde = f"{mid} #{i + 1} ({c.get('id') or c.get('titulo', '?')[:40]})"
    for k in ("titulo", "tema", "partido", "origen", "texto_original", "fuente", "fecha_compromiso", "administracion"):
        if not c.get(k): errores.append(f"{donde}: falta «{k}»")
    if c.get("tema") and c["tema"] not in TEMAS: errores.append(f"{donde}: tema desconocido «{c['tema']}»")
    if c.get("origen") and c["origen"] not in ORIGENES: errores.append(f"{donde}: origen desconocido «{c['origen']}»")
    if c.get("competencia") and c["competencia"] not in COMPETENCIAS: errores.append(f"{donde}: competencia desconocida «{c['competencia']}»")
    if not (c.get("fuente") or {}).get("url", "").startswith("http"): errores.append(f"{donde}: la fuente necesita URL")
    for k in ("fecha_compromiso", "plazo_fecha"):
        if c.get(k) and not FECHA.match(c[k]): errores.append(f"{donde}: fecha mal escrita en «{k}»")
    for k in FASES:
        fa = (c.get("fases") or {}).get(k)
        if fa is None: continue
        if fa.get("estado") not in VALORES_FASE: errores.append(f"{donde}: fase {k} con estado «{fa.get('estado')}»")
        if fa.get("estado") in ("si", "parcial") and not str(fa.get("url") or "").startswith("http"):
            errores.append(f"{donde}: la fase {k} está hecha o parcial y no trae fuente")
        if fa.get("fecha") and not FECHA.match(fa["fecha"]): errores.append(f"{donde}: fecha mal escrita en la fase {k}")
    d = c.get("descartado")
    if d and not str(d.get("url") or "").startswith("http"): errores.append(f"{donde}: un descarte necesita prueba con URL")
    for e in c.get("evidencias") or []:
        if not str(e.get("url") or "").startswith("http"): errores.append(f"{donde}: evidencia sin URL")
        if e.get("fecha") and not FECHA.match(e["fecha"]): errores.append(f"{donde}: evidencia con fecha mal escrita")


def resumen(m):
    cs = m.get("compromisos") or []
    por = lambda campo: {k: sum(1 for c in cs if c.get(campo) == k) for k in sorted({c.get(campo) for c in cs if c.get(campo)})}
    fases = {k: {v: sum(1 for c in cs if ((c.get("fases") or {}).get(k) or {}).get("estado") == v) for v in ("si", "parcial", "no", "no_aplica")} for k in FASES}
    return {k: m.get(k) for k in ("id", "nombre", "corto", "presidente", "partidos", "legislatura", "estado", "inicio", "fin", "fecha_corte", "actualizado", "nota", "fuentes", "candidatos")} | {
        "fichero": f"compromisos/{m['_fichero']}", "total": len(cs),
        "por_estado": {e: sum(1 for c in cs if c.get("estado") == e) for e in ESTADOS},
        "por_tema": por("tema"), "por_partido": por("partido"), "por_origen": por("origen"), "por_fase": fases}


def main():
    ficheros = sorted(CARPETA.glob("*.json"))
    if not ficheros: print(f"No hay mandatos en {CARPETA}"); return 1
    errores, mandatos, cambios = [], [], 0
    for f in ficheros:
        m = json.loads(f.read_text(encoding="utf8"))
        mid = m.get("id") or f.stem
        if m.get("estado") not in ("en_formacion", "en_curso", "cerrado"): errores.append(f"{mid}: estado de mandato «{m.get('estado')}»")
        cs = m.setdefault("compromisos", [])
        usados = {c["id"] for c in cs if c.get("id")}
        if len(usados) != sum(1 for c in cs if c.get("id")): errores.append(f"{mid}: ids repetidos")
        n = max([int(x.rsplit("-", 1)[1]) for x in usados if re.search(r"-\d+$", x)] or [0])
        pref = m.get("prefijo") or mid.split("-")[0]
        for i, c in enumerate(cs):
            validar(c, i, errores, mid)
            if not c.get("id"): n += 1; c["id"] = f"{pref}-{n:03d}"
            nuevo = calcular_estado(c, m)
            hist = c.setdefault("historial", [])
            if c.get("estado") != nuevo or not hist:
                hist.append({"fecha": HOY, "estado": nuevo, "nota": "Alta en el observatorio" if not hist else f"Cambia de {c.get('estado') or 'sin estado'} a {nuevo}"})
                c["estado"] = nuevo; cambios += 1; m["_cambios"] = True
        m["_fichero"] = f.name
        mandatos.append((f, m))
    if errores:
        print("Errores de validación:"); [print(" -", e) for e in errores]; return 1
    for f, m in mandatos:
        if m.get("_cambios"): m["actualizado"] = HOY
        limpio = {k: v for k, v in m.items() if not k.startswith("_")}
        f.write_text(json.dumps(limpio, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    orden = {"en_curso": 0, "en_formacion": 1, "cerrado": 2}
    lista = sorted((resumen(m) for _, m in mandatos), key=lambda r: (orden[r["estado"]], -(int((r.get("inicio") or "9999")[:4]))))
    out = {"actualizado": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
           "aviso": "Seguimiento de los compromisos de cada Gobierno de España con la misma regla para todos. Cada compromiso lleva la cita literal, la fuente, las cuatro fases (anuncio, aprobación, financiación, ejecución) con su evidencia y el historial de cambios. Nunca se borra nada.",
           "estados": ESTADOS, "criterios": CRITERIOS, "mandatos": lista}
    SALIDA.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
    marcar("compromisos")
    for r in lista: print(f"{r['id']}: {r['total']} compromisos {r['por_estado']}")
    print(f"Cambios de estado registrados: {cambios}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
