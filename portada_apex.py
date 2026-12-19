# Dibuja la portada de Apex Dash (la imagen <NAME>.djson.png que SimHub muestra en la lista de dashboards):
# minimalista, solo el nombre en dos lineas (el piano rojo y blanco de _piano() esta desactivado por ahora).
import io, math, os
from PIL import Image, ImageDraw, ImageFont

K = 2                     # sobremuestreo para suavizar bordes

BG = (0, 0, 0)
WHITE = (255, 255, 255)
ACCENT = (0, 184, 212)
RED = (255, 23, 68)


def _font(size, bold=False):
    # Cousine (la fuente del dashboard) viene con SimHub; si no esta, se busca una monoespaciada parecida
    nombre = "Cousine-Bold.ttf" if bold else "Cousine-Regular.ttf"
    for p in (os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "SimHub", "DashFonts", nombre),
              os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "consolab.ttf" if bold else "consola.ttf"),
              "DejaVuSansMono-Bold.ttf" if bold else "DejaVuSansMono.ttf"):
        try:
            return ImageFont.truetype(p, size * K)
        except OSError:
            pass
    return ImageFont.load_default(size * K)


def _piano(d, cx, cy, r, ancho, a0, a1, tramos):
    # arco de piano: franjas rojas y blancas alternas sobre una corona circular
    paso = (a1 - a0) / tramos
    for j in range(tramos):
        pts = []
        for r_, sentido in ((r, 1), (r - ancho, -1)):
            angs = [a0 + paso * (j + q / 8) for q in range(9)][::sentido]
            pts += [((cx + r_ * math.cos(a)) * K, (cy + r_ * math.sin(a)) * K) for a in angs]
        d.polygon(pts, fill=RED if j % 2 else WHITE)


def portada(w=1600, h=720):
    im = Image.new("RGB", (w * K, h * K), BG)
    d = ImageDraw.Draw(im)
    # piano quitado por ahora; para recuperarlo (curva a derechas, entra por abajo y sale por la derecha):
    # _piano(d, w * 0.98, h * 1.12, 600, 56, math.radians(180), math.radians(275), 18)
    # nombre en dos lineas con la barra de acento
    x, y, fs = 110, 196, 150
    ft = _font(fs, True)
    d.rectangle([x * K, (y + 30) * K, (x + 12) * K, (y + 2 * fs - 38) * K], fill=ACCENT)
    d.text(((x + 44) * K, y * K), "APEX", font=ft, fill=WHITE)
    d.text(((x + 44) * K, (y + fs - 14) * K), "DASH", font=ft, fill=ACCENT)
    return im.resize((w, h), Image.LANCZOS)


def png(w=1600, h=720):
    buf = io.BytesIO()
    portada(w, h).save(buf, "PNG", optimize=True)
    return buf.getvalue()


if __name__ == "__main__":
    portada().save("portada.png")
