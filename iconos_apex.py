# Dibuja los iconos propios de Apex Dash (PNG con transparencia).
import io, math
from PIL import Image, ImageDraw

S = 128          # tamaño final
K = 4            # sobremuestreo para suavizar bordes
OFF = "#3A424D"


def _canvas():
    return Image.new("RGBA", (S * K, S * K), (0, 0, 0, 0))


def _finish(im):
    return im.resize((S, S), Image.LANCZOS)


def headlight(color):
    im = _canvas(); d = ImageDraw.Draw(im); w = 9 * K
    # carcasa del faro (forma de D mirando a la izquierda)
    cx, cy, r = 84 * K, 64 * K, 30 * K
    d.chord([cx - r, cy - r, cx + r, cy + r], 90, 270, outline=None, fill=None)
    d.arc([cx - r, cy - r, cx + r, cy + r], -90, 90, fill=color, width=w)
    d.line([(cx, cy - r), (cx, cy + r)], fill=color, width=w)
    # rayos de luz de cruce (inclinados hacia abajo)
    for i in range(4):
        y = (40 + i * 16) * K
        d.line([(cx - 14 * K, y), (14 * K, y + 10 * K)], fill=color, width=w)
    return _finish(im)


def wiper(color):
    im = _canvas(); d = ImageDraw.Draw(im); w = 9 * K
    # parabrisas
    d.arc([10 * K, 18 * K, 118 * K, 150 * K], 200, 340, fill=color, width=w)
    d.line([(18 * K, 98 * K), (110 * K, 98 * K)], fill=color, width=w)
    # brazo del limpia desde el pivote
    px, py = 64 * K, 98 * K
    ang = math.radians(-125)
    ex, ey = px + 52 * K * math.cos(ang), py + 52 * K * math.sin(ang)
    d.line([(px, py), (ex, ey)], fill=color, width=w)
    d.ellipse([px - 8 * K, py - 8 * K, px + 8 * K, py + 8 * K], fill=color)
    # gotas
    for x, y in ((86, 50), (98, 70), (76, 72)):
        d.ellipse([(x - 5) * K, (y - 5) * K, (x + 5) * K, (y + 5) * K], fill=color)
    return _finish(im)


def engine(color):
    im = _canvas(); d = ImageDraw.Draw(im); w = 9 * K
    pts = [(30, 46), (46, 46), (46, 38), (70, 38), (70, 46), (86, 46), (94, 56),
           (104, 56), (104, 50), (114, 50), (114, 90), (104, 90), (104, 84), (94, 84),
           (86, 94), (40, 94), (30, 84), (30, 72), (16, 72), (16, 84), (12, 84),
           (12, 54), (16, 54), (16, 64), (30, 64)]
    pts = [(x * K, y * K) for x, y in pts]
    d.line(pts + [pts[0]], fill=color, width=w, joint="curve")
    # tapa superior
    d.line([(52 * K, 30 * K), (64 * K, 30 * K)], fill=color, width=w)
    d.line([(58 * K, 30 * K), (58 * K, 38 * K)], fill=color, width=w)
    return _finish(im)


def checkered(w=465, h=90, side=22.5):
    """Fondo a cuadros del cartel de bandera, al tamano real en pantalla."""
    im = Image.new("RGBA", (w * K, h * K), "#FFFFFF"); d = ImageDraw.Draw(im); c = side * K
    for row in range(round(h / side)):
        for col in range(int(w / side) + 1):
            if (row + col) % 2:
                d.rectangle([col * c, row * c, (col + 1) * c - 1, (row + 1) * c - 1], fill="#000000")
    return im.resize((w, h), Image.LANCZOS)


def wave_flag(cloth, pole, disc=None):
    """Bandera ondeando para las tarjetas del relative; con disc es la de averia (la "meatball")."""
    im = _canvas(); d = ImageDraw.Draw(im)
    d.rounded_rectangle([14 * K, 8 * K, 25 * K, 122 * K], radius=5 * K, fill=pole)
    xs = range(25, 117)
    onda = lambda x: 10 * math.sin((x - 25) / 91 * 2 * math.pi)
    d.polygon([(x * K, (22 + onda(x)) * K) for x in xs] +
              [(x * K, (84 + onda(x)) * K) for x in reversed(xs)], fill=cloth)
    if disc:
        d.ellipse([51 * K, 33 * K, 91 * K, 73 * K], fill=disc)
    return _finish(im)


def all_icons(colors):
    """Devuelve {nombre: bytes_png} para cada icono y estado."""
    out = {}
    specs = {
        "apex_luces_off": (headlight, OFF), "apex_luces_on": (headlight, colors["luces"]),
        "apex_limpia_off": (wiper, OFF), "apex_limpia_on": (wiper, colors["limpia"]),
        "apex_motor_off": (engine, OFF), "apex_motor_contacto": (engine, colors["contacto"]),
        "apex_motor_on": (engine, colors["motor"]),
    }
    for name, (fn, col) in specs.items():
        buf = io.BytesIO(); fn(col).save(buf, "PNG", optimize=True); out[name] = buf.getvalue()
    for name, args in (("apex_rel_black", ("#000000", "#000000")),
                       ("apex_rel_repair", ("#000000", "#000000", "#FF7A00")),
                       ("apex_rel_dq", ("#000000", "#FFFFFF"))):
        buf = io.BytesIO(); wave_flag(*args).save(buf, "PNG", optimize=True); out[name] = buf.getvalue()
    buf = io.BytesIO(); checkered().save(buf, "PNG", optimize=True); out["apex_bandera_cuadros"] = buf.getvalue()
    return out
