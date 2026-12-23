# Genera "Apex Dash", un dashboard propio para SimHub (1280x720, horizontal)
# 4 pantallas: Carrera, Neumaticos, Estrategia, Relativos.
import json, uuid, os, sys, zipfile

NAME = "Apex Dash"
W, H = 1280, 720          # coordenadas de diseno
OUT_W = 1600              # ancho real: Redmi Note 11 Pro (2400x1080, 20:9) -> 1600x720
SX = OUT_W / W            # todo se estira en horizontal; alturas y tamanos de letra no cambian
FONT = "Cousine"

# Paleta propia
BG = "#FF000000"
PANEL = "#FF12161C"
LABEL = "#FF7C8794"
WHITE = "#FFFFFFFF"
ACCENT = "#FF00B8D4"
GREEN = "#FF00E676"
RED = "#FFFF1744"
YELLOW = "#FFFFD600"

G = "DataCorePlugin.GameData."
C = "DataCorePlugin.Computed."
P = "PersistantTrackerPlugin."


def gid():
    return str(uuid.uuid4())


def f(expr):
    return {"Formula": {"Expression": expr}, "Mode": 2}


def base(typ, name, l, t, w, h, bg="#00FFFFFF", radius=0, visible=None, opacity=None, bindings=None):
    it = {
        "$type": f"SimHub.Plugins.OutputPlugins.GraphicalDash.Models.{typ}, SimHub.Plugins",
        "BackgroundColor": bg,
        "BorderStyle": ({"RadiusTopLeft": radius, "RadiusTopRight": radius,
                         "RadiusBottomLeft": radius, "RadiusBottomRight": radius} if radius else {}),
        "Height": float(h), "Left": float(l) * SX, "Top": float(t), "Width": float(w) * SX,
        "Visible": True, "Id": gid(), "Name": name,
    }
    b = dict(bindings or {})
    if visible:
        b["Visible"] = f(visible)
    if opacity:
        b["Opacity"] = f(opacity)
    if b:
        it["Bindings"] = b
    return it


def rect(name, l, t, w, h, bg=PANEL, radius=8, bg_expr=None, **kw):
    it = base("RectangleItem", name, l, t, w, h, bg=bg, radius=radius, **kw)
    it["IsRectangleItem"] = True
    if bg_expr:
        it.setdefault("Bindings", {})["BackgroundColor"] = f(bg_expr)
    return it


def text(name, l, t, w, h, size, static="", expr=None, color=WHITE, color_expr=None,
         align=1, bold=False, bg="#00FFFFFF", bg_expr=None, behavior=None, **kw):
    b = {}
    if expr:
        b["Text"] = f(expr)
    if color_expr:
        b["TextColor"] = f(color_expr)
    if bg_expr:
        b["BackgroundColor"] = f(bg_expr)
    it = base("TextItem", name, l, t, w, h, bg=bg, bindings=b, **kw)
    it.update({
        "IsTextItem": True, "Font": FONT, "FontWeight": "Bold" if bold else "Normal",
        "FontStyle": "Normal", "FontSize": float(size), "Text": static, "TextColor": color,
        "HorizontalAlignment": align, "VerticalAlignment": 1, "TextPadding": {},
    })
    if behavior:
        it["Behavior"] = behavior
    return it


def label(name, l, t, w, txt, align=1):
    return text(name, l, t, w, 30, 20, static=txt, color=LABEL, align=align)


def laptime_behavior(kind):
    return {
        "$type": f"SimHub.Plugins.OutputPlugins.GraphicalDash.Behaviors.TimespanText.Imp.{kind}, SimHub.Plugins",
        "Settings": {"AlwaysAppendSign": False, "SecondsDecimals": 3, "ForceMinutes": True,
                     "TimeFormat": 1, "AllowSecondsDecimals": True, "IsSectorBehavior": False},
    }


# ---------- formulas comunes ----------
RPM_PCT = f"isnull([{G}CarSettings_CurrentDisplayedRPMPercent],0)"
REDLINE = f"isnull([{G}CarSettings_RPMRedLineReached],0) = 1"
DELTA = f"isnull([{P}SessionBestLiveDeltaSeconds],0)"
LAST_S = f"timespantoseconds(isnull([{G}LastLapTime],'00:00:00'))"
LAPS_LEFT_RACE = (f"if(isnull([{G}TotalLaps],0) > 0, [{G}TotalLaps] - isnull([{G}CompletedLaps],0), "
                  f"if({LAST_S} > 0, timespantoseconds(isnull([{G}SessionTimeLeft],'00:00:00')) / {LAST_S} + 1, 0))")
LPL = f"isnull([{C}Fuel_LitersPerLap],0)"
FUEL = f"isnull([{G}Fuel],0)"
FUEL_NEEDED = f"({LAPS_LEFT_RACE} + 1) * {LPL} - {FUEL}"  # +1 vuelta de margen


# banderas por prioridad: (propiedad Flag_*, color del cartel)
FLAGS = [("Checkered", "#FFBDBDBD"), ("Black", "#FF000000"), ("Yellow", YELLOW),
         ("Blue", "#FF2979FF"), ("White", "#FFE0E0E0"), ("Green", GREEN)]


def flag_expr(values, default):
    """Valor de la bandera activa con mas prioridad, o default si no hay ninguna."""
    e = f"'{default}'"
    for (prop, _), v in zip(reversed(FLAGS), reversed(values)):
        e = f"if(isnull([{G}Flag_{prop}],0) = 1, '{v}', {e})"
    return e


def flag_overlay():
    """Cartel parpadeante con la bandera activa, como el del pit limiter. Con el limitador puesto baja
    justo debajo para no taparlo (son dos copias: cada una visible en un caso). La negra lleva un borde
    blanco para que se distinga del fondo y la de cuadros es una imagen."""
    shown = f"{flag_expr([1] * len(FLAGS), 0)} = '1'"
    checkered = f"isnull([{G}Flag_Checkered],0) = 1"
    black = f"isnull([{G}Flag_Black],0) = 1 and isnull([{G}Flag_Checkered],0) <> 1"
    limiter = f"isnull([{G}PitLimiterOn],0)"
    blink = "if(blink('apexflag', 400, true), 100, 55)"
    it = []
    for name, t, cond in (("Bandera", 194, f"{limiter} <> 1"), ("Bandera en pit", 290, f"{limiter} = 1")):
        it.append(rect(name + " borde", 449, t - 6, 382, 102, bg=WHITE, radius=0,
                       visible=f"{black} and {cond}", opacity=blink))
        it.append(rect(name, 454, t, 372, 90, radius=0, bg_expr=flag_expr([c for _, c in FLAGS], "#00000000"),
                       visible=f"{shown} and not ({checkered}) and {cond}", opacity=blink))
        squares = image(name + " cuadros", "apex_bandera_cuadros", 454, t, 372, 90,
                        visible=f"{checkered} and {cond}")
        # image() no estira (es para iconos): aqui ocupa todo el cartel
        squares.update({"Left": 454 * SX, "Width": 372 * SX})
        squares["Bindings"]["Opacity"] = f(blink)
        it.append(squares)
    return it


def shift_lights(top=14, h=34):
    items, n, w, gap = [], 15, 70, 12
    left0 = (W - (n * w + (n - 1) * gap)) // 2
    for i in range(n):
        th = 70 + i * 2  # 70% .. 98%
        col = GREEN if i < 5 else (YELLOW if i < 10 else RED)
        items.append(rect(f"Shift {i+1}", left0 + i * (w + gap), top, w, h, bg=col, radius=6,
                          bg_expr=f"if({REDLINE}, '#FFD500F9', '{col}')",
                          opacity=f"if({RPM_PCT} >= {th} or {REDLINE}, 100, 12)"))
    return items


def pit_limiter_overlay():
    return [text("Pit limiter", 454, 194, 372, 90, 48, static="PIT LIMITER", bold=True,
                 color=WHITE, bg="#FF1565C0", visible=f"isnull([{G}PitLimiterOn],0) = 1",
                 opacity=f"if(blink('apexlim', 400, true), 100, 55)")]


def cell(name, l, t, w, h, lab, expr, size=46, color_expr=None, bg_expr=None, label_color_expr=None):
    lb = label(name + " lbl", l, t + 6, w, lab)
    if label_color_expr:
        lb.setdefault("Bindings", {})["TextColor"] = f(label_color_expr)
    return [rect(name + " bg", l, t, w, h, bg_expr=bg_expr), lb,
            text(name, l, t + 34, w, h - 40, size, expr=expr, bold=True, color_expr=color_expr)]


def screen(name, items, idx, sid=None, ingame=True, idle=False):
    # en reposo (sin juego) SimHub solo muestra pantallas "Idle": solo lo es la de espera (idle=True)
    return {"InGameScreen": ingame, "IdleScreen": idle, "PitScreen": False,
            "ScreenId": sid or gid(), "IsForegroundLayer": False, "IsBackgroundLayer": False,
            "BackgroundColor": BG, "Items": items, "Id": gid(), "Name": name}


def title(txt):
    return text("Titulo", 24, 60, 400, 40, 26, static=txt, color=ACCENT, align=0, bold=True)


def chart(name, l, t, w, h, expr, color, points=200, thickness=3):
    it = base("ChartItem", name, l, t, w, h, bindings={"CurrentValue": f(expr)})
    it.update({"ChartSuspended": False, "ChartEnabled": True, "CurrentValue": 0.0,
               "Minimum": -1.0, "UseMinimum": True, "Maximum": 101.0, "UseMaximum": True,
               "LineColor": color, "LineTickness": thickness, "PointsCount": float(points),
               "RenderingSkip": 0, "MinimumRefreshIntervalMS": 0.0})
    return it


