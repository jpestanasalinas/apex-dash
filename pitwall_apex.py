# Pantalla PITWALL de Apex Dash: pestañas táctiles CLASIFICACION, VUELTAS, SESION, INGENIERO y METEO.
# Cada pestaña es una pantalla; la barra superior salta entre ellas.
import json

import generar_apex_dash as g
from generar_apex_dash import (G, C, P, PANEL, LABEL, WHITE, ACCENT, GREEN, RED, YELLOW,
                               rect, text, label, cell, chart, js, goto_button, flag_overlay, laptime_behavior,
                               FUEL, LPL, FUEL_NEEDED, LAPS_LEFT_RACE)

TABS = ["CLASIFICACION", "VUELTAS", "SESION", "INGENIERO", "METEO"]
TOP = 24          # inicio del contenido (las pestanas van en una barra lateral)
SIDE_W = 150      # ancho de la barra lateral de pestanas (coordenadas de diseno)
CX0 = 24 + SIDE_W + 12           # el contenido se disena en 24..1256 y se comprime a CX0..1256
K = (1256 - CX0) / (1256 - 24)
PURPLE = "#FFD500F9"

# ---- utilidades JavaScript (cada formula es independiente, por eso se repiten) ----
JS_FMT_LAP = ("function fl(v){ if (v === null || v === undefined) return '-:--.---'; const s = String(v);"
              " const m = s.match(/(\\d+):(\\d+):(\\d+(?:\\.\\d+)?)/); let sec;"
              " if (m) sec = (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]); else sec = parseFloat(s);"
              " if (!(sec > 0)) return '-:--.---'; const mm = Math.floor(sec / 60);"
              " const ss = (sec - mm * 60).toFixed(3).padStart(6, '0'); return mm + ':' + ss; }")
JS_NUM = "function num(v){ const x = parseFloat(v); return isNaN(x) ? null : x; }"


def jtext(name, l, t, w, h, size, body, align=0, bold=False, color=WHITE, color_body=None, bg_body=None):
    """Texto cuyo valor (y opcionalmente color) sale de JavaScript. `body` debe terminar en return."""
    it = text(name, l, t, w, h, size, align=align, bold=bold, color=color)
    b = {"Text": js(body)}
    if color_body:
        b["TextColor"] = js(color_body)
    if bg_body:
        b["BackgroundColor"] = js(bg_body)
    it["Bindings"] = b
    return it


def jrect(name, l, t, w, h, bg_body, radius=4, bg=PANEL):
    it = rect(name, l, t, w, h, bg=bg, radius=radius)
    it["Bindings"] = {"BackgroundColor": js(bg_body)}
    return it


def tab_bar(active, sids):
    """Barra lateral izquierda: un boton grande por pestana, lejos del borde superior (alli sale la barra del visor)."""
    it = [text("Pitwall titulo", 24, 24, SIDE_W, 40, 22, static="PITWALL", color=ACCENT, bold=True)]
    y0, gap = 72, 10
    bh = (700 - y0 - (len(TABS) - 1) * gap) / len(TABS)
    for i, name in enumerate(TABS):
        t = y0 + i * (bh + gap)
        on = i == active
        it.append(rect(f"Tab {name} bg", 24, t, SIDE_W, bh, bg=ACCENT if on else PANEL, radius=10))
        lbl = {"CLASIFICACION": "CLASIF."}.get(name, name)
        it.append(text(f"Tab {name}", 24, t, SIDE_W, bh, 22, static=lbl, bold=True,
                       color="#FF000000" if on else LABEL))
        if not on:
            it.append(goto_button(f"Tab {name} toque", 24, t, SIDE_W, bh, sids[i]))
    return it


def squeeze(items):
    """Comprime en horizontal el contenido de una pestana para dejar sitio a la barra lateral."""
    x0 = 24 * g.SX
    for it in items:
        if it.get("Image"):  # logos: se mueven con su centro, sin deformarse
            it["Left"] = CX0 * g.SX + (it["Left"] + it["Width"] / 2 - x0) * K - it["Width"] / 2
        else:
            it["Left"] = CX0 * g.SX + (it["Left"] - x0) * K
            it["Width"] = it["Width"] * K
    return items


# ---------------- FILAS DE PILOTO (comunes) ----------------
def header(cols, t):
    return [label(f"Cab {n}", l, t, w, n, align=a) for n, l, w, a in cols]


