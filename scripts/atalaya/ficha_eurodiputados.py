#!/usr/bin/env python3
"""Atalaya: fichas de todos los eurodiputados de España (estáticas e indexables).

  /atalaya/fichas/eurodiputado/             índice: en activo y anteriores
  /atalaya/fichas/eurodiputado/<slug>/      una ficha por persona que ha sido eurodiputada por España (desde 1987)

Solo datos oficiales del Parlamento Europeo recogidos en atalaya/data/parlamento/europarlamento.json (nacimiento, partido, grupo,
altas y bajas por legislatura y foto oficial). No inventa biografía: lo que no consta se dice. Nunca se borra nada: cada regeneración
reescribe las fichas con los datos vigentes. También escribe atalaya/data/parlamento/europarlamento_fichas.json (id -> slug) para que
el panel enlace a cada ficha.

Uso (raíz del repo): python3 scripts/atalaya/ficha_eurodiputados.py   (build_fichas.py también lo invoca)
"""
import json
import re
import sys
import unicodedata
from html import escape as E
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ficha_politico_autonomico as F

BASE, D, J, fecha_es = F.BASE, F.D, F.J, F.fecha_es
ROM = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII", 9: "IX", 10: "X"}
GRUPOS = {"PPE": "Partido Popular Europeo", "S&D": "Socialistas y Demócratas", "Renew": "Renew Europe", "Verts/ALE": "Los Verdes/ALE",
          "The Left": "La Izquierda (GUE/NGL)", "GUE/NGL": "La Izquierda (GUE/NGL)", "ECR": "Conservadores y Reformistas", "PfE": "Patriotas por Europa",
          "NI": "No inscritos", "ESN": "Europa de las Naciones Soberanas"}


def slug(s):
    t = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def f_es(x):
    return fecha_es(x) if x else ""


def periodo(m):
    return (f_es(m.get("alta")) or "—") + (" → " + f_es(m["baja"]) if m.get("baja") else "")


