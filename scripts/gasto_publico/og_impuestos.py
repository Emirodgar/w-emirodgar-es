"""Imagen para redes de «¿A dónde van mis impuestos?».

Uso:  PYTHONUTF8=1 python scripts/gasto_publico/og_impuestos.py
Lee a-donde-van-mis-impuestos/data.json (impuestos.py) y escribe assets/images/og-a-donde-van-mis-impuestos.png.
Muestra a dónde van 100 € de impuestos según el reparto real del último año.
"""
import json
import os

from PIL import Image, ImageDraw

from og import ACENTO, COLORES, FONDO, OTRO, RAIZ, H, W, fuentes

SALIDA = os.path.join(RAIZ, "assets", "images", "og-a-donde-van-mis-impuestos.png")
CORTOS = {"GF10": "Protección social", "GF07": "Sanidad", "GF09": "Educación", "GF04": "Asuntos económicos",
          "GF01": "Administración y deuda", "GF03": "Seguridad y justicia", "GF02": "Defensa"}


def main():
    d = json.load(open(os.path.join(RAIZ, "a-donde-van-mis-impuestos", "data.json"), encoding="utf-8"))
    tot = d["total_mio"]
    F = fuentes()
    im = Image.new("RGB", (W, H), FONDO)
    dr = ImageDraw.Draw(im)
    x0 = 64
    dr.text((x0, 52), "Emirodgar", font=F(800, 28), fill="white")
    lw = dr.textlength("Emirodgar", font=F(800, 28))
    dr.ellipse((x0 + lw + 4, 72, x0 + lw + 12, 80), fill=ACENTO)
    dr.text((x0, 120), "¿A dónde van", font=F(800, 64), fill="white")
    dr.text((x0, 194), "mis impuestos?", font=F(800, 64), fill="white")
    dr.text((x0, 284), "De cada 100 € de gasto público:", font=F(500, 26), fill=(164, 167, 173))

    # barra apilada
    x, bw, y = x0, W - 2 * x0, 330
    for f in d["funciones"]:
        w = bw * f["mio"] / tot
        dr.rectangle((x, y, x + max(1, w - 3), y + 34), fill=COLORES.get(f["id"], OTRO))
        x += w

    # leyenda con euros de cada 100
    top = d["funciones"][:6]
    for i, f in enumerate(top):
        col, fila = i % 3, i // 3
        X, Y = x0 + col * 360, 400 + fila * 82
        dr.rectangle((X, Y + 10, X + 16, Y + 26), fill=COLORES.get(f["id"], OTRO))
        dr.text((X + 28, Y), f"{f['mio'] / tot * 100:.0f} €".replace(".", ","), font=F(800, 34), fill="white")
        dr.text((X + 28, Y + 42), CORTOS.get(f["id"], f["nombre"]), font=F(500, 20), fill=(200, 202, 206))

    dr.text((x0, H - 46), f"Calcula tu reparto · gasto de las AAPP en {d['anio']} (Eurostat)", font=F(500, 20), fill=(124, 128, 135))
    url = "emirodgar.es/a-donde-van-mis-impuestos"
    dr.text((W - x0 - dr.textlength(url, font=F(700, 20)), H - 46), url, font=F(700, 20), fill=ACENTO)
    im.save(SALIDA, optimize=True)
    print("OK", SALIDA)


if __name__ == "__main__":
    main()
