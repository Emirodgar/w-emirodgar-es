#!/usr/bin/env python3
"""Atalaya: contenido estático e indexable para /atalaya/congreso/ (el panel es JavaScript puro y no tenía texto ni enlaces rastreables).

Escribe, entre las marcas <!--hub-congreso--> y <!--/hub-congreso-->, un bloque con texto, tabla de grupos, FAQ, datos estructurados
(CollectionPage + FAQPage + BreadcrumbList) y la lista de los 350 diputados por provincia enlazando a sus fichas. Es idempotente.
Los enlaces salen de las fichas ya publicadas en atalaya/fichas/diputado/ (título «Nombre, diputado/a por Provincia (PARTIDO)»), así que
coinciden siempre con las URL reales; los grupos y la legislatura, de atalaya/data/parlamento/congreso.json.
Uso (raíz del repo, después de build_fichas.py): python3 scripts/atalaya/congreso_hub.py
"""
import html, json, re
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
PAGINA = RAIZ / "atalaya/congreso/index.html"
FICHAS = RAIZ / "atalaya/fichas/diputado"
BASE = "https://emirodgar.es"
E = html.escape
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def fecha_es(iso):
    y, m, d = iso.split("-"); return f"{int(d)} de {MESES[int(m) - 1]} de {y}"