def pedal_traces(l, t, w, h):
    """Grafica en el tiempo de acelerador (verde) y freno (rojo)."""
    it = [rect("Pedales bg", l, t, w, h)]
    it.append(text("Pedales lbl acel", l + 12, t + 6, w / 2 - 12, 26, 18, static="ACELERADOR",
                   color=GREEN, align=0))
    it.append(text("Pedales lbl freno", l + w / 2, t + 6, w / 2 - 44, 26, 18, static="FRENO",
                   color=RED, align=2))
    gt, gh = t + 34, h - 44
    for frac in (0.5,):  # linea guia al 50 %
        it.append(rect("Pedales guia", l + 10, gt + gh * (1 - frac), w - 20, 1, bg="#FF2A2F36", radius=0))
    it.append(chart("Traza acelerador", l + 10, gt, w - 20, gh,
                    f"isnull([{G}Throttle],0)", GREEN))
    it.append(chart("Traza freno", l + 10, gt, w - 20, gh,
                    f"isnull([{G}Brake],0)", RED))
    return it


def map_dot(size, border, color, border_color, font_size):
    """Punto de un coche en el mapa: diametro, borde y dorsal de posicion."""
    return {"LabelFont": FONT, "LabelFontSize": float(font_size), "LabelColor": "#FF000000",
            "DotColor": color, "DotRadius": float(size), "DotBorderThickness": float(border),
            "DotBordercolor": border_color}


def track_map(l, t, w, h):
    """Mapa del circuito entero con la posicion de todos los coches (lo genera SimHub)."""
    m = base("GeneratedStaticMapItem", "Mapa", l + 8, t + 34, w - 16, h - 40)
    m.update({
        # asfalto claro con borde oscuro; los sectores alternan dos tonos
        "TrackColor": "#FFD5DCE4", "AlternateTrackSectorColor": "#FF77828F", "TrackWidth": 20.0,
        "TrackBorderColor": "#FF2A313B", "TrackBorderWidth": 5.0, "MapShadow": True,
        "StartLine": {"Enabled": True, "Color": RED, "Width": 10.0, "Height": 52.0},
        # rivales con el color de su clase; el jugador mas grande, en cian y con aro blanco
        "OverrideColorsWithCarClassColors": True, "DisableAutomaticPlayerClassStyle": True,
        "OpponentStyle": map_dot(22, 2, WHITE, "#FF000000", 13),
        "PlayerStyle": map_dot(30, 4, ACCENT, WHITE, 16),
    })
    name = text("Mapa lbl", l + 14, t + 6, w - 80, 28, 18, color=LABEL, align=0, bold=True,
                expr=f"isnull([{G}TrackName],'MAPA')")
    return [rect("Mapa bg", l, t, w, h), name, m]


# vistas del panel inferior derecho de Carrera (se alternan tocando)
RIGHT_VIEWS = [("pedales", pedal_traces), ("mapa", track_map)]


def triple_block(name, l, t, w, h, items, size=30):
    """Panel unico con varios indicadores separados por lineas verticales.
    items: (etiqueta, ancho, expresion, color_expr|None)"""
    it = [rect(name + " bg", l, t, w, h)]
    x = l
    for i, (lab, iw, expr, col) in enumerate(items):
        if i:
            it.append(rect(f"{name} sep {i}", x, t + 12, 1, h - 24, bg="#FF2A2F36", radius=0))
        it.append(label(f"{name} {lab} lbl", x, t + 8, iw, lab))
        it.append(text(f"{name} {lab}", x, t + 38, iw, h - 50, size, bold=True, expr=expr, color_expr=col))
        x += iw
    return it


ICON_COLORS = {"luces": "#00E676", "limpia": "#00B8D4", "contacto": "#FFB300", "motor": "#00E676"}


def image(name, img, l, t, w, h, visible=None):
    it = base("ImageItem", name, l, t, w, h, visible=visible)
    # los iconos no se deforman: mismo tamano, centrados en su sitio estirado
    it.update({"Image": img, "AutoSize": False, "Width": float(w), "Left": (l + w / 2) * SX - w / 2})
    return it


# cada formula guarda su copia ya analizada de apxrel en root: hay un elemento por marca y fila
JS_REL = ("const s = String($prop('variable.apxrel') || ''); if (!root.c || root.c.k !== s)"
          " root.c = {k: s, d: s ? JSON.parse(s) : null};")


def brand_logo(name, l, t, w, h, brand_js):
    """Logo (silueta blanca) de la marca del coche. `brand_js` es el cuerpo JS que devuelve la marca
    ('' si no se conoce). l y t en diseno; w en pixeles reales y h en unidades de diseno."""
    import logos_apex
    it = []
    for brand in logos_apex.brands():
        im = image(f"{name} {brand}", logos_apex.image_name(brand), l, t, w, h)
        im.update({"Left": l * SX, "Width": float(w)})
        im["Bindings"] = {"Visible": js(f"return (function(){{ {brand_js} }})() === '{brand}';")}
        it.append(im)
    return it


def status_block(l, t, w, h):
    """Mismo formato que los bloques triples, pero con iconos que cambian de color."""
    it = [rect("Estado bg", l, t, w, h)]
    lights = f"(isnull([{G}HeadlightsActive],0) = 1 or isnull([{G}HeadlightFlashActive],0) = 1)"
    wipers = f"(isnull([{G}WipersActive],0) = 1 or isnull([{G}WiperLevel],0) > 0)"
    running = f"isnull([{G}EngineStarted],0) = 1"
    ignition = f"isnull([{G}EngineIgnitionOn],0) = 1"
    cells = [
        ("LUCES", [("apex_luces_on", lights), ("apex_luces_off", f"not {lights}")]),
        ("LIMPIA", [("apex_limpia_on", wipers), ("apex_limpia_off", f"not {wipers}")]),
        ("MOTOR", [("apex_motor_on", running),
                   ("apex_motor_contacto", f"not {running} and {ignition}"),
                   ("apex_motor_off", f"not {running} and not {ignition}")]),
    ]
    iw, sz = w / 3, 80
    for i, (lab, states) in enumerate(cells):
        x = l + i * iw
        if i:
            it.append(rect(f"Estado sep {i}", x, t + 12, 1, h - 24, bg="#FF2A2F36", radius=0))
        for img, cond in states:
            it.append(image(f"Icono {img}", img, x + (iw - sz) / 2, t + (h - sz) / 2, sz, sz, visible=cond))
    return it


def js(expr):
    return {"Formula": {"JSExt": 0, "Interpreter": 1, "Expression": expr}, "Mode": 2}


def goto_button(name, l, t, w, h, target_sid):
    """Zona tactil transparente que salta a otra pantalla."""
    it = base("ButtonItem", name, l, t, w, h)
    it.update({"AutoSize": False, "SimulatedKey": 0,
               "SimulatedKeyV2": {"KeyCode": 0, "Win": False, "Ctrl": False, "Alt": False, "Shift": False},
               "SimulateKey": False, "TriggerAction": "None", "TriggerSimHubInputName": "",
               "TriggerControlMapperRoleName": "", "IsEnabled": True, "DisabledOpacity": 100,
               "PressedOpacity": 100, "Childrens": [],
               "Behavior": {"$type": "SimHub.Plugins.OutputPlugins.GraphicalDash.Behaviors.Buttons.GotoScreenBehavior, SimHub.Plugins",
                            "Settings": {"ScreenId": target_sid, "DisableButtonIfCurrentScreen": False,
                                         "ClearNavigationHistory": True}}})
    return it


# colores de clase: cada clase recibe siempre el mismo color de esta paleta
CLASS_PALETTE = ["#FFFFD600", "#FF2979FF", "#FFFF4081", "#FF00E676", "#FFFF9100", "#FFB388FF", "#FF18FFFF"]


def class_color_js(prop):
    pal = ",".join(f"'{c}'" for c in CLASS_PALETTE)
    return (f"const c = $prop('{prop}'); if (c === null || c === undefined || c === '') return '#00000000';"
            f" const s = String(c); let h = 0; for (let i = 0; i < s.length; i++) h = (h * 31 + s.charCodeAt(i)) % 9973;"
            f" const p = [{pal}]; return p[h % p.length];")


LAPPED = "#FF4C9BFF"    # relative: doblados (una vuelta o mas por detras)
LAPPING = "#FFFFA02E"   # relative: te van a doblar (una vuelta o mas por delante)


def lap_color_js(slot, ahead):
    """Color de un coche del relative segun la vuelta de carrera respecto al jugador.
    Su posicion en pista se estima con mi % de vuelta y su gap en segundos; asi la diferencia
    de _CurrentLap se corrige cuando la linea de meta queda entre los dos."""
    s_ = P + slot
    return (f"function n(v){{ if (v === null || v === undefined) return null; const s = String(v);"
            f" const m = s.match(/(\\d+):(\\d+):(\\d+(?:\\.\\d+)?)/);"
            f" const x = m ? (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]) : parseFloat(s); return isNaN(x) ? null : x; }}"
            f" const ol = n($prop('{s_}_CurrentLap')), ml = n($prop('{G}CurrentLap'));"
            f" if (!$prop('{s_}_Name') || ol === null || ml === null) return '{WHITE}';"
            f" const pct = n($prop('{G}TrackPositionPercent')) || 0;"
            f" let lt = n($prop('{P}EstimatedLapTime')); if (!(lt > 0)) lt = n($prop('{G}BestLapTime'));"
            f" if (!(lt > 0)) lt = n($prop('{s_}_LastLapTime'));"
            f" const fr = lt > 0 ? Math.min(0.5, Math.abs(n($prop('{s_}_Gap')) || 0) / lt) : 0;"
            f" let op = pct {'+' if ahead else '-'} fr; op -= Math.floor(op);"
            f" const d = Math.round(ol + op - ml - pct);"
            f" return d < 0 ? '{LAPPED}' : (d > 0 ? '{LAPPING}' : '{WHITE}');")