def license_cells(prefix, l, y, rh, pre):
    """Licencia en dos tonos (letra y SR) e iRating, con el mismo estilo que el relative."""
    lic = f"{pre} const s = String(driverlicencestring(p) || '').trim(); const c = s.charAt(0).toUpperCase();"
    ir = f"{pre} const r = parseFloat(driveriracingirating(p));"
    bg = json.dumps({k: v[0] for k, v in g.LICENSES.items()})
    ink = json.dumps({k: v[1] for k, v in g.LICENSES.items()})
    top, h = y + (rh - 28) / 2, 28

    has = f"{pre.replace('return ' + chr(39) * 2, 'return false')} return String(driverlicencestring(p) || '').trim() !== '';"
    sr_bg = rect(prefix + " sr bg", l, top, 82, h, bg="#FF2A323D", radius=4)
    sr_bg["Bindings"] = {"Visible": js(has)}
    lic_bg = jrect(prefix + " lic bg", l, top, 26, h, f"{lic} return ({bg})[c] || '#FF2A323D';", bg="#00000000")
    lic_bg["Bindings"]["Visible"] = js(has)
    return [sr_bg, lic_bg,
            jtext(prefix + " lic", l, top, 26, h, 18, f"{lic} return c;", align=1, bold=True,
                  color_body=f"{lic} return ({ink})[c] || '{WHITE}';"),
            jtext(prefix + " sr", l + 26, top, 56, h, 18,
                  f"{lic} const m = s.match(/\\d+(\\.\\d+)?/); return m ? m[0] : '';", align=1, bold=True),
            jtext(prefix + " ir", l + 90, y, 80, rh, 20,
                  f"{ir} return r > 0 ? (r / 1000).toFixed(1) + 'k' : '';", color="#FFC3CBD4")]


def driver_row(prefix, i, y, rh, pos_js, is_me_js, gap_js, cols, show_class=True):
    """Fila de piloto. pos_js: expresion JS que da la posicion de clasificacion (leaderboard)."""
    pre = f"{JS_FMT_LAP} {JS_NUM} const p = {pos_js}; const me = {is_me_js};"
    empty = "if (p === null || p === undefined || p < 1 || !driveravailable(p)) return '';"
    it = [jrect(f"{prefix} {i} bg", 24, y, 1232, rh,
                f"{pre} if (me) return '#FF0E3A44'; return '{PANEL}';"),
          jrect(f"{prefix} {i} clase", 24, y, 10, rh,
                f"{pre} if (p === null || p < 1) return '#00000000'; const c = drivercarclasscolor(p);"
                f" return c ? c : '#00000000';", radius=2, bg="#00000000")]
    cells = {
        "POS": f"{pre} {empty} return 'P' + p;",
        "CL": f"{pre} {empty} const c = driverclassposition(p); return c ? 'C' + c : '';",
        "#": f"{pre} {empty} const n = drivercarnumber(p); return n ? '#' + n : '';",
        "PILOTO": f"{pre} {empty} return me ? 'TU' : String(drivername(p) || '');",
        "ULTIMA": f"{pre} {empty} return fl(driverlastlap(p));",
        "MEJOR": f"{pre} {empty} return fl(driverbestlap(p));",
        "GAP": f"{pre} {empty} {gap_js}",
    }
    for n, l, w, a in cols:
        if n == "LIC / iR":
            it += license_cells(f"{prefix} {i}", l, y, rh, f"{pre} {empty}")
        if n == "MARCA":
            brand = (f"{g.JS_REL} const p = {pos_js}; const d = root.c.d;"
                     " return d && d.m && p > 0 ? d.m[p] || '' : '';")
            it += g.brand_logo(f"{prefix} {i} marca", l + 1, y + (rh - 34) / 2, 54, 34, brand)
        if n not in cells:
            continue
        color_body = None
        if n == "GAP":
            color_body = (f"{pre} if (me) return '{ACCENT}'; const s = String((function(){{ {gap_js} }})());"
                          f" return s.startsWith('-') ? '{RED}' : '{GREEN}';")
        elif n == "CL":
            color_body = f"{pre} if (p === null || p < 1) return '{LABEL}'; return drivercarclasscolor(p) || '{LABEL}';"
        elif n == "#":
            color_body = f"{pre} return me ? '{ACCENT}' : '{LABEL}';"
        elif n == "MEJOR":
            color_body = f"{pre} return '{PURPLE}';"
        else:
            color_body = f"{pre} return me ? '{ACCENT}' : '{WHITE}';"
        it.append(jtext(f"{prefix} {i} {n}", l, y, w, rh, 24, cells[n], align=a,
                        bold=n in ("POS", "GAP", "PILOTO"), color_body=color_body))
    return it


