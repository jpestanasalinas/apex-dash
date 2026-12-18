# Pantalla PITWALL de Apex Dash: pestañas táctiles RELATIVE, CLASIFICACION, VUELTAS y SESION.
# Cada pestaña es una pantalla; la barra superior salta entre ellas.
import generar_apex_dash as g
from generar_apex_dash import (G, C, P, PANEL, LABEL, WHITE, ACCENT, GREEN, RED, YELLOW,
                               rect, text, label, cell, chart, js, goto_button, flag_frame, laptime_behavior,
                               FUEL, LPL, FUEL_NEEDED, LAPS_LEFT_RACE)

TABS = ["RELATIVE", "CLASIFICACION", "VUELTAS", "SESION"]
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
    """Barra lateral izquierda: 4 botones grandes, lejos del borde superior (alli sale la barra del visor)."""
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
        it["Left"] = CX0 * g.SX + (it["Left"] - x0) * K
        it["Width"] = it["Width"] * K
    return items


# ---------------- RELATIVE ----------------
REL_COLS = [("POS", 40, 70, 0), ("CL", 110, 70, 0), ("#", 180, 80, 0), ("PILOTO", 260, 380, 0),
            ("LIC / iR", 640, 170, 0), ("ULTIMA", 810, 150, 2), ("MEJOR", 960, 150, 2), ("GAP", 1110, 146, 2)]


def header(cols, t):
    return [label(f"Cab {n}", l, t, w, n, align=a) for n, l, w, a in cols]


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
        "LIC / iR": f"{pre} {empty} const l = driverlicencestring(p) || ''; const r = driveriracingirating(p);"
                    f" return (l + (r ? '  ' + (r >= 1000 ? (r / 1000).toFixed(1) + 'k' : r) : '')).trim();",
        "ULTIMA": f"{pre} {empty} return fl(driverlastlap(p));",
        "MEJOR": f"{pre} {empty} return fl(driverbestlap(p));",
        "GAP": f"{pre} {empty} {gap_js}",
    }
    for n, l, w, a in cols:
        if n not in cells:
            continue
        color_body = None
        if n == "GAP":
            color_body = (f"{pre} if (me) return '{ACCENT}'; const s = String((function(){{ {gap_js} }})());"
                          f" return s.startsWith('-') ? '{RED}' : '{GREEN}';")
        elif n == "CL":
            color_body = f"{pre} if (p === null || p < 1) return '{LABEL}'; return drivercarclasscolor(p) || '{LABEL}';"
        elif n in ("#", "LIC / iR"):
            color_body = f"{pre} return me ? '{ACCENT}' : '{LABEL}';"
        elif n == "MEJOR":
            color_body = f"{pre} return '{PURPLE}';"
        else:
            color_body = f"{pre} return me ? '{ACCENT}' : '{WHITE}';"
        it.append(jtext(f"{prefix} {i} {n}", l, y, w, rh, 24, cells[n], align=a,
                        bold=n in ("POS", "GAP", "PILOTO"), color_body=color_body))
    return it


def tab_relative():
    it = header(REL_COLS, TOP)
    offs = list(range(5, -6, -1))       # SimHub: +k = k coches delante, -k = detras. Arriba los de delante
    rh = (700 - (TOP + 32) - (len(offs) - 1) * 4) / len(offs)
    for i, k in enumerate(offs):
        y = TOP + 32 + i * (rh + 4)
        if k == 0:
            pos, me = "getplayerleaderboardposition()", "true"
            gap = "return '';"
        else:
            pos, me = f"getopponentleaderboardposition_aheadbehind({k})", "false"
            # delante: '-x.x' (rojo), detras: '+x.x' (verde). Si el juego no da el gap en tiempo,
            # se estima con la distancia en pista y tu velocidad; parado se muestra en metros.
            gap = ("const dist = num(driverrelativedistancetoplayer(p)); let v = num(driverrelativegaptoplayer(p));"
                   f" const ahead = {'true' if k > 0 else 'false'}; const sg = ahead ? '-' : '+';"
                   f" if (v === null || v === 0) {{ const spd = num($prop('{G}SpeedKmh')) || 0;"
                   " if (dist === null) return ''; if (spd > 20) v = Math.abs(dist) / (spd / 3.6);"
                   " else return sg + Math.round(Math.abs(dist)) + 'm'; }"
                   " return sg + Math.abs(v).toFixed(1);")
        it += driver_row("Rel", i, y, rh, pos, me, gap, REL_COLS)
    return it


# ---------------- CLASIFICACION ----------------
STD_COLS = [("POS", 40, 70, 0), ("CL", 110, 70, 0), ("#", 180, 80, 0), ("PILOTO", 260, 380, 0),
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
           " try { d = s ? JSON.parse(s) : null; } catch (e) {} let vm = 0;"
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


BUILDERS = [tab_relative, tab_standings, tab_laps, tab_session]


def pitwall_screens(screen_fn, sids):
    """Devuelve las 4 pantallas del pitwall; la primera es la que entra en la rotacion normal."""
    out = []
    for i, name in enumerate(TABS):
        items = flag_frame() + squeeze(BUILDERS[i]()) + tab_bar(i, sids)
        out.append(screen_fn(f"Pitwall - {name.title()}", items, 1, sid=sids[i], ingame=(i == 0)))
    return out