def live_pos_js(slot):
    """Posicion en vivo de un coche del relative (slot None = el jugador).
    La oficial del juego (en iRacing) solo cambia al cruzar meta; en carrera se cuenta cuantos
    coches llevan mas distancia (vuelta + fraccion). Fuera de carrera o sin datos, la oficial.
    En multiclase (mas de una clase en pista) la posicion es la de su clase."""
    if slot is None:
        off = f"$prop('{G}Position')"
        find = "const me = getplayerleaderboardposition();"
    else:
        s_ = P + slot
        off = f"$prop('{s_}_Position')"
        find = (f"const nm = String($prop('{s_}_Name') || ''); if (!nm) return '';"
                f" const num = String($prop('{s_}_CarNumber') || ''); let me = -1;"
                f" for (let p = 1; p <= tot + 1; p++) {{ if (driveravailable(p) && String(drivername(p) || '') === nm"
                f" && String(drivercarnumber(p) || '') === num) {{ me = p; break; }} }}")
    return (f"const tot = parseInt($prop('{G}OpponentsCount')) || 0;"
            f" const cls = p => String((typeof drivercarclass === 'function' ? drivercarclass(p) : '') || drivercarclasscolor(p) || '');"
            f" {find}"
            f" const mc = me > 0 ? cls(me) : ''; let multi = false;"
            f" for (let p = 1; p <= tot + 1 && me > 0; p++) {{ if (driveravailable(p) && cls(p) !== mc) {{ multi = true; break; }} }}"
            f" function fb(){{ const c = multi ? parseInt(driverclassposition(me)) || 0 : 0;"
            f" const v = c > 0 ? c : (multi ? 0 : parseInt({off}) || 0); return v > 0 ? 'P' + v : ''; }}"
            f" const st = String($prop('{G}SessionTypeName') || '').toLowerCase();"
            f" if (st.indexOf('race') < 0 || !(me > 0)) return fb();"
            f" const pr = p => {{ const v = parseFloat(drivercurrentlaphighprecision(p)); return isNaN(v) ? null : v; }};"
            f" const mine = pr(me); if (mine === null || mine < 1) return fb();"
            f" let pos = 1; for (let p = 1; p <= tot + 1; p++) {{ if (p === me || !driveravailable(p)) continue;"
            f" if (multi && cls(p) !== mc) continue;"
            f" const v = pr(p); if (v !== null && v > mine) pos++; }}"
            f" return 'P' + pos;")


# licencia de iRacing: (color de la letra de fondo, color del texto)
LICENSES = {"R": ("#FFE5383B", WHITE), "D": ("#FFF77F00", "#FF000000"), "C": ("#FFFCC419", "#FF000000"),
            "B": ("#FF2FB344", "#FF000000"), "A": ("#FF1C7ED6", WHITE), "P": ("#FF000000", WHITE)}
REL_NAME_MAX = 17                   # letras del nombre antes de recortarlo
REL_NAME_SIZE = 22
REL_CHAR = REL_NAME_SIZE * 0.6      # ancho real de una letra en Cousine (ancho fijo)


# banderas del relative: (fondo de la tarjeta, color del aro y la etiqueta, color del texto, texto)
REL_FLAGS = {"black": ("#FF050607", "#FFF2F4F6", "#FF000000", "NEGRA"),
             "repair": ("#FF22160C", "#FFFF7A00", "#FF000000", "AVERÍA"),
             "dq": ("#FF250E14", "#FFFF3B55", "#FFFFFFFF", "DQ")}


def panel_px(l, w):
    """Para maquetar un panel izquierdo de Carrera en pixeles reales: X e Y los pasan a coordenadas
    de diseno, y box, txt y bind crean elementos con esas medidas."""
    kb = (700 - (24 + TOP_ROW + 10)) / (700 - 184)   # escala vertical de remap_race_rows()
    X = lambda px: l + px / SX
    Y = lambda px: px / kb

    def box(name, px, y, pw, ph, bg, radius=6):
        return rect(name, X(px), y, pw / SX, Y(ph), bg=bg, radius=radius)

    def txt(name, px, cy, pw, size, y, expr, color=WHITE, align=1, bold=True):
        e = text(name, X(px), y + Y(cy - size * 0.75), pw / SX, Y(size * 1.5), size, color=color,
                 align=align, bold=bold)
        e["Bindings"] = {"Text": js(expr)}
        return e

    def bind(e, **exprs):
        for k, v in exprs.items():
            e.setdefault("Bindings", {})[k] = js(v)
        return e

    return X, Y, box, txt, bind


def rel_data_js(slot):
    """Deja en `d` los datos de apxrel del coche (slot None = el jugador)."""
    return (f"const v = String($prop('variable.apxrel') || '');"
            f" const d = v ? JSON.parse(v)['{slot or 'me'}'] : {{num: '', l: '', s: '', r: ''}};")


def license_badge(name, box, txt, bind, data, px, top, y, Y, k=1.0):
    """Licencia en dos tonos: letra sobre su color y SR sobre gris (66 x 17 px por k). Sin licencia no se ve."""
    has_lic = f"{data} return d.l !== '';"
    lic_bg = json.dumps({k: v[0] for k, v in LICENSES.items()})
    lic_ink = json.dumps({k: v[1] for k, v in LICENSES.items()})
    return [bind(box(name + " sr bg", px, y + Y(top), 66 * k, 17 * k, "#FF2A323D", radius=4), Visible=has_lic),
            bind(box(name + " lic bg", px, y + Y(top), 21 * k, 17 * k, "#FF2A323D", radius=4), Visible=has_lic,
                 BackgroundColor=f"{data} return ({lic_bg})[d.l] || '#FF2A323D';")]


GAP_NAME_MAX = 21                   # letras del nombre en las tarjetas de gap


def left_gaps(l, t, w, h):
    """Dos tarjetas (coche de delante y de detras): clase, gap, nombre y licencia+SR."""
    X, Y, box, txt, bind = panel_px(l, w)
    wp = w * SX
    it = []
    cards = [("Gap delante", "GAP DELANTE", "DriverAhead_00"), ("Gap detras", "GAP DETRAS", "DriverBehind_00")]
    ch = (h - 10) / 2
    hp = ch / Y(1)                  # alto de la tarjeta en pixeles
    for i, (n, lab, slot) in enumerate(cards):
        y = t + i * (ch + 10)
        s_ = P + slot
        name = f"String($prop('{s_}_Name') || '')"
        shown = f"return {name} !== '';"
        it.append(rect(n + " bg", l, y, w, ch))
        it.append(label(n + " lbl", l, y + 6, w, lab))

        # clase del coche, con el mismo color que en el relative
        klass = f"String($prop('{s_}_CarClass') || '')"
        has_class = f"return {name} !== '' && {klass} !== '';"
        it.append(bind(box(n + " clase bg", 14, y + Y(8), 112, 24, "#FF2A323D"),
                       Visible=has_class, BackgroundColor=class_color_js(f"{s_}_CarClass")))
        it.append(bind(txt(n + " clase", 14, 20, 112, 15, y, f"return {klass}.substring(0, 12);",
                           color="#FF000000"), Visible=has_class))

        e = f"isnull([{s_}_Gap],0)"
        it.append(text(n, l, y + Y(34), w, Y(hp - 80), 72, bold=True,
                       expr=f"if({e} = 0, '--', format({e}, '0.0;0.0'))"))

        short = (f"const nm = {name}; return nm.length > {GAP_NAME_MAX}"
                 f" ? nm.substring(0, {GAP_NAME_MAX - 1}) + '\\u2026' : nm;")
        it.append(txt(n + " nombre", 14, hp - 24, wp - 140, 28, y, short, align=0))

        data = rel_data_js(slot)
        lic_ink = json.dumps({k: v[1] for k, v in LICENSES.items()})
        it += license_badge(n, box, txt, bind, data, wp - 113, hp - 40, y, Y, k=1.5)
        it.append(bind(txt(n + " lic", wp - 113, hp - 27, 32, 21, y, f"{data} return d.l;"),
                       TextColor=f"{data} return ({lic_ink})[d.l] || '{WHITE}';"))
        it.append(txt(n + " sr", wp - 81, hp - 27, 67, 19, y, f"{data} return d.s;", color="#FFE6EAEE"))
    return it