def main():
    cg = json.loads((RAIZ / "atalaya/data/parlamento/congreso.json").read_text(encoding="utf8"))
    act = cg["legislatura_actual"]; leg = cg["legislaturas"][str(act)]
    disol = cg.get("disolucion"); cap = cg["capturado"]
    vig = [m for m in cg["mandatos"] if m["l"] == act and m.get("vig")]
    grupos = Counter((m.get("g") or "Grupo todavía sin publicar").replace("Grupo Parlamentario ", "").replace(" en el Congreso", "") for m in vig)
    # diputados publicados: nombre, provincia, partido y ruta, leídos de las fichas
    por_prov = defaultdict(list)
    for f in sorted(FICHAS.glob("*/index.html")):
        t = re.search(r"<title>(.*?) \| Atalaya</title>", f.read_text(encoding="utf8"))
        m = t and re.match(r"(.+?), diputado/a por (.+?) \((.+?)\)$", html.unescape(t.group(1)))
        if m: por_prov[m.group(2)].append((m.group(1), f"/atalaya/fichas/diputado/{f.parent.name}/", m.group(3)))
    n = sum(len(v) for v in por_prov.values())
    if n != len(vig): print(f"AVISO: {n} fichas publicadas frente a {len(vig)} diputados vigentes: ejecutar build_fichas.py antes")
    url = f"{BASE}/atalaya/congreso/"
    faqs = [
        ("¿Cuántos diputados tiene el Congreso de los Diputados?", "El Congreso tiene 350 diputados, elegidos por circunscripciones provinciales; Ceuta y Melilla eligen uno cada una. La mayoría absoluta está en 176 escaños."),
        (f"¿Quién ocupa los escaños ahora?", f"Los {len(vig)} diputados de la {leg['nombre']}, que empezó el {fecha_es(leg['inicio'])} tras las elecciones del 29 de noviembre de 2026." if not disol else f"Mientras las nuevas Cortes no se constituyan, este panel muestra a quienes ocupaban el escaño al disolverse la {leg['nombre']}"
         f" ({fecha_es(disol)}). Los resultados de las elecciones del 29 de noviembre de 2026 dan una nueva composición cuando se constituya la siguiente legislatura."),
        ("¿De dónde salen los datos?", "De los datos abiertos del Congreso de los Diputados (listado de diputados, altas y bajas) y de los resultados provinciales de cada elección. Nada se borra: cada legislatura queda archivada."),
    ]
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Congreso de los Diputados: quién ocupa los 350 escaños", "url": url, "inLanguage": "es", "dateModified": cap,
           "description": f"Los {len(vig)} diputados de la {leg['nombre']} en un mapa, con su ficha, el histórico de legislaturas y quién entra y quién sale.",
           "author": {"@type": "Person", "@id": "https://emirodgar.com/#person", "name": "Emilio Rodríguez García", "url": "https://emirodgar.com/emilio-rodriguez"}},
          {"@context": "https://schema.org", "@type": "FAQPage", "inLanguage": "es", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
          {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
              {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"}, {"@type": "ListItem", "position": 2, "name": "Congreso", "item": url}]}]
    filas = "".join(f"<tr><td>{E(g)}</td><td class='n'>{c}</td></tr>" for g, c in grupos.most_common())
    provs = "".join(
        f"<details><summary>{E(p)} <span class='mut'>({len(v)})</span></summary><ul>" + "".join(f"<li><a href='{r}'>{E(nom)}</a> <span class='mut'>{E(pt)}</span></li>" for nom, r, pt in sorted(v)) + "</ul></details>"
        for p, v in sorted(por_prov.items()))
    bloque = f"""<!--hub-congreso-->
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
<style>.hubc .card{{margin:12px 16px}}.hubc p,.hubc li{{line-height:1.55}}.hubc table{{max-width:520px}}.hubc td.n{{text-align:right;font-family:var(--mono)}}.hubc .mut{{color:var(--mut)}}.hubc details{{margin:.4em 0}}.hubc summary{{cursor:pointer;font-weight:600}}.hubc ul{{columns:2 260px;margin:.4em 0 .8em 1.2em}}.hubc a{{color:var(--acc)}}</style>
<div class="hubc">
<section class="card" aria-labelledby="hubT">
  <h2 id="hubT"><span>Quién ocupa los 350 escaños del Congreso de los Diputados</span></h2>
  <div class="body">
    <p>El Congreso de los Diputados tiene 350 escaños y su mayoría absoluta está en 176. Este panel recoge a los {len(vig)} diputados de la {E(leg['nombre'])}, que empezó el {fecha_es(leg['inicio'])}{(' y se disolvió el ' + fecha_es(disol)) if disol else ''}: dónde se les eligió, a qué grupo pertenecen y quién entró o salió respecto a cada legislatura anterior desde 1977.{' Los resultados de las elecciones generales del 29 de noviembre de 2026 darán la composición de la siguiente cuando se constituyan las nuevas Cortes.' if disol else ''}</p>
    <p>Cada nombre de la lista enlaza a su ficha. También puedes ver la <a href="/atalaya/fichas/legislatura/{leg['nombre'].split()[0].lower()}/">composición y renovación de la {E(leg['nombre'])}</a>, el <a href="/atalaya/fichas/legislatura/">listado de las {len(cg['legislaturas'])} legislaturas</a> y las <a href="/atalaya/fichas/">fichas por provincia</a>. Cómo vota cada diputado, cuánto participa, qué cargos tiene y cuánto cobra está en <a href="/atalaya/actividad-parlamentaria/">actividad parlamentaria</a>. Fuente: <a href="https://www.congreso.es/es/opendata/diputados">datos abiertos del Congreso de los Diputados</a>. Actualizado el {fecha_es(cap)}.</p>
    <h3>Diputados por grupo parlamentario</h3>
    <table><thead><tr><th>Grupo</th><th>Diputados</th></tr></thead><tbody>{filas}</tbody></table>
    <h3>Diputados por provincia</h3>
    {provs}
    <h3>Preguntas frecuentes</h3>
    {''.join(f"<h4>{E(q)}</h4><p>{E(a)}</p>" for q, a in faqs)}
  </div>
</section>
</div>
<!--/hub-congreso-->"""
    with open(PAGINA, encoding="utf8", newline="") as fh: t = fh.read()
    if "<!--hub-congreso-->" in t:
        t = re.sub(r"<!--hub-congreso-->.*?<!--/hub-congreso-->", lambda _: bloque, t, flags=re.S)
    else:
        marca = '<script src="/atalaya/assets/parlamento.js"'
        assert t.count(marca) == 1
        t = t.replace(marca, bloque + "\n" + marca)
    t = t.replace('<meta name="robots" content="noindex, nofollow">', '<meta name="robots" content="index, follow, max-snippet:-1, max-image-preview:large">')
    with open(PAGINA, "w", encoding="utf8", newline="") as fh: fh.write(t)
    print(f"Hub escrito: {len(vig)} diputados, {len(por_prov)} provincias, {len(grupos)} grupos")


if __name__ == "__main__":
    main()