# ---------------- CLASIFICACION ----------------
STD_COLS = [("POS", 40, 70, 0), ("CL", 110, 70, 0), ("#", 180, 80, 0), ("MARCA", 262, 52, 1), ("PILOTO", 324, 316, 0),
            ("LIC / iR", 640, 170, 0), ("ULTIMA", 810, 150, 2), ("MEJOR", 960, 150, 2), ("GAP", 1110, 146, 2)]


def tab_standings():
    it = header(STD_COLS, TOP)
    n = 11
    rh = (700 - (TOP + 32) - (n - 1) * 4) / n
    win = (f"const me0 = getplayerleaderboardposition(); const tot = parseInt($prop('{G}OpponentsCount')) || 0;"
           f" const st = me0 > 0 ? Math.max(1, Math.min(me0 - 5, tot - {n - 1})) : 1;")
    for i in range(n):
        y = TOP + 32 + i * (rh + 4)
        pos = f"(function(){{ {win} return st + {i}; }})()"
        me = "(p === getplayerleaderboardposition())"
        gap = ("if (p === 1) return 'LIDER'; const v = num(drivergaptoleader(p)); if (v === null) return '';"
               " return '+' + v.toFixed(1);")
        it += driver_row("Std", i, y, rh, pos, me, gap, STD_COLS)
    return it


# ---------------- VUELTAS ----------------
def tab_laps():
    it = []
    # ultimas 5 vueltas con delta frente a la mejor y barra visual
    it.append(rect("Hist bg", 24, TOP, 620, 700 - TOP))
    it.append(text("Hist titulo", 40, TOP + 8, 400, 34, 22, static="ULTIMAS VUELTAS", color=ACCENT,
                   bold=True, align=0))
    rh = (700 - TOP - 62 - 4 * 8) / 5
    # JS comun: segundos de una vuelta y referencia = mejor vuelta (o la mas rapida de las 5)
    secs = ("function secs(v){ if (v === null || v === undefined) return 0; const m = String(v).match(/(\\d+):(\\d+):(\\d+(?:\\.\\d+)?)/);"
            " return m ? (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]) : (parseFloat(v) || 0); }"
            f" const laps = [0,1,2,3,4].map(k => secs($prop('{P}PreviousLap_0' + k)));"
            f" const valid = laps.filter(x => x > 0); let ref = secs($prop('{G}BestLapTime'));"
            " if (!(ref > 0) && valid.length) ref = Math.min(...valid);")
    def col(i):
        return (f"{secs} const t = laps[{i}]; if (!(t > 0) || !(ref > 0)) return '{LABEL}'; const d = t - ref;"
                f" return d <= 0.0005 ? '{PURPLE}' : d < 0.5 ? '{GREEN}' : d < 1.5 ? '{YELLOW}' : '{RED}';")
    for i in range(5):
        y = TOP + 50 + i * (rh + 8)
        it.append(rect(f"Hist {i} bg", 36, y, 596, rh, bg="#FF0B0E13", radius=6))
        it.append(text(f"Hist {i} n", 48, y, 80, rh, 22, static=f"V-{i + 1}", color=LABEL, align=0))
        it.append(jtext(f"Hist {i} t", 120, y, 220, rh, 40,
                        f"{JS_FMT_LAP} return fl($prop('{P}PreviousLap_0{i}'));", bold=True))
        it.append(jtext(f"Hist {i} d", 340, y, 130, rh, 30,
                        f"{secs} const t = laps[{i}]; if (!(t > 0) || !(ref > 0)) return ''; const d = t - ref;"
                        " return d <= 0.0005 ? 'MEJOR' : '+' + d.toFixed(3);",
                        align=2, bold=True, color_body=col(i)))
        # barra: cuanto mas larga, mas lejos de la referencia (hasta 2 s)
        bar = jrect(f"Hist {i} barra", 484, y + rh / 2 - 8, 136, 16, col(i))
        bar["Bindings"]["Width"] = js(f"{secs} const t = laps[{i}]; if (!(t > 0) || !(ref > 0)) return 0;"
                                      f" return (8 + 128 * Math.min(1, Math.max(0, (t - ref) / 2))) * {g.SX * K};")
        it.append(bar)
    # sectores
    it.append(rect("Sec bg", 654, TOP, 602, 250))
    it.append(text("Sec titulo", 670, TOP + 8, 400, 34, 22, static="SECTORES (ULTIMA / MEJOR)", color=ACCENT,
                   bold=True, align=0))
    cw = 190
    sec_js = ("function secs(v){ if (v === null || v === undefined) return 0; const m = String(v).match(/(\\d+):(\\d+):(\\d+(?:\\.\\d+)?)/);"
              " return m ? (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]) : (parseFloat(v) || 0); }")
    for s in (1, 2, 3):
        l = 670 + (s - 1) * (cw + 8)
        pre = (f"{sec_js} const last = secs($prop('{G}Sector{s}LastLapTime'));"
               f" const best = secs($prop('{G}Sector{s}BestLapTime'));")
        it.append(rect(f"S{s} bg", l, TOP + 48, cw, 190, bg="#FF0B0E13", radius=6))
        it.append(label(f"S{s} lbl", l, TOP + 54, cw, f"S{s}"))
        it.append(jtext(f"S{s} ult", l, TOP + 84, cw, 54, 36,
                        f"{pre} return last > 0 ? last.toFixed(3) : '--.---';", align=1, bold=True,
                        color_body=f"{pre} return (last > 0 && best > 0 && last <= best) ? '{PURPLE}' : '{WHITE}';"))
        it.append(jtext(f"S{s} mej", l, TOP + 138, cw, 40, 24,
                        f"{pre} return best > 0 ? best.toFixed(3) : '--.---';", align=1, color=PURPLE))
        it.append(jtext(f"S{s} dif", l, TOP + 180, cw, 44, 24,
                        f"{pre} if (!(last > 0) || !(best > 0)) return ''; const d = last - best;"
                        " return (d > 0 ? '+' : '') + d.toFixed(3);", align=1, bold=True,
                        color_body=f"{pre} return (last - best) <= 0 ? '{GREEN}' : '{RED}';"))
    it += lap_telemetry(654, TOP + 260, 602, 700 - TOP - 260)
    return it