def left_relative(l, t, w, h):
    """Una tarjeta por coche: posicion, nombre y dorsal, licencia+SR e iRating, y gap."""
    X, Y, box, txt, bind = panel_px(l, w)
    wp = w * SX

    it = [rect("Rel bg", l, t, w, h, bg="#FF0B0E12", radius=12),
          text("Rel titulo", X(16), t + Y(5), 160 / SX, Y(24), 15, static="RELATIVE", color=ACCENT,
               align=0, bold=True)]
    slots = [("DriverAhead_02", "-"), ("DriverAhead_01", "-"), ("DriverAhead_00", "-"),
             (None, ""), ("DriverBehind_00", "+"), ("DriverBehind_01", "+"), ("DriverBehind_02", "+")]
    n, top, gap = len(slots), Y(33), Y(3)
    rh = (h - top - Y(6) - (n - 1) * gap) / n
    for i, (slot, sign) in enumerate(slots):
        y = t + top + i * (rh + gap)
        me = slot is None
        r = f"Rel {i}"
        data = rel_data_js(slot)
        if me:
            name = "'TU'"
            shown = "return true;"
            it.append(rect(r + " borde", X(6), y, (wp - 12) / SX, rh, bg=ACCENT, radius=8))
            it.append(rect(r + " bg", X(8), y + Y(2), (wp - 16) / SX, rh - Y(4), bg="#FF0C323B", radius=7))
        else:
            s_ = P + slot
            name = f"String($prop('{s_}_Name') || '')"
            shown = f"return {name} !== '';"
            it.append(rect(r + " bg", X(6), y, (wp - 12) / SX, rh, bg="#FF151A21", radius=8))
            # con bandera, la tarjeta se rodea de su color y se tine por dentro
            flag = f"{JS_REL} const fl = root.c.d ? root.c.d['{slot}'].f : ''; "
            pick = lambda n: f"return fl ? ({json.dumps(REL_FLAGS)})[fl][{n}] : '';"
            it.append(bind(rect(r + " flag aro", X(6), y, (wp - 12) / SX, rh, bg=WHITE, radius=8), Visible=flag + "return !!fl;",
                           BackgroundColor=flag + pick(1)))
            it.append(bind(rect(r + " flag fondo", X(8), y + Y(2), (wp - 16) / SX, rh - Y(4), bg="#FF000000", radius=7),
                           Visible=flag + "return !!fl;", BackgroundColor=flag + pick(0)))

        # caja de posicion, con una raya del color de la clase
        it.append(bind(box(r + " caja", 13, y + Y(7), 46, 40, ACCENT if me else "#FF232A34"), Visible=shown))
        cls = box(r + " clase", 21, y + Y(41), 30, 3, "#FF04222A", radius=1)
        if not me:
            bind(cls, BackgroundColor=class_color_js(f"{P}{slot}_CarClass"))
        it.append(cls)
        pos = f"const pos = (function(){{ {live_pos_js(slot)} }})(); return String(pos || '').substring(1);"
        it.append(txt(r + " pos", 13, 24, 46, 23, y, pos, color="#FF001216" if me else WHITE))

        short = (f"const nm = {name}; return nm.length > {REL_NAME_MAX}"
                 f" ? nm.substring(0, {REL_NAME_MAX - 1}) + '\\u2026' : nm;")
        nm = txt(r + " name", 72, 17, 270, REL_NAME_SIZE, y, short, color="#FF5CE1F2" if me else WHITE, align=0)
        if not me:
            bind(nm, TextColor=lap_color_js(slot, sign == "-"))
        it.append(nm)
        # el dorsal va pegado al nombre: su posicion depende de cuantas letras tenga
        num = txt(r + " num", 72, 18, 60, 15, y, f"{data} return d.num;", color=LABEL, align=0, bold=False)
        bind(num, Left=f"return {X(72) * SX} + Math.min(String({name}).length, {REL_NAME_MAX}) * {REL_CHAR} + 10;")
        it.append(num)

        it += license_badge(r, box, txt, bind, data, 72, 31, y, Y)
        lic_ink = json.dumps({k: v[1] for k, v in LICENSES.items()})
        it.append(bind(txt(r + " lic", 72, 39.5, 21, 14, y, f"{data} return d.l;"),
                       TextColor=f"{data} return ({lic_ink})[d.l] || '{WHITE}';"))
        it.append(txt(r + " sr", 93, 39.5, 45, 13, y, f"{data} return d.s;", color="#FFE6EAEE"))
        it.append(txt(r + " ir", 148, 39.5, 52, 15, y, f"{data} return d.r;", color="#FFC3CBD4", align=0))
        it.append(bind(txt(r + " ir lbl", 196, 40, 24, 11, y, "return 'iR';", color="#FF66717E", align=0),
                       Visible=f"{data} return d.r !== '';"))

        # bandera del otro coche: etiqueta con su icono
        if not me:
            pill = box(r + " flag", 230, y + Y(28), 108, 23, WHITE, radius=11)
            it.append(bind(pill, Visible=flag + "return !!fl;", BackgroundColor=flag + pick(1)))
            for key in REL_FLAGS:
                im = image(f"{r} flag {key}", f"apex_rel_{key}", X(236), y + Y(29), 21, Y(21))
                im.update({"Left": X(236) * SX, "Width": 21.0})
                it.append(bind(im, Visible=flag + f"return fl === '{key}';"))
            lbl = txt(r + " flag txt", 259, 39.5, 74, 13, y, flag + pick(3), color="#FF000000")
            it.append(bind(lbl, TextColor=flag + pick(2)))

        brand = f"{JS_REL} return root.c.d ? root.c.d['{slot or 'me'}'].c : '';"
        it += brand_logo(r + " marca", X(wp - 154), y + (rh - Y(32)) / 2, 46, Y(32), brand)

        if not me:
            val = f"const g = parseFloat($prop('{P}{slot}_Gap')) || 0;"
            has_gap = f"{val} return g !== 0;"
            it.append(bind(box(r + " gap bg", wp - 100, y + Y(9), 86, 36,
                               "#FF331218" if sign == "-" else "#FF0D2F1F"), Visible=has_gap))
            it.append(txt(r + " gap", wp - 100, 27, 86, 23, y,
                          f"{val} return g === 0 ? '' : '{sign}' + Math.abs(g).toFixed(1);",
                          color="#FFFF4D6A" if sign == "-" else "#FF2BE68A"))
    return it


def left_times(l, t, w, h):
    it = []
    est = f"[{P}EstimatedLapTime]"
    best_s = f"timespantoseconds(isnull([{G}BestLapTime],'00:00:00'))"
    est_s = f"timespantoseconds(isnull({est},'00:00:00'))"
    ch = (h - 20) / 3
    it += cell("Predicha", l, t, w, ch, "PREDICHA",
               f"if({est_s} <= 0, '-:--.---', format({est}, 'm\\\\:ss\\\\.fff'))", size=52,
               color_expr=f"if({est_s} > 0 and {best_s} > 0 and {est_s} < {best_s}, '{GREEN}', '{WHITE}')")
    for i, (lab, beh, col) in enumerate([("ULTIMA", "LastLapTime", WHITE), ("MEJOR", "SessionBestTime", "#FFD500F9")]):
        y = t + (i + 1) * (ch + 10)
        it.append(rect(f"T {lab} bg", l, y, w, ch))
        it.append(label(f"T {lab} lbl", l, y + 6, w, lab))
        it.append(text(f"T {lab}", l, y + 34, w, ch - 40, 52, bold=True, static="-:--.---", color=col,
                       behavior=laptime_behavior(beh)))
    return it


LEFT_VIEWS = [("gaps", left_gaps), ("relative", left_relative), ("tiempos", left_times)]


def incident_block(l, t, w, h):
    """Contador de incidentes (iRacing) con el limite de la sesion si lo hay."""
    pre = ("function n(v){ const x = parseInt(v); return isNaN(x) ? null : x; }"
           " const inc = [n($prop('DataCorePlugin.GameRawData.SessionData.DriverInfo.DriverIncidentCount')),"
           " n($prop('DataCorePlugin.GameRawData.IncidentPoints'))].find(x => x !== null);"
           " const lim = [n($prop('DataCorePlugin.GameRawData.SessionData.WeekendInfo.WeekendOptions.IncidentLimit')),"
           " n($prop('DataCorePlugin.GameRawData.MaxIncidentPoints'))].find(x => x !== null && x > 0);")
    it = [rect("Inc bg", l, t, w, h), label("Inc lbl", l, t + 8, w, "INC")]
    val = text("Inc", l, t + 34, w, 46, 40, bold=True)
    val["Bindings"] = {
        "Text": js(f"{pre} return inc === undefined || inc === null ? '--' : inc + 'x';"),
        "TextColor": js(f"{pre} if (inc == null || !lim) return '{WHITE}'; const r = inc / lim;"
                        f" return r >= 0.8 ? '{RED}' : r >= 0.5 ? '{YELLOW}' : '{WHITE}';"),
    }
    lim_t = text("Inc limite", l, t + 80, w, 24, 18, color=LABEL)
    lim_t["Bindings"] = {"Text": js(f"{pre} return lim ? 'de ' + lim : '';")}
    return it + [val, lim_t]


# ---------- estimaciones de iRating y Safety Rating (iRacing) ----------
# iRating: formula reconstruida por la comunidad (tipo Elo, BR = 1600/ln2), por clase,
# solo en carrera y con los pilotos que tienen iRating. Devuelve el cambio estimado o null.
JS_IR_DELTA = (
    "function ird(){ const st = String($prop('" + G + "SessionTypeName') || '').toLowerCase();"
    " if (st.indexOf('race') < 0) return null;"
    " const me = getplayerleaderboardposition(); if (!(me > 0)) return null;"
    " const tot = parseInt($prop('" + G + "OpponentsCount')) || 0;"
    " const cls = p => String((typeof drivercarclass === 'function' ? drivercarclass(p) : '') || drivercarclasscolor(p) || '');"
    " const mc = cls(me); const rs = []; let mr = null, pos = 0;"
    " for (let p = 1; p <= tot + 1; p++) { if (!driveravailable(p) || cls(p) !== mc) continue;"
    " const r = parseFloat(driveriracingirating(p)); if (!(r > 0)) continue;"
    " rs.push(r); if (p <= me) pos++; if (p === me) mr = r; }"
    " const N = rs.length; if (N < 2 || mr === null) return null;"
    " const BR = 1600 / Math.LN2, q = x => 1 - Math.exp(-x / BR), e = x => Math.exp(-x / BR); let E = -0.5;"
    " for (const r of rs) { const a = q(mr) * e(r); E += a / (a + q(r) * e(mr)); }"
    " return (N - pos - E) * 200 / N; }"
)

