# Capturas de cada vista de los paneles de Carrera para el panel del plugin (plugin/ApexDashPlugin/Capturas).
# Parten de las capturas de docs/img y les pintan datos de ejemplo, para que se entienda que ensena cada una;
# el mapa lo dibuja SimHub en marcha, asi que aqui es un circuito inventado.
#   python capturas_apex.py
import math
import os

from PIL import Image, ImageDraw, ImageFont

AQUI = os.path.dirname(os.path.abspath(__file__))
SALIDA = os.path.join(AQUI, "plugin", "ApexDashPlugin", "Capturas")
PANEL, LABEL, WHITE = "#12161C", "#7C8794", "#FFFFFF"
ACCENT, GREEN, RED, PURPLE = "#00B8D4", "#00E676", "#FF1744", "#D500F9"
IZQUIERDA = (30, 118, 555, 553)     # panel izquierdo en una captura de 1600x720
DERECHA = (1045, 253, 1570, 553)    # panel derecho
FUENTES = (r"C:\Program Files (x86)\SimHub\DashFonts\Cousine-Bold.ttf", r"C:\Windows\Fonts\consolab.ttf",
           "DejaVuSansMono-Bold.ttf")


def fuente(size):
    for ruta in FUENTES:
        try:
            return ImageFont.truetype(ruta, size)
        except OSError:
            pass
    raise OSError("no hay fuente de ancho fijo")


def recorte(captura, zona, puntos=66):
    img = Image.open(os.path.join(AQUI, "docs", "img", captura + ".png")).convert("RGB").crop(zona)
    # fuera los puntos de pagina: dependen de cuantas vistas se elijan
    ImageDraw.Draw(img).rectangle((img.width - puntos, 10, img.width - 8, 28),
                                  fill=img.getpixel((img.width - 4, 18)))
    return img


def valor(d, cx, cy, texto, size, color=WHITE):
    """Cambia el '--' centrado en (cx, cy) por un dato de ejemplo."""
    d.rectangle((cx - 200, cy - size * 0.55, cx + 200, cy + size * 0.55), fill=PANEL)
    d.text((cx, cy), texto, font=fuente(size), fill=color, anchor="mm")


def gaps():
    ancho, alto = IZQUIERDA[2] - IZQUIERDA[0], IZQUIERDA[3] - IZQUIERDA[1]
    img = Image.new("RGB", (ancho, alto), "#000000")
    d = ImageDraw.Draw(img)
    tarjetas = [("GAP DELANTE", "0.8", "M. Fernandez", "GT3", "#FF9100", "A", "3.42", "#1C7ED6", WHITE),
                ("GAP DETRAS", "1.4", "Ana Ruiz", "GTP", "#B388FF", "C", "2.18", "#FCC419", "#000000")]
    h = (alto - 11) // 2
    for i, (lab, gap, nombre, clase, color, lic, sr, fondo, tinta) in enumerate(tarjetas):
        y = i * (h + 11)
        d.rounded_rectangle((0, y, ancho - 1, y + h), radius=8, fill=PANEL)
        d.text((ancho / 2, y + 24), lab, font=fuente(20), fill=LABEL, anchor="mm")
        d.rounded_rectangle((14, y + 8, 126, y + 32), radius=6, fill=color)
        d.text((70, y + 20), clase, font=fuente(15), fill="#000000", anchor="mm")
        d.text((ancho / 2, y + 98), gap, font=fuente(72), fill=WHITE, anchor="mm")
        d.text((14, y + h - 24), nombre, font=fuente(28), fill=WHITE, anchor="lm")
        x, ly = ancho - 113, y + h - 40
        d.rounded_rectangle((x, ly, x + 99, ly + 26), radius=4, fill="#2A323D")
        d.rounded_rectangle((x, ly, x + 32, ly + 26), radius=4, fill=fondo)
        d.text((x + 16, ly + 13), lic, font=fuente(21), fill=tinta, anchor="mm")
        d.text((x + 65, ly + 13), sr, font=fuente(19), fill=WHITE, anchor="mm")
    return img


def relative():
    return recorte("carrera-relative", IZQUIERDA)


def tiempos():
    img = recorte("carrera-tiempos", IZQUIERDA)
    d = ImageDraw.Draw(img)
    valor(d, 262, 84, "1:47.284", 56, GREEN)
    valor(d, 262, 233, "1:47.902", 56)
    valor(d, 262, 382, "1:47.516", 56, PURPLE)
    return img


def pedales():
    img = recorte("carrera", DERECHA, puntos=46)
    d = ImageDraw.Draw(img)
    d.rectangle((12, 40, img.width - 12, img.height - 10), fill=PANEL)
    x0, x1, y0, y1 = 14, img.width - 14, 46, img.height - 24
    d.line((x0, (y0 + y1) / 2, x1, (y0 + y1) / 2), fill="#2A2F36")

    def traza(puntos, color):   # puntos: (instante 0..1, pedal 0..1)
        d.line([(x0 + t * (x1 - x0), y1 - v * (y1 - y0)) for t, v in puntos], fill=color, width=4, joint="curve")

    traza([(0, 1), (.22, 1), (.25, 0), (.42, 0), (.55, .55), (.62, .5), (.74, 1), (.86, 1), (.89, 0), (1, 0)], GREEN)
    traza([(0, 0), (.23, 0), (.26, .95), (.31, .7), (.45, 0), (.87, 0), (.90, .8), (.95, .6), (1, .35)], RED)
    return img