def f(expr):
    return g.f(expr)


# ---------------- SESION ----------------
def tab_session():
    it = []
    cw, ch = (1232 - 3 * 10) / 4, (700 - TOP - 2 * 10) / 3
    best_sess = (f"{JS_FMT_LAP} const p = $prop('{G}BestLapOpponentPosition'); if (!p || p < 1) return '-:--.---';"
                 f" return fl(driverbestlap(p));")
    cells = [
        ("CIRCUITO", f"isnull([{G}TrackName],'--')", None, 18),
        ("SESION", f"isnull([{G}SessionTypeName],'--')", None, 34),
        ("TIEMPO RESTANTE", f"format(isnull([{G}SessionTimeLeft],'00:00:00'), 'hh\\\\:mm\\\\:ss')", None, 44),
        ("POSICION", f"'P' + format(isnull([{G}Position],0),'0') + '/' + format(isnull([{G}OpponentsCount],0),'0')",
         None, 50),
        ("PISTA", f"if(isnull([{G}RoadTemperature],0) = 0, '--', format([{G}RoadTemperature],'0.0') + ' C')", None, 50),
        ("AIRE", f"if(isnull([{G}AirTemperature],0) = 0, '--', format([{G}AirTemperature],'0.0') + ' C')", None, 50),
        ("MI MEJOR", None, "SessionBestTime", 46),
        ("MEJOR SESION", "JS", best_sess, 46),
        ("COMBUSTIBLE", f"format({FUEL},'0.0') + ' L'", None, 50),
        ("CONSUMO / VUELTA", f"if({LPL} <= 0, '--', format({LPL},'0.00') + ' L')", None, 50),
        ("VUELTAS CON FUEL", f"if(isnull([{C}Fuel_RemainingLaps],0) <= 0, '--', format([{C}Fuel_RemainingLaps],'0.0'))",
         None, 50),
        ("REPOSTAR (+1 V)", f"if({LPL} <= 0, '--', if({FUEL_NEEDED} <= 0, 'NO', format({FUEL_NEEDED},'0.0') + ' L'))",
         None, 50),
    ]
    for i, (lab, expr, extra, size) in enumerate(cells):
        l, t = 24 + (i % 4) * (cw + 10), TOP + (i // 4) * (ch + 10)
        if expr == "JS":
            it += [rect(f"Ses {i} bg", l, t, cw, ch), label(f"Ses {i} lbl", l, t + 8, cw, lab),
                   jtext(f"Ses {i}", l, t + 40, cw, ch - 50, size, extra, align=1, bold=True, color=PURPLE)]
        elif expr is None:
            it += [rect(f"Ses {i} bg", l, t, cw, ch), label(f"Ses {i} lbl", l, t + 8, cw, lab),
                   text(f"Ses {i}", l, t + 40, cw, ch - 50, size, bold=True, static="-:--.---",
                        behavior=laptime_behavior(extra))]
        else:
            it += cell(f"Ses {i}", l, t, cw, ch, lab, expr, size=size)
    return it


# ---- telemetria de vuelta completa (la graba la variable 'apxrec' del dashboard) ----
NBINS = 100
JS_LOAD = ("const s = $prop('variable.apxrec'); if (!root.c || root.c.k !== s) { let d = null;"
           " try { d = s ? JSON.parse(s) : null; } catch (e) {} if (d && !d.l) d = null; let vm = 0;"
           " if (d) { [d.l, d.b].forEach(x => { if (x) x.s.forEach(v => { if (v > vm) vm = v; }); }); }"
           " root.c = { k: s, d: d, vm: vm || 1 }; } const d = root.c.d, vm = root.c.vm;")


def bin_rect(name, l, t, w, h, color, top_js, height_js, visible_js):
    it = rect(name, l, t, w, h, bg=color, radius=0)
    it["Bindings"] = {"Top": js(f"{JS_LOAD} {top_js}"), "Visible": js(f"{JS_LOAD} {visible_js}")}
    if height_js:
        it["Bindings"]["Height"] = js(f"{JS_LOAD} {height_js}")
    it["MinimumRefreshIntervalMS"] = 1000.0
    return it


def lap_telemetry(l, t, w, h):
    it = [rect("VT bg", l, t, w, h)]
    it.append(text("VT titulo", l + 16, t + 6, 300, 30, 20, static="TELEMETRIA DE VUELTA", color=ACCENT,
                   bold=True, align=0))
    it.append(jtext("VT ultima", l + 300, t + 6, 140, 30, 18,
                    f"{JS_FMT_LAP} {JS_LOAD} return d && d.lt ? 'ULT ' + fl(d.lt) : 'ULTIMA';", align=2, color=WHITE))
    it.append(jtext("VT mejor", l + 446, t + 6, 140, 30, 18,
                    f"{JS_FMT_LAP} {JS_LOAD} return d && d.bt ? 'MEJ ' + fl(d.bt) : 'MEJOR';", align=2, color=PURPLE))
    x0, gw = l + 12, w - 24
    st, sh = t + 40, 170                  # carril de velocidad
    pt, ph = st + sh + 22, h - (sh + 22) - 52   # carril de pedales
    mid = pt + ph / 2
    it.append(text("VT vel lbl", x0, st - 2, 200, 20, 14, static="VELOCIDAD", color=LABEL, align=0))
    it.append(rect("VT vel base", x0, st + sh, gw, 1, bg="#FF2A2F36", radius=0))
    it.append(text("VT ped lbl", x0, pt - 20, 400, 20, 14, static="ACELERADOR (arriba) / FRENO (abajo) - ULTIMA",
                   color=LABEL, align=0))
    it.append(rect("VT ped mid", x0, mid, gw, 1, bg="#FF2A2F36", radius=0))
    bw = gw / NBINS
    half = ph / 2 - 2
    for i in range(NBINS):
        x = x0 + i * bw
        for ser, col in (("b", PURPLE), ("l", WHITE)):
            it.append(bin_rect(f"VT {ser} {i}", x, st, max(2, bw - 1), 4, col,
                               f"return {st + sh - 4} - d.{ser}.s[{i}] / vm * {sh - 4};", None,
                               f"return !!(d && d.{ser} && d.{ser}.s[{i}] >= 0);"))
        it.append(bin_rect(f"VT acel {i}", x, mid - 1, max(2, bw - 1), 1, GREEN,
                           f"return {mid} - Math.max(1, d.l.t[{i}] / 100 * {half});",
                           f"return Math.max(1, d.l.t[{i}] / 100 * {half});",
                           f"return !!(d && d.l && d.l.t[{i}] > 0);"))
        it.append(bin_rect(f"VT freno {i}", x, mid + 1, max(2, bw - 1), 1, RED,
                           f"return {mid + 1};",
                           f"return Math.max(1, d.l.b[{i}] / 100 * {half});",
                           f"return !!(d && d.l && d.l.b[{i}] > 0);"))
    vac = text("VT vacio", l, t + 40, w, h - 60, 22, static="Completa una vuelta para ver la telemetria",
               color=LABEL, bg=PANEL)
    vac["Bindings"] = {"Visible": js(f"{JS_LOAD} return !d;")}
    it.append(vac)
    it.append(text("VT pie", x0, t + h - 30, gw, 24, 14, color=LABEL, align=0,
                   static="SALIDA  ->  posicion en el circuito  ->  META"))
    return it


# ---------------- INGENIERO ----------------
# Lee el analisis 'e' que calcula la grabadora al cerrar cada vuelta (curvas ordenadas por perdida).
JS_ING = ("const s = $prop('variable.apxrec'); if (!root.e || root.e.k !== s) { let d = null;"
          " try { d = s ? JSON.parse(s) : null; } catch (x) {} root.e = { k: s, e: d && d.e ? d.e : null, st: d && d.st || '' }; }"
          " const e = root.e.e;")
ING_COLS = [("CURVA", 40, 100, 0), ("PERDIDA", 140, 130, 2), ("V MIN", 280, 150, 2), ("FRENADA", 440, 130, 2),
            ("GAS", 580, 110, 2), ("ABS", 700, 90, 2), ("TC", 800, 90, 2), ("CONSEJO", 910, 346, 0)]
ING_ROWS = 9


def ijtext(name, l, t, w, h, size, body, **kw):
    """jtext con el analisis cargado en `e` (color_body debe traer ya su propio prefijo)."""
    it = jtext(name, l, t, w, h, size, f"{JS_FMT_LAP} {JS_ING} {body}", **kw)
    it["MinimumRefreshIntervalMS"] = 1000.0
    return it


def tab_engineer():
    it = []
    cw, ch = (1232 - 5 * 10) / 6, 96
    sgn = "function sg(v, d){ return (v > 0 ? '+' : '') + v.toFixed(d); }"
    pct_col = (lambda v, hi, mid: f"return {v} >= {hi} ? '{RED}' : {v} >= {mid} ? '{YELLOW}' : '{WHITE}';")
    cells = [
        ("REFERENCIA", "return e && e.rt ? fl(e.rt) : '-:--.---';", f"return '{PURPLE}';"),
        ("ULTIMA", "return e ? fl(e.lt) : '-:--.---';", None),
        ("DELTA", f"{sgn} return e && e.rt ? sg(e.lt - e.rt, 3) : '--';",
         f"return !e || !e.rt ? '{WHITE}' : e.lt <= e.rt ? '{GREEN}' : '{RED}';"),
        ("ABS EN FRENADA", "return e ? e.ab + '%' : '--';", "if (!e) return '" + WHITE + "'; " + pct_col("e.ab", 40, 20)),
        ("TC EN SALIDA", "return e ? e.tc + '%' : '--';", "if (!e) return '" + WHITE + "'; " + pct_col("e.tc", 30, 15)),
        ("CURVAS", "return e ? String(e.n) : '--';", None),
    ]
    dyn = {
        "REFERENCIA": ("return e && e.rt && !e.rv ? 'REF. NO VALIDA' : 'REFERENCIA';",
                       f"return e && e.rt && !e.rv ? '{YELLOW}' : '{LABEL}';"),
        "ULTIMA": ("return e && !e.lv ? 'NO VALIDA' + (e.why && e.why !== 'SIN TIEMPO' ? ' ' + e.why : '') : 'ULTIMA';",
                   f"return e && !e.lv ? '{RED}' : '{LABEL}';"),
    }
    for i, (lab, body, col) in enumerate(cells):
        l = 24 + i * (cw + 10)
        lbl = label(f"Ing {i} lbl", l, TOP + 6, cw, lab)
        if lab in dyn:     # etiqueta que avisa si la vuelta no es valida
            txt, col_l = dyn[lab]
            lbl = ijtext(f"Ing {i} lbl", l, TOP + 6, cw, 30, 20 if lab == "REFERENCIA" else 18, txt, align=1,
                         color=LABEL, color_body=f"{JS_FMT_LAP} {JS_ING} {col_l}")
        it += [rect(f"Ing {i} bg", l, TOP, cw, ch), lbl,
               ijtext(f"Ing {i}", l, TOP + 36, cw, ch - 42, 34, body, align=1, bold=True,
                      color_body=f"{JS_FMT_LAP} {JS_ING} {col}" if col else None)]
    # tabla de curvas (de la que mas tiempo pierde a la que menos)
    t0 = TOP + ch + 10
    it.append(rect("Ing tabla bg", 24, t0, 1232, 700 - t0))
    it += header(ING_COLS, t0 + 4)
    y0 = t0 + 36
    rh = (700 - y0 - 6 - (ING_ROWS - 1) * 4) / ING_ROWS
    for r in range(ING_ROWS):
        y = y0 + r * (rh + 4)
        pre = f"{sgn} const c = e && e.c[{r}]; if (!c) return '';"
        cpre = f"{sgn} const c = e && e.c[{r}]; if (!c) return '{WHITE}';"
        it.append(rect(f"Ing f{r} bg", 32, y, 1216, rh, bg="#FF0B0E13", radius=6))
        cells = {
            "CURVA": (f"{pre} return 'C' + c.k;", None),
            "PERDIDA": (f"{pre} return c.dt === null ? '--' : sg(c.dt, 2);",
                        f"{cpre} return c.dt === null ? '{LABEL}' : c.dt > 0.05 ? '{RED}' : c.dt < -0.05 ? '{GREEN}' : '{WHITE}';"),
            "V MIN": (f"{pre} return c.vr === null ? c.vl + '' : c.vl + ' ' + sg(c.vl - c.vr, 0);",
                      f"{cpre} return c.vr === null ? '{WHITE}' : c.vl - c.vr <= -2 ? '{RED}' : c.vl - c.vr >= 2 ? '{GREEN}' : '{WHITE}';"),
            "FRENADA": (f"{pre} return c.bd === null ? '--' : sg(c.bd, 0) + 'm';", None),
            "GAS": (f"{pre} return c.td === null ? '--' : sg(c.td, 0) + 'm';",
                    f"{cpre} return c.td !== null && c.td >= 10 ? '{RED}' : '{WHITE}';"),
            "ABS": (f"{pre} return c.ab + '%';", f"{cpre} " + pct_col("c.ab", 40, 20)),
            "TC": (f"{pre} return c.tc + '%';", f"{cpre} " + pct_col("c.tc", 30, 15)),
            "CONSEJO": (f"{pre} return c.m;",
                        f"{cpre} return c.m === 'OK' || c.m.startsWith('Ganas') ? '{GREEN}' : '{YELLOW}';"),
        }
        for n, l, w, a in ING_COLS:
            body, col = cells[n]
            it.append(ijtext(f"Ing f{r} {n}", l, y, w, rh, 18 if n == "CONSEJO" else 24, body, align=a,
                             bold=n in ("CURVA", "PERDIDA"), color=ACCENT if n == "CURVA" else WHITE,
                             color_body=f"{JS_FMT_LAP} {JS_ING} {col}" if col else None))
    # sin analisis todavia: dice que esta haciendo la grabadora o por que descarto la ultima vuelta
    vac = ijtext("Ing vacio", 24, t0, 1232, 700 - t0, 22,
                 "return root.e.st || 'Completa una vuelta para el analisis (dos para comparar con tu referencia)';",
                 color=LABEL, align=1)
    vac["BackgroundColor"] = PANEL
    vac["Bindings"]["Visible"] = js(f"{JS_ING} return !e;")
    it.append(vac)
    return it


# ---------------- METEO ----------------
# Lee las muestras que guarda la variable 'apxmet'. No hay prevision: los juegos no la publican.
JS_MET = ("const s = $prop('variable.apxmet'); if (!root.w || root.w.k !== s) { let d = null;"
          " try { d = s ? JSON.parse(s) : null; } catch (x) {} root.w = { k: s, d: d }; } const d = root.w.d;")
# como se escribe cada dato de una muestra x
MET_FMT = ("function v(k, x){ if (!x || x[k] === null || x[k] === undefined) return '--'; const n = x[k];"
           " if (k === 'air' || k === 'road') return n.toFixed(1) + ' C';"
           " if (k === 'rain' || k === 'hum') return Math.round(n * 100) + '%';"
           " if (k === 'wet') return ['--', 'SECA', 'CASI SECA', 'ALGO HUMEDA', 'HUMEDA', 'MOJADA', 'MUY MOJADA',"
           " 'INUNDADA'][n] || '--';"
           " if (k === 'sky') return ['DESPEJADO', 'POCAS NUBES', 'MUY NUBOSO', 'CUBIERTO'][n] || '--';"
           " if (k === 'decl') return n ? 'DE LLUVIA' : 'DE SECO';"
           " if (k === 'wind') { let t = Math.round(n * 3.6) + ' km/h'; if (x.dir !== null)"
           " t += ' ' + ['N', 'NE', 'E', 'SE', 'S', 'SO', 'O', 'NO'][((Math.round(x.dir / (Math.PI / 4)) % 8) + 8) % 8];"
           " return t; } return String(n); }")
MET_CELLS = [("AIRE", "air"), ("ASFALTO", "road"), ("LLUVIA", "rain"), ("ESTADO PISTA", "wet"),
             ("CIELO", "sky"), ("VIENTO", "wind"), ("HUMEDAD", "hum"), ("NEUMATICOS", "decl")]
MET_ROWS = [("ASFALTO", "road"), ("AIRE", "air"), ("LLUVIA", "rain"), ("ESTADO PISTA", "wet"), ("VIENTO", "wind")]
MET_COLS = [("AL ENTRAR", "ini", 300), ("HACE 20 MIN", "m20", 540), ("HACE 10 MIN", "m10", 780), ("AHORA", "now", 1020)]


def mtext(name, l, t, w, h, size, body, **kw):
    it = jtext(name, l, t, w, h, size, f"{JS_MET} {MET_FMT} {body}", **kw)
    it["MinimumRefreshIntervalMS"] = 1000.0
    return it


def tab_weather():
    it = []
    cw, ch = (1232 - 3 * 10) / 4, 128
    for i, (lab, k) in enumerate(MET_CELLS):
        l, t = 24 + (i % 4) * (cw + 10), TOP + (i // 4) * (ch + 10)
        it += [rect(f"Met {i} bg", l, t, cw, ch), label(f"Met {i} lbl", l, t + 8, cw, lab),
               mtext(f"Met {i}", l, t + 40, cw, ch - 48, 40, f"return v('{k}', d && d.now);", align=1, bold=True)]
    # evolucion medida durante la sesion
    t0 = TOP + 2 * (ch + 10)
    it.append(rect("Met tabla bg", 24, t0, 1232, 700 - t0))
    it.append(text("Met tabla titulo", 40, t0 + 6, 260, 30, 20, static="EVOLUCION", color=ACCENT,
                   bold=True, align=0))
    for n, key, l in MET_COLS:
        it.append(label(f"Met cab {key}", l, t0 + 6, 220, n))
    y0 = t0 + 40
    rh = (700 - y0 - 34 - (len(MET_ROWS) - 1) * 4) / len(MET_ROWS)
    for r, (lab, k) in enumerate(MET_ROWS):
        y = y0 + r * (rh + 4)
        it.append(rect(f"Met f{r} bg", 32, y, 1216, rh, bg="#FF0B0E13", radius=6))
        it.append(text(f"Met f{r} lbl", 48, y, 240, rh, 22, static=lab, color=LABEL, align=0))
        for n, key, l in MET_COLS:
            it.append(mtext(f"Met f{r} {key}", l, y, 220, rh, 26, f"return v('{k}', d && d.{key});", align=1,
                            bold=key == "now", color=WHITE if key == "now" else LABEL))
    it.append(text("Met pie", 40, 700 - 30, 1200, 24, 14, color=LABEL, align=0,
                   static="SIN PREVISION: el juego no la publica. Datos medidos durante la sesion."))
    return it


BUILDERS = [tab_standings, tab_laps, tab_session, tab_engineer, tab_weather]


def pitwall_screens(screen_fn, sids):
    """Devuelve las pantallas del pitwall (una por pestana); la primera es la que entra en la rotacion normal."""
    out = []
    for i, name in enumerate(TABS):
        items = squeeze(BUILDERS[i]()) + tab_bar(i, sids) + flag_overlay()
        out.append(screen_fn(f"Pitwall - {name.title()}", items, 1, sid=sids[i], ingame=(i == 0)))
    return out
