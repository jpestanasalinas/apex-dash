# Pantalla de espera (la unica que SimHub muestra sin juego), diseno "estela": haces de velocidad y, con
# dorsal puesto en el panel del plugin, el numero dejando ecos de su contorno. Sin plugin o sin nombre ni
# dorsal, un reloj. Un toque abre Carrera. Las imagenes son blancas y SimHub las tine con el color de tema.
import io
import os
import random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from generar_apex_dash import H, HAY_PLUGIN, LABEL, OUT_W, SX, W, WHITE, base, goto_button, js, show_if, text
from tema_apex import color_js

FUENTE = "Eurostar"          # Eurostar Black Extended de DashFonts, con el nombre que entiende SimHub
NOMBRE = "String($prop('ApexDashPlugin.Nombre') || '').toUpperCase()"
DORSAL = "String($prop('ApexDashPlugin.Dorsal') || '')"
HAY_PILOTO = f"const piloto = ({NOMBRE} + {DORSAL}) !== '';"
# la primera palabra arriba y el resto, en grande, debajo; con una sola palabra, solo la de abajo
PARTES = (f"const p = {NOMBRE}.split(' '); const arriba = p.length > 1 ? p[0] : '';"
          " const abajo = p.length > 1 ? p.slice(1).join(' ') : p[0];")
# (tamano de letra, desde y hasta cuantas letras): la fuente es muy ancha
TAMANOS = ((82, 0, 7), (64, 8, 9), (52, 10, 12), (38, 13, 17), (28, 18, 99))

# --- dorsal: un juego de imagenes por cifra, en pixeles reales
CUERPO = 420              # tamano de letra con una o dos cifras
MARGEN = 50               # aire alrededor de la cifra para la sombra y el contorno
ALTO = 460
CENTRO_X, CENTRO_Y = 1170, 350
ESCALA_3 = 0.72           # con tres cifras se encoge
ECOS, PASO_ECO = 4, 62