# Safety Rating: solo tendencia. iRacing no publica la formula; se estima con curvas por incidente (CPI).
# SimHub no da las curvas de cada circuito: se aproximan por la longitud de pista.
CURVAS_POR_KM = 2.7
# CPI aproximado a partir del cual el SR sube, segun la licencia actual (heuristico, ajustable)
SR_CPI_OBJETIVO = {"R": 15, "D": 20, "C": 30, "B": 40, "A": 60, "P": 60}
JS_SR_TREND = (
    "function srt(){ function n(v){ const x = parseFloat(v); return isNaN(x) ? null : x; }"
    " const inc = [n($prop('DataCorePlugin.GameRawData.SessionData.DriverInfo.DriverIncidentCount')),"
    " n($prop('DataCorePlugin.GameRawData.IncidentPoints'))].find(x => x !== null);"
    " if (inc === undefined) return null;"
    " const len = n($prop('" + G + "TrackLength')) || 0;"
    " const pct = Math.min(1, Math.max(0, n($prop('" + G + "TrackPositionPercent')) || 0));"
    " const laps = (n($prop('" + G + "CompletedLaps')) || 0) + pct; if (laps < 0.3 || len <= 0) return null;"
    f" const curvas = laps * Math.max(4, Math.round(len / 1000 * {CURVAS_POR_KM}));"
    " const me = getplayerleaderboardposition();"
    " const lic = String((me > 0 ? driverlicencestring(me) : '') || '').trim().charAt(0).toUpperCase();"
    f" const obj = ({json.dumps(SR_CPI_OBJETIVO)})[lic] || 40;"
    " if (inc <= 0) return {t: 1, txt: '\\u25B2 0x'}; const cpi = curvas / inc;"
    " const t = cpi >= obj * 1.15 ? 1 : cpi <= obj * 0.85 ? -1 : 0;"
    " return {t: t, txt: (t > 0 ? '\\u25B2 ' : t < 0 ? '\\u25BC ' : '= ') + Math.round(cpi)}; }"
)


def rating_cells(l, t, w, h, gap):
    """Dos celdas: cambio estimado de iRating y tendencia de Safety Rating (CPI)."""
    it = []
    ir = [rect("iR bg", l, t, w, h), label("iR lbl", l, t + 6, w, "iR EST.")]
    v = text("iR", l, t + 36, w, 66, 36, bold=True)
    v["Bindings"] = {
        "Text": js(f"{JS_IR_DELTA} const d = ird(); if (d === null) return '--';"
                   " const r = Math.round(d); return (r > 0 ? '+' : '') + r;"),
        "TextColor": js(f"{JS_IR_DELTA} const d = ird(); if (d === null) return '{LABEL}';"
                        f" return d >= 0.5 ? '{GREEN}' : d <= -0.5 ? '{RED}' : '{WHITE}';"),
    }
    it += ir + [v]
    l2 = l + w + gap
    it += [rect("SR bg", l2, t, w, h), label("SR lbl", l2, t + 6, w, "SR (CPI)")]
    v = text("SR", l2, t + 36, w, 66, 36, bold=True)
    v["Bindings"] = {
        "Text": js(f"{JS_SR_TREND} const s = srt(); return s ? s.txt : '--';"),
        "TextColor": js(f"{JS_SR_TREND} const s = srt(); if (!s) return '{LABEL}';"
                        f" return s.t > 0 ? '{GREEN}' : s.t < 0 ? '{RED}' : '{YELLOW}';"),
    }
    return it + [v]


# ---------- barras de sectores (bajo el delta) ----------
PURPLE = "#FFD500F9"
SECTORS_MAX = 12          # se crean tantas barras y se muestran las que tenga el circuito
SECTORS_N = f"if(isnull([{G}SectorsCount],0) > 0, [{G}SectorsCount], 3)"
JS_SECTOR = (
    "function s(v){ if (v === null || v === undefined) return 0; const m = String(v).match(/(\\d+):(\\d+):(\\d+(?:\\.\\d+)?)/);"
    " return m ? (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]) : (parseFloat(v) || 0); }"
    # morado: mejor de la sesion (clase); verde: mejor personal; amarillo: mas lento
    " function col(i, t){ if (!(t > 0)) return null; const pb = s(bestsectortime(i, false));"
    " let sb = s(getbestsplittime_playerclassonly(i)); if (pb > 0 && sb > 0 && sb < pb * 0.7) sb = 0;"
    " const best = pb > 0 && sb > 0 ? Math.min(pb, sb) : (pb || sb);"
    f" if (best > 0 && t <= best + 0.0005) return '{PURPLE}'; if (pb > 0 && t <= pb + 0.0005) return '{GREEN}';"
    f" return '{YELLOW}'; }}"
)


def sector_bars(l, t, w, h, gap=6.0):
    """Una barra por sector. Hechos en esta vuelta: color vivo; el actual, gris claro;
    los que faltan, el color de la vuelta anterior atenuado."""
    it = []
    for i in range(1, SECTORS_MAX + 1):
        l, w = float(l), float(w)  # NCalc divide enteros sin decimales
        bar = rect(f"Sector {i}", l, t, w, h, bg="#FF2A2F36", radius=4,
                   visible=f"{i} <= {SECTORS_N}")
        bar["Bindings"]["Left"] = f(f"({l} + ({i} - 1) * ({w} + {gap}) / ({SECTORS_N})) * {SX}")
        bar["Bindings"]["Width"] = f(f"(({w} + {gap}) / ({SECTORS_N}) - {gap}) * {SX}")
        bar["Bindings"]["BackgroundColor"] = js(
            f"{JS_SECTOR} const i = {i}; const cur = parseInt($prop('{G}CurrentSectorIndex')) || 0;"
            " if (i < cur) return col(i, s(currentlapgetsectortime(i, false))) || '#FF2A2F36';"
            " if (i === cur) return '#FF5A6470';"
            " const c = col(i, s(lastlapgetsectortime(i, false))); return c ? '#80' + c.substring(3) : '#FF2A2F36';")
        it.append(bar)
    return it


# ---------- avisos al cambiar ajustes en el coche ----------
# color de cada ajuste, tanto en el aviso grande como en su celda
ADJUST_COLORS = {"TC": "#FF2979FF", "ABS": YELLOW, "BB": "#FFFF9100", "MAP": GREEN}
JS_ADJ = "const a = String($prop('variable.apxadj') || '').split('|');"


def js_text(name, l, t, w, h, size, expr, visible):
    it = text(name, l, t, w, h, size, color="#FF000000", bold=True)
    it["Bindings"] = {"Text": js(expr), "Visible": js(visible)}
    return it


def adjust_popup(l, t, w, h):
    """Aviso grande sobre el panel izquierdo: ajuste, valor nuevo y si sube o baja."""
    shown = f"{JS_ADJ} return a[0] !== '';"
    bg = rect("Aviso bg", l, t, w, h)
    bg["Bindings"] = {"Visible": js(shown),
                      "BackgroundColor": js(f"{JS_ADJ} return ({json.dumps(ADJUST_COLORS)})[a[0]] || '{PANEL}';")}
    return [bg,
            js_text("Aviso nombre", l, t + 20, w, 80, 64, f"{JS_ADJ} return a[0];", shown),
            js_text("Aviso valor", l, t + 100, w, 190, 150, f"{JS_ADJ} return a[1] || '';", shown),
            js_text("Aviso sentido", l, t + 290, w, 80, 56,
                    f"{JS_ADJ} return a[2] === '1' ? '\\u25B2 SUBE' : '\\u25BC BAJA';", shown)]


def adjust_highlight(key, l, t, w, h):
    """Celda del ajuste rellena con su color mientras dura el aviso."""
    shown = f"{JS_ADJ} return a[0] === '{key}';"
    bg = rect(f"Aviso {key} celda", l, t, w, h, bg=ADJUST_COLORS[key])
    bg["Bindings"] = {"Visible": js(shown)}
    return [bg,
            js_text(f"Aviso {key} lbl", l, t + 6, w, 30, 20, f"return '{key}';", shown),
            js_text(f"Aviso {key} valor", l, t + 34, w, h - 40, 56, f"{JS_ADJ} return a[1] || '';", shown)]


# ---------- paneles tactiles ----------
def show_if(items, cond):
    """Anade una condicion de visibilidad (JS) a la que ya tuviera cada elemento."""
    for it in items:
        old = it.get("Bindings", {}).get("Visible")
        expr = f"return {cond};"
        if old:
            assert old["Formula"]["Interpreter"] == 1, it["Name"]  # solo se pueden combinar formulas JS
            expr = f"if (!({cond})) return false; return (function(){{ {old['Formula']['Expression']} }})();"
        it.setdefault("Bindings", {})["Visible"] = js(expr)
    return items


def page_dot(i, x, t):
    dot = rect(f"Punto {i}", x, t + 12, 6, 6, radius=3)
    dot["Width"] = 6.0  # circulos, sin estirar
    return dot


# Sin plugin: paneles de Carrera con las vistas fijas; cada combinacion es una pantalla y el toque navega.
def swap_panel(views, pos, l, t, w, h):
    """La vista `pos` de un panel y sus puntos de pagina."""
    it = views[pos][1](l, t, w, h)
    for i in range(len(views)):
        dot = page_dot(i, l + w - 14 - (len(views) - 1 - i) * 11, t)
        dot["BackgroundColor"] = ACCENT if i == pos else "#FF3A424D"
        it.append(dot)
    return it


# Con plugin: cada panel lleva todas las vistas y el plugin dice cual toca (las que elija el usuario en
# cada pantalla). El toque lanza una accion suya, que tambien se puede asignar a un boton del volante.
def plugin_panel(panel, views, l, t, w, h):
    prop = f"ApexDashPlugin.%s_{panel}"
    it = []
    for key, view in views:
        it += show_if(view(l, t, w, h), f"String($prop('{prop % 'Vista'}') || '') === '{key}'")
    total, pos = f"(Number($prop('{prop % 'Total'}')) || 0)", f"(Number($prop('{prop % 'Pos'}')) || 0)"
    for i in range(len(views)):
        dot = page_dot(i, l, t)
        dot["Bindings"] = {
            "Visible": js(f"return {total} > 1 && {i} < {total};"),
            "Left": js(f"return ({l + w - 14} - ({total} - 1 - {i}) * 11) * {SX};"),
            "BackgroundColor": js(f"return {i} === {pos} ? '{ACCENT}' : '#FF3A424D';"),
        }
        it.append(dot)
    return it


