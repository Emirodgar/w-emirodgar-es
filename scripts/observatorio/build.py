"""Observatorio: genera la navegación, la home y los hubs de área desde _data/areas.yml.

Qué hace:
  1. Reescribe _includes/site-header.html (menú = áreas activas) y _includes/footer.html.
  2. Copia esa cabecera y ese pie en todas las páginas estáticas que los llevan incrustados
     (y actualiza la versión de chrome.css para invalidar la caché).
  3. Genera un hub por área activa en publicaciones/hub-area-<slug>.md (paneles + análisis con
     `area:` en su front matter), el hub del Laboratorio y el índice de paneles /datos/.
  4. Rellena la rejilla de áreas de la home (index.html) entre los marcadores observatorio:areas.

Uso (desde la raíz del repo):
  python scripts/observatorio/build.py

Ejecutar tras cambiar _data/areas.yml, publicar un artículo con `area:` o tocar chrome.css.
Las áreas con `estado: en-construccion` no generan hub, ni tarjeta, ni entrada de menú.
Las subáreas (`padre: <slug>`) tienen hub y tarjeta en la home, pero no entrada de menú; su área madre las destaca arriba.
Con `menu: false` un área activa conserva hub y tarjeta en la home, pero sale del menú superior.
"""
import hashlib
import html
import pathlib
import re
import sys

import yaml

ROOT = pathlib.Path(__file__).resolve().parents[2]
SITE = "https://emirodgar.es"
MARK = "<!-- Generado por scripts/observatorio/build.py desde _data/areas.yml. No editar a mano. -->"
SKIP_DIRS = {"_site", "Antigua", "node_modules", "data-private", "_includes", "_layouts", ".git", "scripts"}

ICONS = {
    "landmark": '<path d="M3 21h18"/><path d="M5 21V10"/><path d="M9.5 21V10"/><path d="M14.5 21V10"/><path d="M19 21V10"/><path d="M12 3 21 8H3z"/>',
    "chart": '<path d="M3 3v18h18"/><path d="M7 15l4-4 3 3 6-6"/><path d="M16 8h4v4"/>',
    "wallet": '<path d="M20 7V5a2 2 0 0 0-2-2H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5"/><path d="M16.5 14h.01"/>',
    "house": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9v12h14V9"/><path d="M10 21v-6h4v6"/>',
    "heart-pulse": '<path d="M19.5 13.6 12 21l-7.5-7.4A5 5 0 0 1 12 6.1a5 5 0 0 1 7.5 7.5z"/><path d="M3.5 12h4l1.5-3 3 6 1.5-3h7"/>',
    "graduation": '<path d="M22 10 12 5 2 10l10 5z"/><path d="M6 12.2V17c3 2.5 9 2.5 12 0v-4.8"/><path d="M22 10v6"/>',
    "users": '<circle cx="9" cy="8" r="4"/><path d="M2 21v-1a5 5 0 0 1 5-5h4a5 5 0 0 1 5 5v1"/><path d="M16 4.1a4 4 0 0 1 0 7.8"/><path d="M22 21v-1a5 5 0 0 0-3-4.6"/>',
    "briefcase": '<rect x="2" y="7" width="20" height="14" rx="2"/><path d="M16 7V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v2"/><path d="M2 13h20"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "map": '<path d="M9 3 3 6v15l6-3 6 3 6-3V3l-6 3z"/><path d="M9 3v15"/><path d="M15 6v15"/>',
    "heart": '<path d="M19.5 13.6 12 21l-7.5-7.4A5 5 0 0 1 12 6.1a5 5 0 0 1 7.5 7.5z"/>',
    "cpu": '<rect x="5" y="5" width="14" height="14" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
}

SEARCH_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>'

FOOTER_LINKS = [
    ("Qué es el observatorio", "/observatorio/"),
    ("Metodología y fuentes", "/metodologia/"),
    ("Todos los paneles", "/datos/"),
    ("Laboratorio", "/laboratorio/"),
    ("Elecciones", "/elecciones/"),
    ("Castilla y León", "/castilla-y-leon/"),
    ("Actualidad", "/actualidad/"),
    ("Publicaciones", "/mapa"),
    ("Análisis", "/publicaciones-analisis"),
    ("Inteligencia artificial", "/publicaciones-inteligencia-artificial"),
    ("Servicios", "/servicios/"),
    ("Sobre mí", "/emilio"),
    ("Buscar", "/buscar/"),
]


def esc(s):
    return html.escape(str(s or ""), quote=True)


def icon(name, cls="obs-icon"):
    return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