def _fuente():
    ruta = os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "SimHub", "DashFonts",
                        "SuiGenerisBoldItalicLight.ttf")
    try:
        return ImageFont.truetype(ruta, CUERPO)
    except OSError:
        import portada_apex
        return portada_apex._font(CUERPO // 2, True)


def _avances():
    f = _fuente()
    return [round(f.getlength(str(n))) for n in range(10)]


def _png(alfa):
    """PNG blanco con esa transparencia."""
    im = Image.new("RGBA", alfa.size, (255, 255, 255, 0))
    im.putalpha(alfa)
    buf = io.BytesIO()
    im.save(buf, "PNG", optimize=True)
    return buf.getvalue()


def _cifras():
    f, out = _fuente(), {}
    for n, avance in enumerate(_avances()):
        m = Image.new("L", (avance + 2 * MARGEN, ALTO))
        ImageDraw.Draw(m).text((MARGEN, ALTO // 2), str(n), font=f, fill=255, anchor="lm")
        out[f"apex_num_{n}"] = _png(m)
        # degradado hacia abajo, que se tine con el tema encima de la cifra blanca
        arriba, abajo = m.getbbox()[1], m.getbbox()[3]
        grad = Image.new("L", (1, ALTO))
        for y in range(ALTO):
            grad.putpixel((0, y), int(255 * min(1, max(0, (y - arriba) / (abajo - arriba) - 0.3) / 0.7)))
        out[f"apex_num_{n}_tinte"] = _png(ImageChops.multiply(m, grad.resize(m.size)))
        gordo = m.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: 255 if v > 12 else 0)
        out[f"apex_num_{n}_eco"] = _png(ImageChops.subtract(gordo.filter(ImageFilter.GaussianBlur(0.8)), m))
        sombra = ImageChops.offset(m, 18, 20).filter(ImageFilter.GaussianBlur(14))
        negra = Image.new("RGBA", m.size, (0, 0, 0, 0))
        negra.putalpha(sombra)
        buf = io.BytesIO()
        negra.save(buf, "PNG", optimize=True)
        out[f"apex_num_{n}_sombra"] = buf.getvalue()
    return out


def imagenes():
    """{nombre de imagen: PNG} de la pantalla de espera."""
    # brillo redondo (se estira al tamano del elemento)
    radial = Image.radial_gradient("L")
    borde = radial.getpixel((0, 128))
    brillo = radial.point(lambda v: int(max(0, 1 - v / borde) ** 1.6 * 255))
    # haz de velocidad: cabeza a la izquierda y cola que se desvanece
    haz = Image.new("L", (256, 24))
    d = ImageDraw.Draw(haz)
    for x in range(256):
        d.line([(x, 10), (x, 13)], fill=int(255 * (1 - x / 255) * min(1, x / 6)))
    haz = ImageChops.lighter(haz, haz.filter(ImageFilter.GaussianBlur(4)).point(lambda v: min(255, v * 2)))
    return {"apex_brillo": _png(brillo), "apex_haz": _png(haz), **_cifras()}


# ---------- elementos ----------
def _enlazar(it, **formulas):
    for clave, cuerpo in formulas.items():
        it.setdefault("Bindings", {})[clave] = js(cuerpo)
    return it


def _imagen(name, img, l, t, w, h, tinte=True, opacidad=100, **formulas):
    """Imagen en pixeles reales a lo ancho (l, w), estirada a su tamano."""
    it = base("ImageItem", name, 0, t, 0, h)
    it.update({"Left": float(l), "Width": float(w), "Image": img, "AutoSize": False, "Opacity": float(opacidad)})
    if tinte:
        it.update({"UseFillColor": True, "FillMode": 0, "FillColor": "#FF00B8D4"})
        formulas["FillColor"] = f"return {color_js()};"
    return _enlazar(it, **formulas)


def _texto(name, l, t, w, h, size, cond, static="", body=None, **kw):
    it = text(name, l, t, w, h, size, static=static, **kw)
    it.update({"Font": FUENTE, "FontWeight": "Black"})
    if body:
        _enlazar(it, Text=body)
    return _enlazar(it, Visible=cond) if cond else it


def _fondo():
    it = [_imagen("Espera brillo", "apex_brillo", 390, -110, 1480, 940, opacidad=38),
          _imagen("Espera suelo", "apex_brillo", -200, 430, 2000, 620, opacidad=22,
                  Opacity="return 16 + 10 * Math.sin(Date.now() / 900);")]
    azar = random.Random(9)
    for i in range(20):
        y, largo, grueso = azar.uniform(20, 680), azar.randint(260, 640), azar.choice((14, 20, 24, 30))
        fase, periodo = azar.random(), azar.uniform(1800, 5200)
        recorrido = OUT_W + largo + 200
        it.append(_imagen(f"Espera haz {i}", "apex_haz", OUT_W, y, largo, grueso, opacidad=azar.randint(25, 80),
                          Left=f"return {OUT_W + 100} - ((Date.now() / {periodo:.0f} + {fase:.3f}) % 1) * {recorrido};"))
    return it


def _dorsal():
    avances = _avances()
    it = []
    for cifras, escala, desde in ((2, 1.0, 1), (3, ESCALA_3, 3)):
        visibles = f"const s = {DORSAL}; if (s.length < {desde} || s.length > {cifras}) return false;"
        capas = {"sombra": [], "eco": [], "": [], "tinte": []}
        for i in range(cifras):
            # posicion de la cifra i: el numero entero queda centrado en CENTRO_X
            sitio = (f"const s = {DORSAL}; const a = {avances}; let ancho = 0, antes = 0;"
                     f" for (let k = 0; k < s.length; k++) {{ const v = a[+s[k]] * {escala};"
                     f" ancho += v; if (k < {i}) antes += v; }}"
                     f" const x = {CENTRO_X} - ancho / 2 + antes - {MARGEN * escala};")
            ancho = (max(avances) + 2 * MARGEN) * escala
            hay = visibles + f" return s.length > {i};"
            for capa, lista in capas.items():
                sufijo = f"_{capa}" if capa else ""
                imagen = f"const s0 = {DORSAL}; return 'apex_num_' + (s0[{i}] || '0') + '{sufijo}';"
                ancho_img = f"const s1 = {DORSAL}; return ({avances}[+(s1[{i}] || '0')] + {2 * MARGEN}) * {escala};"
                for eco in range(ECOS, 0, -1) if capa == "eco" else (0,):
                    extra = {"Left": sitio + " return x;"}
                    if capa == "eco":
                        u = f"const u = {eco - 1} + (Date.now() / 900) % 1;"
                        extra = {"Left": sitio + f" {u} return x - u * {PASO_ECO};",
                                 "Opacity": f"{u} return Math.max(0, 1 - u / {ECOS}) * 90;"}
                    lista.append(_imagen(f"Dorsal {cifras}.{i} {capa}{eco}", f"apex_num_0{sufijo}", CENTRO_X,
                                         CENTRO_Y - ALTO * escala / 2, ancho, ALTO * escala,
                                         tinte=capa in ("eco", "tinte"), Visible=hay, Image=imagen,
                                         Width=ancho_img, **extra))
        for lista in capas.values():
            it += lista
    return it


def _hora(name, l, t, w, h, size, cond, align):
    return _texto(name, l, t, w, h, size, cond, align=align,
                  body="const d = new Date(); return ('0' + d.getHours()).slice(-2) + ':' +"
                       " ('0' + d.getMinutes()).slice(-2);")


def _logo(name, l, t, size, cond):
    logo = _texto(name, l, t, 420, size * 1.5, size, cond, static="APEX DASH", align=0)
    return _enlazar(logo, TextColor=f"return {color_js()};")


def _piloto():
    si = HAY_PILOTO + " return piloto;"
    it = [_logo("Espera logo", 64, 48, 30, si)]
    for size, desde, hasta in ((46, 0, 10), (28, 11, 99)):
        arriba = _texto(f"Espera nombre {size}", 62, 222, 470, 70, size, HAY_PILOTO +
                        f" {PARTES} return piloto && arriba.length >= {desde} && arriba.length <= {hasta};",
                        align=0, body=PARTES + " return arriba;")
        it.append(_enlazar(arriba, TextColor=f"return {color_js()};"))
    for size, desde, hasta in TAMANOS:
        it.append(_texto(f"Espera apellido {size}", 58, 292, 480, 120, size, HAY_PILOTO +
                         f" {PARTES} return piloto && abajo.length >= {desde} && abajo.length <= {hasta};",
                         align=0, body=PARTES + " return abajo;"))
    raya = base("RectangleItem", "Espera raya", 62, 434, 200, 12, bg="#FF00B8D4")
    raya["IsRectangleItem"] = True
    it.append(_enlazar(raya, Visible=si, BackgroundColor=f"return {color_js()};",
                       Width=f"return {200 * SX} + {50 * SX} * Math.sin(Date.now() / 700);"))
    it.append(_texto("Espera estado", 64, 492, 460, 36, 22, si, static="ESPERANDO SESIÓN", color=LABEL, align=0))
    it.append(_hora("Espera hora", 64, 560, 320, 70, 50, si, 0))
    # con nombre pero sin dorsal, el logo ocupa su sitio
    sin_dorsal = HAY_PILOTO + f" return piloto && {DORSAL} === '';"
    for i, palabra in enumerate(("APEX", "DASH")):
        it.append(_texto(f"Espera grande {palabra}", 640, 170 + i * 180, 600, 190, 130, sin_dorsal, static=palabra))
    return it


def _reloj():
    no = HAY_PILOTO + " return !piloto;"
    logo = _logo("Reloj logo", (W - 420) / 2, 56, 36, no)
    logo["HorizontalAlignment"] = 1
    estado = _texto("Reloj estado", 0, 596, W, 40, 24, no, static="ESPERANDO SIMULADOR")
    return [logo,
            _hora("Reloj hora", 0, 180, W, 300, 220, no, 1),
            _texto("Reloj fecha", 0, 486, W, 50, 28, no, color=LABEL,
                   body="const d = new Date();"
                        " const s = ['DOMINGO', 'LUNES', 'MARTES', 'MIÉRCOLES', 'JUEVES', 'VIERNES', 'SÁBADO'];"
                        " const m = ['ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO', 'JULIO', 'AGOSTO',"
                        " 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE'];"
                        " return s[d.getDay()] + ' ' + d.getDate() + ' ' + m[d.getMonth()];"),
            _enlazar(estado, TextColor=f"return {color_js()};")]


def items(fija_sid, plugin_sid):
    """Un toque abre Carrera: la del plugin si esta instalado y la fija si no."""
    botones = []
    for nombre, sid, cond in (("Espera abrir", fija_sid, f"!({HAY_PLUGIN})"),
                              ("Espera abrir con plugin", plugin_sid, HAY_PLUGIN)):
        botones += show_if([goto_button(nombre, 0, 0, W, H, sid)], cond)
    return _fondo() + _dorsal() + _piloto() + _reloj() + botones
