# Color de tema: el acento del dashboard pasa a salir de ApexDashPlugin.Color (lo elige el usuario en el
# panel del plugin). Sin plugin, o con el tema original, la propiedad es nula y queda el cian de siempre.
from generar_apex_dash import ACCENT, js

# (color de serie, propiedad que lo sustituye); el segundo es el fondo de las filas resaltadas
COLORES = ((ACCENT, "ApexDashPlugin.Color"), ("#FF0E3A44", "ApexDashPlugin.ColorOscuro"))


def color_js(color=ACCENT, prop="ApexDashPlugin.Color"):
    return f"($prop('{prop}') || '{color}')"


def aplicar(screens):
    """Cambia cada color fijo o dentro de una formula por el del tema."""
    for s in screens:
        for it in s["Items"]:
            bindings = it.get("Bindings", {})
            for color, prop in COLORES:
                for b in bindings.values():
                    formula = b.get("Formula")
                    if not formula or f"'{color}'" not in formula["Expression"]:
                        continue
                    nuevo = (color_js(color, prop) if formula.get("Interpreter") == 1
                             else f"isnull([{prop}], '{color}')")
                    formula["Expression"] = formula["Expression"].replace(f"'{color}'", nuevo)
                for key, value in list(it.items()):
                    if value == color and key.endswith("Color") and key not in bindings:
                        it.setdefault("Bindings", {})[key] = js(f"return {color_js(color, prop)};")
                        bindings = it["Bindings"]