def front_matter(text):
    m = re.match(r"---[ \t]*\r?\n(.*?)\r?\n---", text, re.S)
    if not m:
        return None
    try:
        return yaml.safe_load(m.group(1)) or {}
    except yaml.YAMLError:
        return None


def load():
    data = yaml.safe_load((ROOT / "_data" / "areas.yml").read_text(encoding="utf-8"))
    areas = data["areas"]
    slugs = {a["slug"] for a in areas}
    for a in areas:
        assert a["estado"] in ("activa", "en-construccion"), a["slug"]
        assert a["icono"] in ICONS, a["icono"]
        if a["estado"] == "activa":
            assert a.get("paneles"), f"El área activa {a['slug']} no tiene paneles"
    por_slug = {a["slug"]: a for a in areas}
    for a in areas:
        if a.get("padre"):
            madre = por_slug.get(a["padre"])
            assert madre and madre["estado"] == "activa" and not madre.get("padre"), \
                f"{a['slug']}: el área madre «{a['padre']}» no existe, no está activa o es a su vez subárea"
    arts = {s: [] for s in slugs}
    for f in sorted((ROOT / "publicaciones").glob("*.md")):
        fm = front_matter(f.read_text(encoding="utf-8"))
        if not fm or not fm.get("area"):
            continue
        tags = fm["area"] if isinstance(fm["area"], list) else [fm["area"]]
        for t in tags:
            if t not in slugs:
                sys.exit(f"{f.name}: área desconocida «{t}»")
            perma = str(fm["permalink"]).strip()
            url = perma if perma.startswith("/") else "/" + perma
            fecha = fm.get("date_modified") or fm.get("date")
            arts[t].append({"title": fm.get("title", ""), "desc": fm.get("description", ""), "url": url,
                            "fecha": str(fecha or "")})
    for t in arts:
        arts[t].sort(key=lambda x: x["fecha"], reverse=True)
    return data, areas, arts


# ---------------------------------------------------------------- cabecera y pie

def header(activas):
    items = "\n".join(f'        <li><a class="sg-nav__link" href="/{a["slug"]}/">{esc(a["nombre"])}</a></li>' for a in activas)
    tpl = (ROOT / "_includes" / "site-header.html").read_text(encoding="utf-8")
    tools = re.search(r'      <div class="sg-nav__tools">.*?\n      </div>', tpl, re.S).group(0)
    tools = re.sub(r'\s*<a class="sg-btn" href="/emilio">Sobre mí</a>', "", tools)
    return f"""<header class="sg-header" role="banner">
  <div class="sg-header__inner">
    <a class="sg-logo" href="/" aria-label="Emirodgar, inicio">Emirodgar<i aria-hidden="true"></i></a>
    <button class="sg-hamburger" type="button" aria-label="Abrir menú" aria-expanded="false" aria-controls="sg-nav"><span></span></button>
    <nav class="sg-nav" id="sg-nav" aria-label="Áreas del observatorio">
      <ul class="sg-nav__list">
{items}
      </ul>
{tools}
    </nav>
  </div>
</header>
"""


def footer(activas):
    tpl = (ROOT / "_includes" / "footer.html").read_text(encoding="utf-8")
    social = re.search(r'    <div class="sg-footer__social">.*?\n    </div>', tpl, re.S).group(0)
    copy = re.search(r'  <div class="sg-copyright">.*?</div>', tpl, re.S).group(0)
    # Primero todas las áreas activas (también las que no salen en el menú superior), luego el resto
    areas = [(a["nombre"], f'/{a["slug"]}/') for a in activas]
    links = "\n".join(f'      <a href="{u}">{esc(t)}</a>' for t, u in areas + FOOTER_LINKS)
    return f"""<footer class="sg-footer">
  <div class="sg-footer__inner">
    <div>
      <a class="sg-logo" href="/" aria-label="Emirodgar, inicio">Emirodgar<i aria-hidden="true"></i></a>
      <p class="sg-footer__about">Observatorio independiente de información pública. España, explicada con datos oficiales y con la fuente de cada cifra.</p>
    </div>
    <nav class="sg-footer__nav" aria-label="Pie de página">
{links}
    </nav>
{social}
  </div>
{copy}
</footer>
"""