def next_view_button(panel, l, t, w, h):
    """Zona tactil del panel: pasa a la siguiente vista elegida."""
    b = goto_button(f"Toque {panel}", l, t, w, h, None)
    del b["Behavior"]
    b["TriggerAction"] = f"ApexDashPlugin.Siguiente_{panel}"
    return b


# ---------- PANTALLA 1: CARRERA ----------
TOP_ROW = 84  # alto real de la fila superior de Carrera (antes ~117)


def remap_race_rows(items):
    """Diseno: fila superior y 64..174, resto y 184..700. Salida: fila superior 24..24+TOP_ROW, resto debajo."""
    kt = TOP_ROW / 110
    y1 = 24 + TOP_ROW + 10
    kb = (700 - y1) / (700 - 184)
    for x in items:
        if x["Top"] < 179:
            cx = x["Left"] + x["Width"] / 2
            x["Top"] = round(24 + (x["Top"] - 64) * kt)
            x["Height"] = round(x["Height"] * kt)
            if "FontSize" in x:
                x["FontSize"] = round(x["FontSize"] * max(kt, 0.85))
            if x.get("Image"):  # iconos: mantener proporcion
                x["Width"] = float(x["Height"])
                x["Left"] = cx - x["Width"] / 2
        else:
            x["Top"] = round(y1 + (x["Top"] - 184) * kb)
            x["Height"] = round(x["Height"] * kb)
    return items


def top_blocks():
    """Fila superior (y 64..174): estado del coche, delta con sectores y sesion."""
    # izquierda: estado del coche con iconos (luces, limpia, motor)
    it = status_block(24, 64, 290, 110)
    it += incident_block(324, 64, 120, 110)
    # centro: delta
    it.append(rect("Delta bg", 454, 64, 372, 82, bg_expr=f"if({DELTA} < 0, '#FF0B3D23', '#FF3D0B12')"))
    it.append(text("Delta", 454, 64, 372, 82, 64, bold=True,
                   expr=f"format({DELTA}, '+0.000;-0.000')",
                   color_expr=f"if({DELTA} < 0, '{GREEN}', '{RED}')"))
    it += sector_bars(454, 152, 372, 22)
    # derecha: bloque de sesion (tiempo, posicion, vueltas)
    it += triple_block("Sesion", 836, 64, 420, 110, [
        ("TIEMPO", 160, f"format(isnull([{G}SessionTimeLeft],'00:00:00'), 'hh\\\\:mm\\\\:ss')", None),
        ("POS", 130, f"'P' + format(isnull([{G}Position],0),'0') + '/' + format(isnull([{G}OpponentsCount],0),'0')", None),
        ("VUELTA", 130, f"format(isnull([{G}CurrentLap],0),'0') + if(isnull([{G}TotalLaps],0) > 0, "
                        f"'/' + format([{G}TotalLaps],'0'), '')", None),
    ])
    return it


def gear_block():
    """Centro: marcha, velocidad y RPM, con los carteles de limitador y bandera encima."""
    it = [rect("Centro bg", 454, 184, 372, 386)]
    it.append(text("Marcha", 454, 188, 372, 252, 240, expr=f"isnull([{G}Gear],'N')", bold=True,
                   color_expr=f"if({REDLINE}, '{RED}', '{WHITE}')"))
    it.append(text("Velocidad", 454, 438, 372, 70, 60,
                   expr=f"format(isnull([{G}SpeedKmh],0),'0')", bold=True))
    it.append(label("Kmh", 454, 504, 372, "KM/H"))
    it.append(text("RPM", 454, 530, 372, 36, 26, color=LABEL,
                   expr=f"format(isnull([{G}Rpms],0),'0') + ' RPM'"))
    return it + pit_limiter_overlay() + flag_overlay()


def bottom_row():
    """Fila inferior (y 580..700): ayudas y combustible, y el aviso al cambiar un ajuste."""
    it = []
    # fila inferior izquierda: TC, ABS, BB, MAP
    aids = [("TC", "TCLevel", "0"), ("ABS", "ABSLevel", "0"), ("BB", "BrakeBias", "0.0"), ("MAP", "EngineMap", "0")]
    aw = (802 - 3 * 10) / 4
    active = {"TC": ("TCActive", "#FF2979FF"), "ABS": ("ABSActive", YELLOW)}  # se iluminan al actuar
    for i, (lab, prop, fmt) in enumerate(aids):
        kw = {}
        if lab in active:
            on = f"isnull([{G}{active[lab][0]}],0) = 1"
            kw = dict(bg_expr=f"if({on}, '{active[lab][1]}', '{PANEL}')",
                      color_expr=f"if({on}, '#FF000000', '{WHITE}')",
                      label_color_expr=f"if({on}, '#FF000000', '{LABEL}')")
        it += cell(f"Ayuda {lab}", 24 + i * (aw + 10), 580, aw, 120, lab,
                   f"if(isnull([{G}{prop}],-1) < 0, '--', format([{G}{prop}],'{fmt}'))", size=46, **kw)
        it += adjust_highlight(lab, 24 + i * (aw + 10), 580, aw, 120)
    # fila inferior derecha (bajo la columna derecha): LITROS, AVG, LAPS en un solo bloque
    RL = f"isnull([{C}Fuel_RemainingLaps],0)"
    it += triple_block("Fuel", 836, 580, 420, 120, [
        ("LITROS", 140, f"format({FUEL},'0.0')", None),
        ("AVG", 140, f"if({LPL} <= 0, '--', format({LPL},'0.00'))", None),
        ("LAPS", 140, f"if({RL} <= 0, '--', format({RL},'0.0'))",
         f"if({RL} > 0 and {RL} < 2, '{RED}', '{WHITE}')"),
    ], size=38)
    return it + adjust_popup(24, 184, 420, 386)  # tapa el panel izquierdo, no la marcha ni el delta


def with_ratings(view):
    """Vista del panel derecho con el iRating estimado y la tendencia de SR encima."""
    return lambda l, t, w, h: rating_cells(l, t, 205, 110, 10) + view(l, t + 120, w, h - 120)


def race(view, right, left_targets, right_targets):
    """Carrera sin plugin."""
    it = []  # sin luces de cambio: ya las tiene el volante
    # zona superior: y 64..570 ; fila inferior: y 580..700
    it += top_blocks()
    # izquierda: panel intercambiable (toque -> siguiente vista)
    it += swap_panel(LEFT_VIEWS, view, 24, 184, 420, 386)
    # centro: marcha y velocidad debajo del delta
    it += gear_block()
    # derecha: iRating y SR, y debajo el otro panel intercambiable (pedales / mapa)
    it += rating_cells(836, 184, 205, 110, 10)
    it += swap_panel(RIGHT_VIEWS, right, 836, 304, 420, 266)
    it += bottom_row()
    # las zonas tactiles van encima de todo
    it.append(goto_button("Toque panel izquierdo", 24, 184, 420, 386, left_targets[(view + 1) % len(LEFT_VIEWS)]))
    it.append(goto_button("Toque panel derecho", 836, 304, 420, 266, right_targets[(right + 1) % len(RIGHT_VIEWS)]))
    # reparto vertical final: fila superior baja (TOP_ROW px) y el resto para los paneles de abajo
    remap_race_rows(it)
    return it


# ---------- CARRERA, QUALY Y PRACTICA CON PLUGIN ----------
# Las tres son iguales salvo por las vistas elegidas en cada una (por defecto, en Core/Paneles.cs).
def session_screen(kind):
    left = LEFT_VIEWS + RIGHT_VIEWS + EXTRA_VIEWS
    right = LEFT_VIEWS + [(k, with_ratings(v)) for k, v in RIGHT_VIEWS] + EXTRA_VIEWS
    it = top_blocks()
    it += plugin_panel(f"{kind}_i", left, 24, 184, 420, 386)
    it += gear_block()
    it += plugin_panel(f"{kind}_d", right, 836, 184, 420, 386)
    it += bottom_row()
    it.append(next_view_button(f"{kind}_i", 24, 184, 420, 386))
    it.append(next_view_button(f"{kind}_d", 836, 184, 420, 386))
    return remap_race_rows(it)


JS_SECONDS = ("function sec(v){ if (v === null || v === undefined) return 0; const s = String(v);"
              " const m = s.match(/(\\d+):(\\d+):(\\d+(?:\\.\\d+)?)/);"
              " const x = m ? (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]) : parseFloat(s); return x > 0 ? x : 0; }")
# mejor vuelta de mi clase en la sesion (la pole provisional)
JS_POLE = (JS_SECONDS +
           " function pole(){ const me = getplayerleaderboardposition(); if (!(me > 0)) return 0;"
           f" const tot = parseInt($prop('{G}OpponentsCount')) || 0;"
           " const cls = p => String((typeof drivercarclass === 'function' ? drivercarclass(p) : '') || drivercarclasscolor(p) || '');"
           " const mc = cls(me); let best = 0; for (let p = 1; p <= tot + 1; p++) {"
           " if (!driveravailable(p) || cls(p) !== mc) continue; const t = sec(driverbestlap(p));"
           " if (t > 0 && (!best || t < best)) best = t; } return best; }")