def generar():
    d = J(D / "parlamento/europarlamento.json")
    cur = d["legislatura_actual"]; cap = d["capturado"]
    por_p = {}
    for m in d["mandatos"]: por_p.setdefault(m["p"], []).append(m)
    # slugs únicos
    usados, sl = {}, {}
    for pid, p in sorted(d["personas"].items(), key=lambda kv: kv[1]["n"]):
        if pid not in por_p: continue   # sin mandatos en los datos cargados: no hay ficha que publicar
        s = slug(p["n"]) or pid
        if s in usados: s = f"{s}-{pid}"
        usados[s] = pid; sl[pid] = s
    urls, filas_act, filas_ant = [], [], []
    leg = d["legislaturas"]
    for pid, p in d["personas"].items():
        ms = sorted(por_p.get(pid, []), key=lambda m: -m["l"])
        if not ms: continue
        m0 = ms[0]; en_activo = m0["l"] == cur and m0.get("vig")
        fem = p.get("sexo") == "M"
        eur = "eurodiputada" if fem else "eurodiputado"
        grupo = GRUPOS.get(m0.get("g"), m0.get("g"))
        nombre = p["n"]; ruta = f"eurodiputado/{sl[pid]}/"; url = f"{BASE}/atalaya/fichas/{ruta}"
        legs = ", ".join(ROM[m["l"]] for m in sorted(ms, key=lambda m: m["l"]))
        primero = min((m.get("alta") or "9999") for m in ms); ultimo = max((m.get("baja") or cap) for m in ms)
        if en_activo:
            resp = (f"{nombre} es {eur} de España en la {ROM[cur]} legislatura del Parlamento Europeo" + (f" por {m0['pt']}" if m0.get("pt") else "")
                    + (f", en el grupo {grupo}" if grupo else "") + (f", desde el {f_es(m0['alta'])}" if m0.get("alta") else "") + ".")
        else:
            resp = (f"{nombre} fue {eur} de España en {'las legislaturas ' if len(ms) > 1 else 'la legislatura '}{legs} del Parlamento Europeo"
                    + (f", entre {f_es(primero)} y {f_es(ultimo)}" if primero != "9999" else "") + (f", por {m0['pt']}" if m0.get("pt") else "") + ".")
        nac = (f"Nació el {f_es(p['nac'])}" + (f" en {p['lugar']}" if p.get("lugar") else "") + ".") if p.get("nac") else "La fecha de nacimiento no consta en la fuente consultada."
        filas = "".join(
            f"<tr><td>{ROM[m['l']]} · {E(leg[str(m['l'])]['nombre'].split('(')[-1].rstrip(')') if str(m['l']) in leg else '')}</td><td>{E(m.get('pt') or '—')}</td>"
            f"<td>{E(GRUPOS.get(m.get('g'), m.get('g')) or '—')}</td><td>{E(periodo(m))}</td></tr>" for m in ms)
        foto = (f"<p><img src='{E(p['foto'])}' alt='Foto oficial de {E(nombre)} (Parlamento Europeo)' width='120' height='150' loading='lazy' "
                "style='border-radius:8px;float:right;margin:0 0 8px 12px;object-fit:cover'></p>") if p.get("foto") else ""
        faqs = [(f"¿Quién es {nombre}?", resp),
                (f"¿En qué legislaturas ha sido {eur} {nombre}?", f"En {'las legislaturas' if len(ms) > 1 else 'la legislatura'} {legs} del Parlamento Europeo."),
                (f"¿A qué grupo político europeo pertenece {nombre}?" if en_activo else f"¿A qué grupo político europeo perteneció {nombre}?",
                 (f"{'Pertenece' if en_activo else 'Perteneció'} al grupo {grupo}" if grupo else "El grupo no consta en la fuente consultada") + (f", por {m0['pt']}." if m0.get("pt") else "."))]
        cuerpo = (f"<p class='meta'>Datos del Parlamento Europeo capturados el {fecha_es(cap)} · {'En activo' if en_activo else 'Anterior'}</p>{foto}"
                  f"<p class='ans'>{E(resp)}</p><p>{E(nac)}</p>"
                  f"<h2>Mandatos</h2><table class='mt'><thead><tr><th>Legislatura</th><th>Partido</th><th>Grupo europeo</th><th>Periodo</th></tr></thead><tbody>{filas}</tbody></table>"
                  "<p class='meta'>Las altas y bajas son las registradas por el Parlamento Europeo; una baja a mitad de legislatura indica relevo por dimisión, incompatibilidad u otra causa.</p>"
                  "<h2>Qué no incluye</h2><p class='warn'>Esta ficha recoge solo los datos oficiales del Parlamento Europeo: no incluye votaciones, declaraciones ni trayectoria fuera del Parlamento Europeo.</p>"
                  "<h2>Preguntas frecuentes</h2>" + "".join(f"<h3>{E(q)}</h3><p>{E(a)}</p>" for q, a in faqs) +
                  "<h2>Para seguir profundizando</h2><ul>"
                  f"<li><a href='https://www.europarl.europa.eu/meps/es/{E(pid)}'>Ficha oficial en el Parlamento Europeo</a></li>"
                  "<li><a href='/atalaya/europarlamento/'>Panel del Parlamento Europeo en Atalaya</a>: hemiciclo, voto por provincia e histórico</li>"
                  "<li><a href='/atalaya/fichas/eurodiputado/'>Todos los eurodiputados de España</a></li></ul>")
        titulo = f"{nombre}: {eur} de España, mandatos y grupo"
        h1 = f"¿Quién es {nombre}?"
        ld = [{"@context": "https://schema.org", "@type": "ProfilePage", "headline": titulo, "description": resp, "inLanguage": "es", "dateModified": cap,
               "author": {"@type": "Person", "name": "Emilio Rodríguez García", "url": f"{BASE}/sobre-mi"},
               "mainEntity": {"@type": "Person", "name": nombre, "jobTitle": "Miembro del Parlamento Europeo", "url": url,
                              **({"birthDate": p["nac"]} if p.get("nac") else {}), **({"image": p["foto"]} if p.get("foto") else {})}, "mainEntityOfPage": url},
              {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faqs]},
              {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [
                  {"@type": "ListItem", "position": 1, "name": "Atalaya", "item": f"{BASE}/atalaya/"},
                  {"@type": "ListItem", "position": 2, "name": "Eurodiputados", "item": f"{BASE}/atalaya/fichas/eurodiputado/"},
                  {"@type": "ListItem", "position": 3, "name": nombre, "item": url}]}]
        bc = f"<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/eurodiputado/'>Eurodiputados</a> › {E(nombre)}"
        pie = (f"Elaborado por <a href=\"https://emirodgar.es/sobre-mi\">Emilio Rodríguez García</a> con el panel <a href=\"/atalaya/\">Atalaya</a>. "
               f"Datos del Parlamento Europeo capturados el {fecha_es(cap)}. No es una opinión política ni una recomendación de voto. <a href=\"/atalaya/privacidad/\">Política de privacidad</a>.")
        urls.append(F.pagina(ruta, titulo, resp[:155], h1, cuerpo, ld, bc, pie))
        fila = f"<li><a href='/atalaya/fichas/{ruta}'>{E(nombre)}</a> <span class='meta'>({E(m0.get('pt') or 'sin partido')}, {legs})</span></li>"
        (filas_act if en_activo else filas_ant).append((nombre, fila))
    # índice
    srt = lambda L: "".join(f for _, f in sorted(L, key=lambda x: slug(x[0])))
    resp = f"{len(filas_act)} eurodiputados representan hoy a España en el Parlamento Europeo (X legislatura) y {len(filas_ant)} más lo han sido desde 1987."
    cuerpo = (f"<p class='meta'>Datos del Parlamento Europeo capturados el {fecha_es(cap)}</p><p class='ans'>{E(resp)}</p>"
              f"<h2>En activo ({len(filas_act)})</h2><ul>{srt(filas_act)}</ul><h2>Anteriores ({len(filas_ant)})</h2><ul>{srt(filas_ant)}</ul>"
              "<p class='meta'>Hemiciclo, voto por provincia e histórico: <a href='/atalaya/europarlamento/'>panel del Parlamento Europeo</a>.</p>")
    ld = [{"@context": "https://schema.org", "@type": "CollectionPage", "name": "Eurodiputados de España", "url": f"{BASE}/atalaya/fichas/eurodiputado/", "inLanguage": "es"}]
    F.pagina("eurodiputado/", "Eurodiputados de España: en activo y anteriores", resp, "¿Quiénes son los eurodiputados de España?", cuerpo, ld,
                         "<a href='/atalaya/'>Atalaya</a> › <a href='/atalaya/fichas/'>Fichas</a> › Eurodiputados",
                         f"Datos del Parlamento Europeo capturados el {fecha_es(cap)}. <a href=\"/atalaya/privacidad/\">Política de privacidad</a>.")   # el índice lo enlaza build_fichas
    (D / "parlamento/europarlamento_fichas.json").write_text(json.dumps(sl, ensure_ascii=False, separators=(",", ":")), encoding="utf8")
    return urls


if __name__ == "__main__":
    u = generar()
    print(len(u), "fichas de eurodiputados (más el índice)")