def mapa():
    ancho, alto = DERECHA[2] - DERECHA[0], DERECHA[3] - DERECHA[1]
    img = Image.new("RGB", (ancho, alto), PANEL)
    d = ImageDraw.Draw(img)

    def punto_pista(t):
        a = 2 * math.pi * t
        r = 1 + 0.22 * math.sin(3 * a) + 0.10 * math.cos(2 * a)
        return ancho / 2 + 185 * r * math.cos(a), alto / 2 + 16 + 90 * r * math.sin(a)

    pista = [punto_pista(i / 240) for i in range(242)]
    k = 4   # el trazado se dibuja a 4x y se reduce, para que no salga dentado
    grande = Image.new("RGB", (ancho * k, alto * k), PANEL)
    g = ImageDraw.Draw(grande)
    for color, grosor in (("#2A313B", 22), ("#D5DCE4", 14)):
        g.line([(x * k, y * k) for x, y in pista], fill=color, width=grosor * k, joint="curve")
    img.paste(grande.resize((ancho, alto), Image.LANCZOS))
    d.text((14, 20), "MAPA", font=fuente(18), fill=LABEL, anchor="lm")
    for t, num, color, radio in ((.08, "4", "#FFD600", 13), (.31, "9", "#FFD600", 13), (.55, "2", "#2979FF", 13),
                                 (.80, "7", ACCENT, 17)):
        x, y = punto_pista(t)
        d.ellipse((x - radio, y - radio, x + radio, y + radio), fill=color,
                  outline=WHITE if color == ACCENT else "#000000", width=3)
        d.text((x, y), num, font=fuente(15), fill="#000000", anchor="mm")
    return img


def celdas(filas, alto_fila):
    """Vista de celdas (titulo, valor, color de fondo) repartidas en filas."""
    ancho, alto = IZQUIERDA[2] - IZQUIERDA[0], IZQUIERDA[3] - IZQUIERDA[1]
    img = Image.new("RGB", (ancho, alto), "#000000")
    d = ImageDraw.Draw(img)
    y = 0
    for fila, h in zip(filas, alto_fila):
        w = (ancho - 11 * (len(fila) - 1)) / len(fila)
        for i, (lab, txt, fondo) in enumerate(fila):
            x = i * (w + 11)
            d.rounded_rectangle((x, y, x + w - 1, y + h), radius=8, fill=fondo)
            d.text((x + w / 2, y + 24), lab, font=fuente(20), fill=LABEL if fondo == PANEL else WHITE, anchor="mm")
            d.text((x + w / 2, y + h / 2 + 14), txt, font=fuente(36 if len(txt) > 5 else 52), fill=WHITE, anchor="mm")
        y += h + 11
    return img


def clasificacion():
    return celdas([[("POSICION", "P4", PANEL)],
                   [("POLE", "1:47.102", PANEL), ("A LA POLE", "+0.182", PANEL)],
                   [("HUECO DELANTE", "4.2", PANEL), ("HUECO DETRAS", "6.8", PANEL)]], (140, 130, 143))


def neumaticos():
    ok, alto = "#1E9E4A", "#B98A00"
    return celdas([[("DI  27.1", "84", ok), ("DD  27.3", "97", alto)],
                   [("TI  26.8", "82", ok), ("TD  26.9", "88", ok)],
                   [("ULT. CONSUMO", "2.84", PANEL), ("PISTA", "31.5°", PANEL)]], (140, 130, 143))


def curvas():
    img = celdas([[("", "", PANEL)]], (IZQUIERDA[3] - IZQUIERDA[1],))
    d = ImageDraw.Draw(img)
    d.text((18, 24), "DONDE PIERDES", font=fuente(22), fill=ACCENT, anchor="lm")
    filas = [("C4", "+0.21", "Frenas 14 m antes"), ("C9", "+0.14", "Paso por curva -5 km/h"),
             ("C1", "+0.08", "Aceleras 18 m tarde"), ("C7", "+0.02", "OK")]
    for i, (curva, perdida, consejo) in enumerate(filas):
        y = 52 + i * 94
        d.rounded_rectangle((10, y, img.width - 11, y + 86), radius=6, fill="#0B0E13")
        d.text((24, y + 26), curva, font=fuente(36), fill=ACCENT, anchor="lm")
        d.text((img.width - 24, y + 26), perdida, font=fuente(38), fill=RED, anchor="rm")
        d.text((24, y + 64), consejo, font=fuente(24), fill=LABEL, anchor="lm")
    return img


if __name__ == "__main__":
    os.makedirs(SALIDA, exist_ok=True)
    for vista in (gaps, relative, tiempos, pedales, mapa, clasificacion, neumaticos, curvas):
        vista().save(os.path.join(SALIDA, vista.__name__ + ".png"), optimize=True)
    print("OK:", SALIDA)