def view_qualy(l, t, w, h):
    """Posicion, pole provisional de la clase y huecos en pista para preparar la vuelta."""
    pos = f"isnull([{G}Position],0)"
    half, x2 = (w - 10) / 2, l + (w - 10) / 2 + 10
    it = cell("Posicion", l, t, w, 130, "POSICION", f"if({pos} <= 0, '--', 'P' + format({pos},'0'))", size=72)
    pole = cell("Pole", l, t + 140, half, 116, "POLE", "'-:--.---'", size=30)
    pole[2]["Bindings"]["Text"] = js(
        f"{JS_POLE} const t = pole(); if (!t) return '-:--.---'; const ms = Math.round(t * 1000);"
        " const s = (ms % 60000) / 1000;"
        " return Math.floor(ms / 60000) + ':' + (s < 10 ? '0' : '') + s.toFixed(3);")
    gap = cell("A la pole", x2, t + 140, half, 116, "A LA POLE", "'--'", size=36)
    best = f"{JS_POLE} const t = pole(), mine = sec($prop('{G}BestLapTime'));"
    gap[2]["Bindings"]["Text"] = js(f"{best} return t && mine ? '+' + Math.max(0, mine - t).toFixed(3) : '--';")
    gap[2]["Bindings"]["TextColor"] = js(
        f"{best} return t && mine && mine <= t + 0.0005 ? '{PURPLE}' : '{WHITE}';")
    it += pole + gap
    for lab, slot, x in (("HUECO DELANTE", "DriverAhead_00", l), ("HUECO DETRAS", "DriverBehind_00", x2)):
        e = f"isnull([{P}{slot}_Gap],0)"
        it += cell(lab.title(), x, t + 266, half, h - 266, lab, f"if({e} = 0, '--', format({e}, '0.0;0.0'))", size=56)
    return it


def view_tyres(l, t, w, h):
    """Neumaticos (temperatura media y presion), consumo de la ultima vuelta y temperatura de la pista.
    iRacing solo actualiza las ruedas al parar en boxes; por eso no sale de serie en ninguna pantalla."""
    it = []
    half, x2 = (w - 10) / 2, l + (w - 10) / 2 + 10
    wheels = [("FrontLeft", "DI", l, t), ("FrontRight", "DD", x2, t),
              ("RearLeft", "TI", l, t + 133), ("RearRight", "TD", x2, t + 133)]
    for name, code, x, y in wheels:
        e = f"isnull([{G}TyreTemperature{name}Middle],0)"
        pe = f"isnull([{G}TyrePressure{name}],0)"
        it.append(rect(f"Rueda {code}", x, y, half, 123, bg_expr=temp_color(e)))
        it.append(text(f"Rueda {code} temp", x, y + 6, half, 70, 52, bold=True,
                       expr=f"if({e} <= 0, '--', format({e},'0'))"))
        it.append(text(f"Rueda {code} presion", x, y + 80, half, 34, 24,
                       expr=f"'{code}  ' + if({pe} <= 0, '--', format({pe},'0.0'))"))
    last = f"isnull([{C}Fuel_LastLapConsumption],0)"
    road = f"isnull([{G}RoadTemperature],0)"
    it += cell("Consumo ultima", l, t + 266, half, h - 266, "ULT. CONSUMO",
               f"if({last} <= 0, '--', format({last},'0.00'))", size=48)
    it += cell("Pista", x2, t + 266, half, h - 266, "PISTA",
               f"if({road} <= 0, '--', format({road},'0.0') + '°')", size=48)
    return it


CORNER_ROWS = 4


def view_corners(l, t, w, h):
    """Las curvas donde mas tiempo se pierde en la ultima vuelta, con el analisis de la pestana Ingeniero."""
    from pitwall_apex import ijtext
    it = [rect("Curvas bg", l, t, w, h),
          text("Curvas titulo", l + 14, t + 6, 230, 28, 18, static="DONDE PIERDES", color=ACCENT, align=0,
               bold=True)]
    it.append(ijtext("Curvas delta", l + w - 180, t + 6, 120, 28, 22,
                     "if (!e || !e.rt) return ''; const v = e.lt - e.rt; return (v > 0 ? '+' : '') + v.toFixed(3);",
                     align=2, bold=True,
                     color_body="const s = $prop('variable.apxrec'); let e = null;"
                                " try { e = s ? JSON.parse(s).e : null; } catch (x) {}"
                                f" return !e || !e.rt || e.lt <= e.rt ? '{GREEN}' : '{RED}';"))
    rh = (h - 40 - (CORNER_ROWS - 1) * 4 - 6) / CORNER_ROWS
    for r in range(CORNER_ROWS):
        y = t + 40 + r * (rh + 4)
        pre = f"const c = e && e.c[{r}]; if (!c) return '';"
        loss = "c.dt === null ? '--' : (c.dt > 0 ? '+' : '') + c.dt.toFixed(2)"
        color = ("const s = $prop('variable.apxrec'); let c = null;"
                 f" try {{ c = JSON.parse(s).e.c[{r}]; }} catch (x) {{}}")
        it.append(rect(f"Curvas f{r} bg", l + 8, y, w - 16, rh, bg="#FF0B0E13", radius=6))
        it.append(ijtext(f"Curvas f{r} curva", l + 16, y + 2, 120, rh / 2, 28, f"{pre} return 'C' + c.k;",
                         bold=True, color=ACCENT))
        it.append(ijtext(f"Curvas f{r} perdida", l + w - 176, y + 2, 160, rh / 2, 30, f"{pre} return {loss};",
                         align=2, bold=True,
                         color_body=f"{color} return !c || c.dt === null ? '{LABEL}' : c.dt > 0.05 ? '{RED}'"
                                    f" : c.dt < -0.05 ? '{GREEN}' : '{WHITE}';"))
        it.append(ijtext(f"Curvas f{r} consejo", l + 16, y + rh / 2, w - 32, rh / 2 - 2, 18,
                         f"{pre} return c.m;", color=LABEL))
    # sin analisis todavia
    vac = ijtext("Curvas vacio", l, t + 40, w, h - 40, 20,
                 "return root.e.st || 'Completa una vuelta';", color=LABEL, align=1)
    vac["BackgroundColor"] = PANEL
    vac["Bindings"]["Visible"] = js("const s = $prop('variable.apxrec'); let e = null;"
                                    " try { e = s ? JSON.parse(s).e : null; } catch (x) {} return !e;")
    it.append(vac)
    return it


# vistas que solo hay con el plugin, ademas de las de los dos paneles
EXTRA_VIEWS = [("clasificacion", view_qualy), ("neumaticos", view_tyres), ("curvas", view_corners)]


# sin plugin (o con uno anterior, que no publica las vistas) se queda la Carrera de siempre
HAY_PLUGIN = "String($prop('ApexDashPlugin.Vista_carrera_i') || '') !== ''"


# tipo de sesion -> pantalla. iRacing: "Practice", "Offline Testing", "Warmup", "Lone Qualify"...; AC EVO:
# "PRACTICE", "QUALIFY", "HOTLAP"...
def session_enabled_js(kind):
    """Formula JS que dice si esa pantalla (fija, carrera, qualy o practica) es la que toca."""
    return (f"const st = String($prop('{G}SessionTypeName') || '').toLowerCase();"
            " const on = p => String($prop('ApexDashPlugin.' + p)) === '1';"
            f" const k = !({HAY_PLUGIN}) ? 'fija'"
            " : st.indexOf('qual') >= 0 && on('PantallaQualy') ? 'qualy'"
            " : /practice|test|warm|hotlap|time.?attack/.test(st) && on('PantallaPractica') ? 'practica' : 'carrera';"
            f" return k === '{kind}';")


def only_in(screen_dict, kind):
    screen_dict["ScreenEnabledExpression"] = {"JSExt": 0, "Interpreter": 1, "Expression": session_enabled_js(kind)}
    return screen_dict


# ---------- PANTALLA 2: NEUMATICOS ----------
def temp_color(e):
    return (f"if({e} <= 0, '#FF2A2F36', if({e} < 70, '#FF1E5AA8', if({e} < 95, '#FF1E9E4A', "
            f"if({e} < 105, '#FFE0A800', '#FFD32F2F'))))")


def wheel(name, code, l, t, left_side):
    it = [rect(name + " bg", l, t, 420, 270)]
    it.append(text(name + " titulo", l, t + 6, 420, 34, 24, static=code, color=ACCENT, bold=True))
    zones = ["Outer", "Middle", "Inner"] if left_side else ["Inner", "Middle", "Outer"]
    for i, z in enumerate(zones):
        e = f"isnull([{G}TyreTemperature{name}{z}],0)"
        it.append(text(f"{name} {z}", l + 12 + i * 134, t + 46, 128, 90, 40, bold=True,
                       expr=f"if({e} <= 0, '--', format({e},'0'))", bg_expr=temp_color(e)))
    pe = f"isnull([{G}TyrePressure{name}],0)"
    it.append(label(name + " p lbl", l, t + 144, 210, "PRESION"))
    it.append(text(name + " presion", l, t + 172, 210, 60, 38, bold=True,
                   expr=f"if({pe} <= 0, '--', format({pe},'0.0'))"))
    we = f"isnull([{G}TyreWear{name}],-1)"
    it.append(label(name + " w lbl", l + 210, t + 144, 210, "DESGASTE"))
    it.append(text(name + " desgaste", l + 210, t + 172, 210, 60, 38, bold=True,
                   expr=f"if({we} < 0, '--', format({we},'0') + '%')"))
    be = f"isnull([{G}BrakeTemperature{name}],0)"
    it.append(text(name + " freno", l, t + 232, 420, 32, 22, color=LABEL,
                   expr=f"'FRENO ' + if({be} <= 0, '--', format({be},'0') + ' C')"))
    return it


