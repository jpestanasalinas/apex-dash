# Logos de marca para el relative y la clasificacion. Los PNG de logos/ son siluetas blancas (uno por marca),
# hechas a partir de logos/svg/ (Simple Icons) y, para Alpine, Dallara, Lexus, Ligier y Radical, de
# github.com/filippofilip95/car-logos-dataset v2.9.0. Son marcas registradas de sus duenos.
# Que marca es cada coche lo decide relative_pilotos.js; el nombre del archivo es el de la marca.
import glob
import io
import os

from PIL import Image

LOGO_W, LOGO_H = 96, 64
DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logos")


def brands():
    return sorted(os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(DIR, "*.png")))


def image_name(brand):
    return "apex_marca_" + brand


def all_logos():
    """{nombre de imagen: PNG}: cada logo recortado y centrado en un lienzo 3:2 transparente."""
    out = {}
    for brand in brands():
        im = Image.open(os.path.join(DIR, brand + ".png")).convert("RGBA")
        im = im.crop(im.getchannel("A").getbbox())
        im.thumbnail((LOGO_W, LOGO_H), Image.LANCZOS)
        canvas = Image.new("RGBA", (LOGO_W, LOGO_H), (0, 0, 0, 0))
        canvas.alpha_composite(im, ((LOGO_W - im.width) // 2, (LOGO_H - im.height) // 2))
        buf = io.BytesIO()
        canvas.save(buf, "PNG")
        out[image_name(brand)] = buf.getvalue()
    return out
