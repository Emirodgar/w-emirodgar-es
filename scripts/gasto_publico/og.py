"""Imagen para redes (Open Graph) del Observatorio del Gasto Público.

Uso:  PYTHONUTF8=1 python scripts/gasto_publico/og.py
Lee gasto-publico-espana/data.json (el treemap de la derecha usa el reparto real del
último año) y escribe assets/images/og-gasto-publico-espana.png (1200x630).
Necesita Pillow y fonttools[woff] para convertir la Inter del sitio a TTF.
"""
import json
import os
import tempfile

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
WOFF = os.path.join(RAIZ, "brujula", "assets", "fonts", "inter-latin.woff2")
SALIDA = os.path.join(RAIZ, "assets", "images", "og-gasto-publico-espana.png")
W, H = 1200, 630
ACENTO = (224, 119, 92)  # --accent del panel en modo oscuro
FONDO = (22, 23, 26)
# Colores de las funciones en el panel (modo oscuro), en el mismo orden
COLORES = {"GF10": "#338ced", "GF07": "#e76624", "GF09": "#00a888", "GF04": "#d28e05",
           "GF01": "#e24d8b", "GF03": "#0aac23", "GF02": "#9887ef"}
OTRO = "#6d7178"
CORTOS = {"GF10": "Protección social", "GF07": "Sanidad", "GF09": "Educación", "GF04": "Economía",
          "GF01": "Servicios generales", "GF03": "Seguridad", "GF02": "Defensa"}


def fuentes():
    tmp = tempfile.mkdtemp()
    out = {}
    for w in (500, 700, 800):
        f = instancer.instantiateVariableFont(TTFont(WOFF), {"wght": w})
        f.flavor = None
        ruta = os.path.join(tmp, f"inter-{w}.ttf")
        f.save(ruta)
        out[w] = ruta
    return lambda w, size: ImageFont.truetype(out[w], size)


def squarify(items, x, y, w, h):
    """Treemap «squarified» sencillo: devuelve [(clave, x, y, w, h)]."""
    total = sum(v for _, v in items)
    items = [(k, v * w * h / total) for k, v in items]
    res = []

    def peor(fila, lado):
        s = sum(a for _, a in fila)
        return max(max(lado * lado * a / (s * s), (s * s) / (lado * lado * a)) for _, a in fila)

    while items:
        lado = min(w, h)
        fila = [items.pop(0)]
        while items and peor(fila + [items[0]], lado) <= peor(fila, lado):
            fila.append(items.pop(0))
        s = sum(a for _, a in fila)
        if w >= h:  # columna a la izquierda
            cw = s / h
            yy = y
            for k, a in fila:
                res.append((k, x, yy, cw, a / cw))
                yy += a / cw
            x, w = x + cw, w - cw
        else:  # fila arriba
            rh = s / w
            xx = x
            for k, a in fila:
                res.append((k, xx, y, a / rh, rh))
                xx += a / rh
            y, h = y + rh, h - rh
    return res


def main():
    d = json.load(open(os.path.join(RAIZ, "gasto-publico-espana", "data.json"), encoding="utf-8"))
    c = d["cofog"]["S13"]
    anio = max(c["TOTAL"], key=int)
    total = c["TOTAL"][anio]
    hab = total * 1e6 / (d["macro"]["poblacion_miles"][anio] * 1e3)
    funs = sorted(((f, c[f][anio]) for f in d["nombres"]["funciones"]), key=lambda x: -x[1])
    F = fuentes()

    img = Image.new("RGB", (W, H), FONDO)
    # resplandor del acento arriba a la derecha
    glow = Image.new("RGB", (W, H), FONDO)
    gd = ImageDraw.Draw(glow)
    gd.ellipse((760, -260, 1460, 380), fill=(70, 40, 34))
    img = Image.blend(img, glow.filter(ImageFilter.GaussianBlur(140)), 1.0)
    dr = ImageDraw.Draw(img)

    # texto
    x0 = 72
    dr.text((x0, 66), "Emirodgar", font=F(800, 30), fill="white")
    lw = dr.textlength("Emirodgar", font=F(800, 30))
    dr.ellipse((x0 + lw + 3, 86, x0 + lw + 12, 95), fill=ACENTO)
    # antetítulo con espaciado de letras
    xx = x0
    for ch in "OBSERVATORIO DEL":
        dr.text((xx, 300), ch, font=F(700, 20), fill=ACENTO)
        xx += dr.textlength(ch, font=F(700, 20)) + 3
    tf = F(800, 82)
    dr.text((x0, 334), "Gasto", font=tf, fill="white")
    dr.text((x0 + dr.textlength("Gasto ", font=tf), 334), "público", font=tf, fill=ACENTO)
    miles = lambda v: f"{v:,.0f}".replace(",", ".")
    sub = [f"{miles(total / 1e3)} mil millones de euros en {anio},",
           f"{miles(hab)} € por habitante: en qué se gastan,",
           "quién los gasta y cuánto se debe."]
    for i, linea in enumerate(sub):
        dr.text((x0, 448 + i * 36), linea, font=F(500, 26), fill=(200, 202, 208))
    dr.text((x0, 572), "emirodgar.es/gasto-publico-espana", font=F(500, 22), fill=(140, 144, 152))

    # treemap
    grupos, otras = [], 0
    for f, v in funs:
        if f in COLORES:
            grupos.append((f, v))
        else:
            otras += v
    grupos.append(("OTRAS", otras))
    tx, ty, tw, th = 700, 112, 428, 470
    gap = 5
    for k, x, y, w, h in squarify(grupos, tx, ty, tw, th):
        col = COLORES.get(k, OTRO)
        dr.rounded_rectangle((x + gap / 2, y + gap / 2, x + w - gap / 2, y + h - gap / 2), radius=8, fill=col)
        pct = (otras if k == "OTRAS" else c[k][anio]) / total * 100
        nombre = CORTOS.get(k, "Otras")
        tinta = "white" if k in ("GF10", "GF02") else (24, 25, 28)
        cabe = dr.textlength(nombre, font=F(700, 21)) < w - 26
        if cabe and h > 70:
            dr.text((x + 16, y + 14), nombre, font=F(700, 21), fill=tinta)
            dr.text((x + 16, y + 40), f"{pct:.0f} %".replace(".", ","), font=F(800, 34 if w > 200 else 26), fill=tinta)
        elif w > 64 and h > 36:
            dr.text((x + 10, y + 8), f"{pct:.0f} %", font=F(700, 18), fill=tinta)

    os.makedirs(os.path.dirname(SALIDA), exist_ok=True)
    img.save(SALIDA, optimize=True)
    print("OK", SALIDA)


if __name__ == "__main__":
    main()