def sync_chrome(head, foot):
    vers = {n: hashlib.md5((ROOT / "assets" / "css" / f"{n}.css").read_bytes()).hexdigest()[:8] for n in ("chrome", "site")}

    def bump(s):
        for n, v in vers.items():
            s = re.sub(rf"/{n}\.css\?v=[0-9a-z]+", f"/{n}.css?v={v}", s)
        return s
    head_s, foot_s = head.strip(), foot.strip()
    n = 0
    for p in sorted(ROOT.rglob("*.html")):
        if SKIP_DIRS & set(p.relative_to(ROOT).parts):
            continue
        t = p.read_text(encoding="utf-8")
        if '<header class="sg-header"' not in t:
            continue
        t2 = re.sub(r'<header class="sg-header".*?</header>', lambda m: head_s, t, count=1, flags=re.S)
        t2 = re.sub(r'<footer class="sg-footer">.*?</footer>', lambda m: foot_s, t2, count=1, flags=re.S)
        t2 = bump(t2)
        if t2 != t:
            p.write_bytes(t2.encode("utf-8"))
            n += 1
    hp = ROOT / "_includes" / "head.html"
    t = hp.read_text(encoding="utf-8")
    hp.write_bytes(bump(t).encode("utf-8"))
    return n


# ---------------------------------------------------------------- hubs

def card(titulo, url, desc, meta=""):
    m = f'<p class="hub-card__meta">{meta}</p>' if meta else ""
    return f'<li><a class="hub-card" href="{SITE}{url}"><strong>{esc(titulo)}</strong><span>{esc(desc)}</span></a>{m}</li>'


def write_page(path, fm, body):
    lines = ["---"] + [f"{k}: {v}" for k, v in fm.items()] + ["---", MARK, "", body.strip(), ""]
    text = "\n".join(lines)
    assert front_matter(text) is not None, path
    old = path.read_text(encoding="utf-8") if path.exists() else None
    if old != text:
        path.write_bytes(text.encode("utf-8"))


def q(s):
    s = str(s)
    assert ": " not in s, f"Sin «: » en el front matter: {s}"
    return '"' + s.replace('"', "'") + '"'


def hub_area(a, activas, arts):
    partes = [f"# {a['nombre']}", "", esc(a["descripcion"]), ""]
    madre = next((o for o in activas if o["slug"] == a.get("padre")), None)
    if madre:
        partes += [f'<p class="obs-note">Forma parte del área de <a href="{SITE}/{madre["slug"]}/">{esc(madre["nombre"])}</a>.</p>', ""]
    hijas = [o for o in activas if o.get("padre") == a["slug"]]
    for h in hijas:
        meta = f'{len(h["paneles"])} paneles' if len(h["paneles"]) != 1 else "1 panel"
        if arts[h["slug"]]:
            meta += f' · {len(arts[h["slug"]])} análisis'
        partes += [f"## {esc(h['nombre'])}", "", '<ul class="hub-grid">',
                   card(h["nombre"], f'/{h["slug"]}/', h["descripcion"], meta),
                   card(h["paneles"][0]["titulo"], h["paneles"][0]["url"], h["paneles"][0]["desc"],
                        f'Fuente: {esc(h["paneles"][0]["fuente"])}' if h["paneles"][0].get("fuente") else ""),
                   "</ul>", ""]
    partes += ["## Paneles", "", '<ul class="hub-grid">']
    for p in a["paneles"]:
        meta = f'Fuente: {esc(p["fuente"])}' if p.get("fuente") else ""
        partes.append(card(p["titulo"], p["url"], p["desc"], meta))
    partes += ["</ul>", ""]
    lista = arts[a["slug"]]
    if lista:
        partes += ["## Análisis", ""]
        for x in lista:
            d = f" {esc(x['desc'])}" if x["desc"] else ""
            partes.append(f'- <a href="{SITE}{x["url"]}">{esc(x["title"])}</a>.{d}')
        partes.append("")
    if a.get("enlaces"):
        partes += ["## Más sobre este tema", ""]
        for e in a["enlaces"]:
            partes.append(f'- <a href="{SITE}{e["url"]}">{esc(e["titulo"])}</a>. {esc(e["desc"])}')
        partes.append("")
    otras = " · ".join(f'<a href="{SITE}/{o["slug"]}/">{esc(o["nombre"])}</a>' for o in activas if o is not a)
    partes += ["## Otras áreas del observatorio", "", otras, "",
               f'<p class="obs-note">Cómo se obtienen y actualizan los datos, en la <a href="{SITE}/metodologia/">metodología</a>.</p>']
    fm = {
        "title": q(f"{a['nombre']} en España, paneles y análisis con datos oficiales"),
        "description": q(a["descripcion"]),
        "image": "https://emirodgar.es/assets/images/og-home.png",
        "author": "Emirodgar",
        "lang": "es_ES",
        "schema": "CollectionPage",
        "permalink": f"/{a['slug']}/",
        "area_hub": a["slug"],
    }
    write_page(ROOT / "publicaciones" / f"hub-area-{a['slug']}.md", fm, "\n".join(partes))