def tyres():
    it = [title("NEUMATICOS")]
    it += wheel("FrontLeft", "DEL. IZQ.", 24, 110, True)
    it += wheel("FrontRight", "DEL. DCH.", 836, 110, False)
    it += wheel("RearLeft", "TRAS. IZQ.", 24, 400, True)
    it += wheel("RearRight", "TRAS. DCH.", 836, 400, False)
    it += cell("Agua", 460, 110, 360, 130, "AGUA",
               f"if(isnull([{G}WaterTemperature],0) <= 0, '--', format([{G}WaterTemperature],'0') + ' C')")
    it += cell("Aceite", 460, 250, 360, 130, "ACEITE",
               f"if(isnull([{G}OilTemperature],0) <= 0, '--', format([{G}OilTemperature],'0') + ' C')")
    it += cell("Reparto", 460, 400, 360, 130, "REPARTO FRENADA",
               f"if(isnull([{G}BrakeBias],0) <= 0, '--', format([{G}BrakeBias],'0.0') + '%')")
    it.append(text("Leyenda", 460, 540, 360, 130, 18, color=LABEL,
                   static="AZUL frio  VERDE ok\nAMARILLO alto  ROJO muy alto"))
    return it + flag_overlay()


# ---------- PANTALLA 3: ESTRATEGIA ----------
def strategy():
    it = [title("ESTRATEGIA")]
    cw = (1232 - 2 * 10) / 3
    rows = [
        [("COMBUSTIBLE", f"format({FUEL},'0.0') + ' L'", None),
         ("CONSUMO MEDIO", f"format({LPL},'0.00') + ' L/V'", None),
         ("ULTIMA VUELTA", f"format(isnull([{C}Fuel_LastLapConsumption],0),'0.00') + ' L'", None)],
        [("VUELTAS CON FUEL", f"format(isnull([{C}Fuel_RemainingLaps],0),'0.0')",
          f"if(isnull([{C}Fuel_RemainingLaps],99) < 2, '{RED}', '{WHITE}')"),
         ("VUELTAS DE CARRERA", f"if({LAPS_LEFT_RACE} <= 0, '--', format({LAPS_LEFT_RACE},'0.0'))", None),
         ("REPOSTAR (+1 V)", f"if({LPL} <= 0, '--', if({FUEL_NEEDED} <= 0, 'NO', format({FUEL_NEEDED},'0.0') + ' L'))",
          f"if({LPL} > 0 and {FUEL_NEEDED} > 0, '{YELLOW}', '{GREEN}')")],
        [("SESION", f"isnull([{G}SessionTypeName],'--')", None),
         ("TIEMPO RESTANTE", f"format(isnull([{G}SessionTimeLeft],'00:00:00'), 'hh\\\\:mm\\\\:ss')", None),
         ("PIT LANE", f"if(isnull([{G}IsInPitLane],0) = 1, 'EN PIT', 'PISTA')",
          f"if(isnull([{G}IsInPitLane],0) = 1, '{ACCENT}', '{WHITE}')")],
    ]
    for r, row in enumerate(rows):
        for c, (lab, expr, col) in enumerate(row):
            it += cell(f"E{r}{c}", 24 + c * (cw + 10), 110 + r * 200, cw, 190, lab, expr, size=36 if lab == "SESION" else 60, color_expr=col)
    it += pit_limiter_overlay()
    return it + flag_overlay()


# ---------- PANTALLA 4: RELATIVOS ----------
def relatives():
    it = [title("RELATIVOS")]
    cols = [("POS", 24, 140, 1), ("#", 174, 140, 1), ("PILOTO", 324, 700, 0), ("GAP", 1034, 222, 2)]
    for n, l, w, a in cols:
        it.append(label("Cab " + n, l + 10, 104, w - 20, n, align=a))
    slots = [("DriverAhead_02", "-"), ("DriverAhead_01", "-"), ("DriverAhead_00", "-"),
             (None, ""), ("DriverBehind_00", "+"), ("DriverBehind_01", "+"), ("DriverBehind_02", "+")]
    rh = 78
    for i, (slot, sign) in enumerate(slots):
        t = 138 + i * (rh + 4)
        me = slot is None
        it.append(rect(f"Fila {i}", 24, t, 1232, rh, bg="#FF0E3A44" if me else PANEL, radius=6))
        if me:
            vals = [f"'P' + format(isnull([{G}Position],0),'0')", "'--'", "'TU'", "'0.0'"]
        else:
            s = P + slot
            vals = [f"if(isnull([{s}_Position],0) = 0, '', 'P' + format([{s}_Position],'0'))",
                    f"'' + isnull([{s}_CarNumber],'')",
                    f"isnull([{s}_Name],'')",
                    f"if(isnull([{s}_Gap],0) = 0, '', '{sign}' + format([{s}_Gap],'0.0;0.0'))"]
        for (n, l, w, a), v in zip(cols, vals):
            col = ACCENT if me else (GREEN if (n == "GAP" and sign == "+") else (RED if n == "GAP" else WHITE))
            it.append(text(f"F{i} {n}", l + 10, t, w - 20, rh, 34, expr=v, align=a, bold=me or n == "GAP",
                           color=col))
    return it


def build(outdir):
    # una pantalla de Carrera por cada combinacion de posicion del panel izquierdo y derecho:
    # cada toque cambia su panel y conserva el otro
    nl, nr = len(LEFT_VIEWS), len(RIGHT_VIEWS)
    sids = [[gid() for _ in LEFT_VIEWS] for _ in RIGHT_VIEWS]
    race_screens = [screen("Carrera" if (v, r) == (0, 0) else f"Carrera - {v + 1}.{r + 1}",
                           race(v, r, sids[r], [row[v] for row in sids]),
                           0 if (v, r) == (0, 0) else 9, sid=sids[r][v], ingame=(v, r) == (0, 0))
                    for r in range(nr) for v in range(nl)]
    race_screens = [only_in(x, "fija") for x in race_screens]
    sessions = [only_in(screen(name, session_screen(kind), 5), kind)
                for kind, name in (("carrera", "Carrera con plugin"), ("qualy", "Qualy"), ("practica", "Practica"))]
    import pitwall_apex
    pit = pitwall_apex.pitwall_screens(screen, [gid() for _ in pitwall_apex.TABS])
    # rotacion normal: Carrera (fija sin plugin; con el, Carrera, Qualy o Practica segun la sesion), Pitwall (Clasificacion), Neumaticos, Estrategia
    screens = ([race_screens[0]] + sessions
               + [pit[0], screen("Neumaticos", tyres(), 2), screen("Estrategia", strategy(), 3)]
               + race_screens[1:] + pit[1:])
    # la de espera va al final para no mover los indices de la rotacion
    import espera_apex
    screens.append(screen("Espera", espera_apex.items(sids[0][0], sessions[0]["ScreenId"]), 4, ingame=False, idle=True))
    import tema_apex
    tema_apex.aplicar(screens)
    dash = {"Version": 2, "Id": gid(), "BaseHeight": H, "BaseWidth": OUT_W, "BackgroundColor": BG,
            "Screens": screens}
    # variables del dashboard que se evaluan siempre, este en la pantalla que este:
    # grabadora de vueltas, avisos de ajustes en el coche, meteorologia y pilotos del relative
    def variable(var, filename):
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), filename), encoding="utf-8") as fh:
            code = fh.read()
        return {"VariableName": var, "EvaluateOnlyOnce": False, "OverrideWithParentDashboardVariableWhenAvailable": False,
                "ValueExpression": {"JSExt": 1, "Interpreter": 1, "Expression": code}, "EvaluateBeforeScreenRoles": True}

    dash["Variables"] = {"DashboardVariables": [variable("apxrec", "grabadora_vueltas.js"),
                                                variable("apxadj", "avisos_ajustes.js"),
                                                variable("apxmet", "meteo_sesion.js"),
                                                variable("apxrel", "relative_pilotos.js")]}
    meta = {"Category": None, "Title": NAME, "Description": "Dashboard propio para iRacing y AC EVO",
            "Author": None, "ScreenCount": float(len(screens)), "InGameScreensIndexs": [0, 1, 2, 3, 4, 5, 6],
            "IdleScreensIndexs": [len(screens) - 1], "MainPreviewIndex": 0, "IsOverlay": False, "ShowInTaskBar": True,
            "Width": float(OUT_W), "Height": float(H), "OverlaySizeWarning": True, "MetadataVersion": 2.0,
            "EnableOnDashboardMessaging": True, "PitScreensIndexs": []}
    import hashlib, io, struct
    import iconos_apex
    import logos_apex
    icons = {**iconos_apex.all_icons(ICON_COLORS), **logos_apex.all_logos(),
             **espera_apex.imagenes()}
    dash["Images"] = [{"Name": n, "Extension": ".png", "Modified": False, "Optimized": False,
                       "Width": struct.unpack(">I", b[16:20])[0], "Height": struct.unpack(">I", b[20:24])[0],
                       "Length": len(b), "MD5": hashlib.md5(b).hexdigest()} for n, b in icons.items()]
    d = os.path.join(outdir, NAME)
    os.makedirs(d, exist_ok=True)
    with zipfile.ZipFile(os.path.join(d, NAME + ".djson.ressources"), "w", zipfile.ZIP_DEFLATED) as rz:
        for n, b in icons.items():
            rz.writestr(n + ".png", b)
    with open(os.path.join(d, NAME + ".djson"), "w", encoding="utf-8") as fh:
        json.dump(dash, fh, indent=1, ensure_ascii=False)
    with open(os.path.join(d, NAME + ".djson.metadata"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
    # portada que SimHub muestra en la lista de dashboards
    import portada_apex
    with open(os.path.join(d, NAME + ".djson.png"), "wb") as fh:
        fh.write(portada_apex.png(OUT_W, H))
    zpath = os.path.join(outdir, NAME + ".simhubdash")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for fn in os.listdir(d):
            z.write(os.path.join(d, fn), f"{NAME}/{fn}")
    n = sum(len(s["Items"]) for s in screens)
    print(f"OK: {d} ({n} elementos) y {zpath}")


if __name__ == "__main__":
    build(sys.argv[1] if len(sys.argv) > 1 else ".")