def hub_laboratorio(lab):
    partes = ["# Laboratorio", "",
              "Proyectos experimentales que siguen publicados pero no forman parte del observatorio, porque no tratan "
              "sobre información pública española o porque trabajan con datos que no son oficiales.", "",
              '<ul class="hub-grid">'] + [card(x["titulo"], x["url"], x["desc"]) for x in lab] + ["</ul>"]
    fm = {"title": q("Laboratorio, proyectos experimentales de Emirodgar"),
          "description": q("Proyectos experimentales fuera del observatorio, como el resumen semanal de Wikipedia, FARO o Argos."),
          "image": "https://emirodgar.es/assets/images/og-home.png",
          "author": "Emirodgar", "lang": "es_ES", "schema": "CollectionPage", "permalink": "/laboratorio/"}
    write_page(ROOT / "publicaciones" / "hub-laboratorio.md", fm, "\n".join(partes))


def hub_datos(activas):
    partes = ["# Todos los paneles", "",
              "Los paneles del observatorio, agrupados por área. Todos son gratuitos y enseñan de dónde sale cada cifra.", ""]
    for a in activas:
        partes += [f'## <a href="{SITE}/{a["slug"]}/">{esc(a["nombre"])}</a>', "", '<ul class="hub-grid">']
        partes += [card(p["titulo"], p["url"], p["desc"], f'Fuente: {esc(p["fuente"])}' if p.get("fuente") else "") for p in a["paneles"]]
        partes += ["</ul>", ""]
    partes.append(f'<p class="obs-note">Los proyectos experimentales están en el <a href="{SITE}/laboratorio/">Laboratorio</a>.</p>')
    fm = {"title": q("Todos los paneles del observatorio, datos oficiales de España por área"),
          "description": q("Paneles gratuitos con datos oficiales de España, agrupados por área. Política, economía, vivienda, empleo, territorio y ayudas."),
          "image": "https://emirodgar.es/assets/images/og-home.png",
          "author": "Emirodgar", "lang": "es_ES", "schema": "CollectionPage", "permalink": "/datos/"}
    write_page(ROOT / "publicaciones" / "hub-datos.md", fm, "\n".join(partes))


# ---------------------------------------------------------------- home

def home(activas, arts):
    def plural(n, s, p):
        return f"{n} {s if n == 1 else p}"
    tarjetas = []
    for a in activas:
        meta = plural(len(a["paneles"]), "panel", "paneles")
        if arts[a["slug"]]:
            meta += " · " + plural(len(arts[a["slug"]]), "análisis", "análisis")
        tarjetas.append(f'        <li><a class="obs-area" href="/{a["slug"]}/">{icon(a["icono"])}'
                        f'<strong>{esc(a["nombre"])}</strong><span>{meta}</span></a></li>')
    bloque = ("<!-- observatorio:areas -->\n      <ul class=\"obs-areas\">\n" + "\n".join(tarjetas) +
              "\n      </ul>\n      <!-- /observatorio:areas -->")
    p = ROOT / "index.html"
    t = p.read_text(encoding="utf-8")
    t2, n = re.subn(r"<!-- observatorio:areas -->.*?<!-- /observatorio:areas -->", lambda m: bloque, t, flags=re.S)
    assert n == 1, "Faltan los marcadores observatorio:areas en index.html"
    if t2 != t:
        p.write_bytes(t2.encode("utf-8"))


def main():
    data, areas, arts = load()
    activas = [a for a in areas if a["estado"] == "activa"]
    head, foot = header([a for a in activas if not a.get("padre") and a.get("menu", True)]), footer(activas)
    (ROOT / "_includes" / "site-header.html").write_bytes(head.encode("utf-8"))
    (ROOT / "_includes" / "footer.html").write_bytes(foot.encode("utf-8"))
    n = sync_chrome(head, foot)
    for a in areas:
        f = ROOT / "publicaciones" / f"hub-area-{a['slug']}.md"
        if a["estado"] == "activa":
            hub_area(a, activas, arts)
        elif f.exists() and MARK in f.read_text(encoding="utf-8"):
            f.unlink()
    hub_laboratorio(data.get("laboratorio", []))
    hub_datos(activas)
    home(activas, arts)
    print(f"Áreas activas: {', '.join(a['slug'] + (' (en ' + a['padre'] + ')' if a.get('padre') else '') for a in activas)}")
    print(f"En construcción: {', '.join(a['slug'] for a in areas if a['estado'] != 'activa')}")
    print(f"Páginas estáticas con cabecera/pie actualizados: {n}")
    for a in areas:
        print(f"  {a['slug']:15} paneles={len(a.get('paneles') or []):2}  análisis={len(arts[a['slug']]):2}")


if __name__ == "__main__":
    main()
