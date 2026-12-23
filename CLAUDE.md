# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Qué es

Apex Dash es un dashboard de SimHub (iRacing y AC EVO) para un móvil en horizontal (1600×720, 20:9). **No se edita en el editor de SimHub**: todo el `.djson` lo genera Python. El proyecto, el README, los comentarios y los mensajes de commit están en español.

## Comandos

```powershell
pip install pillow                 # única dependencia (iconos)
python generar_apex_dash.py        # genera en la carpeta actual
python generar_apex_dash.py "C:\Program Files (x86)\SimHub\DashTemplates"   # otra carpeta de salida
dotnet build plugin/ApexDashPlugin -c Release   # plugin de SimHub -> plugin/dist (versionado)
dotnet test plugin/ApexDash.Tests               # paridad entre el plugin y grabadora_vueltas.js
```

El dashboard no tiene tests ni linter (el plugin sí tiene tests). La única comprobación es que el script termine con `OK: ... (N elementos)` y, para cambios visuales, importar el `.simhubdash` en SimHub y verlo en `http://<IP-del-PC>:8888`.

Los artefactos generados **están versionados** (`Apex Dash/*.djson*` y `Apex Dash.simhubdash`): tras cambiar el código, regenera y commitea también la salida. Cada ejecución asigna UUID nuevos (`gid()`) a todos los elementos, así que el diff del `.djson` siempre es enorme; no es señal de error.

## Arquitectura

- **`generar_apex_dash.py`** es el núcleo: constantes (paleta, `FONT`, prefijos de propiedades `G`/`C`/`P` = `DataCorePlugin.GameData.`, `DataCorePlugin.Computed.`, `PersistantTrackerPlugin.`), fórmulas reutilizables (`FUEL`, `LPL`, `FUEL_NEEDED`, `DELTA`…), constructores de elementos (`base`, `rect`, `text`, `label`, `cell`, `chart`, `image`, `goto_button`) y las pantallas Carrera, Neumáticos y Estrategia. `build()` ensambla el dashboard, escribe el `.djson`, el `.metadata`, el zip `.djson.ressources` con los PNG, la portada `.djson.png` y el paquete `.simhubdash`.
- **`pitwall_apex.py`** importa de `generar_apex_dash` y define la pantalla Pitwall. Lo importa `build()` dentro de la función (evita la importación circular). Cada pestaña (`TABS`) es una pantalla independiente con una barra lateral de `goto_button`.
- **`espera_apex.py`** define la pantalla de espera, la única con `IdleScreen` (`IdleScreensIndexs` apunta a ella y va al final de la lista). Lee `ApexDashPlugin.Nombre` y `.Dorsal`; sin ellos muestra un reloj. Anima con JS y `Date.now()`; sus imágenes son blancas y SimHub las tiñe (`UseFillColor`/`FillColor`).
- **`tema_apex.py`** cambia en todas las pantallas `ACCENT` (y el fondo de fila resaltada) por `ApexDashPlugin.Color`/`.ColorOscuro`, nulas sin plugin. Usa `ACCENT` para el acento y se tematiza solo. Los colores están en `plugin/ApexDashPlugin/Core/Temas.cs`.
- **`iconos_apex.py`** dibuja los iconos con Pillow en memoria (128 px, sobremuestreo ×4); `build()` los incrusta.
- **`portada_apex.py`** dibuja con Pillow la portada minimalista (solo el logo: APEX encima de DASH) (`Apex Dash.djson.png`, la imagen que SimHub muestra en la lista de dashboards). Usa Cousine de `SimHub\DashFonts` si está instalado y, si no, Consolas o DejaVu Sans Mono.
- **`grabadora_vueltas.js`** no es un archivo que cargue SimHub: `build()` lee su texto y lo mete como variable del dashboard `apxrec` (JS, se evalúa en todas las pantallas). Graba la vuelta en `M` = 400 tramos (velocidad, pedales, tiempo de paso, ABS/TC), guarda estado en `root.r` y cronometra cada vuelta (cruce de meta interpolado, para no depender de que el juego dé tiempo a las vueltas invalidadas) y devuelve un JSON `{l, b, lt, bt, lv, bv, e}`: última y referencia (mejor válida o, si no hay, mejor no válida) reducidas a 100 tramos (gráficos de telemetría del Pitwall) y `e`, el análisis por curvas que lee la pestaña Ingeniero (se calcula una vez por vuelta, al conocerse `LastLapTime`).
- **`avisos_ajustes.js`** se incrusta igual, como variable `apxadj`: detecta cambios de TC, ABS, BB y MAP y durante `AVISO_MS` devuelve `AJUSTE|valor|sentido` (si no, `''`). La leen `adjust_popup()` y `adjust_highlight()` en Carrera.
- **`meteo_sesion.js`**: variable `apxmet`; muestrea cada minuto las condiciones actuales y devuelve `{now, ini, m10, m20}` para la pestaña Meteo del Pitwall. No hay previsión: ni el SDK de iRacing ni AC EVO la publican.
- **`relative_pilotos.js`**: variable `apxrel`; devuelve `{me, DriverAhead_00, …}` con dorsal, licencia, SR, iRating y bandera (negra, DQ o avería) de los siete coches del relative (`left_relative()`), para recorrer la parrilla una sola vez. También reconoce la marca de cada coche (tabla `MARCAS`, sobre `drivercarname`) para el relative y la clasificación.
- **`logos_apex.py`** recorta los PNG de `logos/` y `build()` los incrusta como `apex_marca_<marca>`. `brand_logo()` pone un elemento por marca y hueco y solo muestra el que toca. Para una marca nueva: PNG en `logos/` y su línea en `MARCAS`.
- **`plugin/`**: plugin opcional de SimHub (C#, net48). `ApexDashPlugin/Core` es la versión C# de `grabadora_vueltas.js` y no depende de SimHub; `ApexDashPlugin.cs` lo alimenta y publica `ApexDashPlugin.VueltaJson` con el mismo JSON que `apxrec`. Si esa propiedad tiene valor, `grabadora_vueltas.js` la devuelve tal cual; si es null, graba él. Las reglas están duplicadas: un cambio en uno hay que llevarlo al otro, y `ApexDash.Tests` lo comprueba ejecutando el JS con el Jint de SimHub. La excepción es la referencia guardada, que solo existe en el plugin: `AlmacenReferencias` conserva en `PluginsData/Common/ApexDash/Referencias` la mejor vuelta válida por juego, circuito, coche y seco/mojado (sin almacén, `GrabadoraVueltas` se comporta como el JS). `HistorialVueltas` añade una línea JSON por vuelta en `ApexDash/Historial` y de ahí sale el consumo habitual, que solo se ve en el panel: el dashboard usa el de SimHub, que ya lo recuerda por circuito y coche. `PanelAjustes.xaml` es el panel de SimHub (pestañas General y Pantalla de Carrera; las imágenes de las vistas las genera `capturas_apex.py` a partir de `docs/img` en `ApexDashPlugin/Capturas`, versionadas) y `Ajustes.cs`, lo que guarda. Si cambia lo que se guarda (`VueltaCerrada`, `Grafico`, `M`, `N`), sube `Version` en ese archivo.

### Sistema de coordenadas (importante)

- Se diseña en **1280×720** (`W, H`). `base()` multiplica `Left` y `Width` por `SX = OUT_W / W`; alturas y tamaños de letra **no** se escalan. Pasa siempre coordenadas de diseño a los constructores.
- Carrera se diseña con la fila superior en y 64..174 y el resto en 184..700; `remap_race_rows()` lo reubica después (fila superior de alto `TOP_ROW`), reescalando también fuentes e iconos.
- Las pestañas del Pitwall se diseñan en x 24..1256 y `squeeze()` las comprime a `CX0..1256` para dejar sitio a la barra lateral (opera sobre valores ya multiplicados por `SX`).

### Fórmulas de enlace

- `f(expr)` → fórmula NCalc de SimHub (`isnull(...)`, `format(...)`, `if(...)`, `[Propiedad]`).
- `js(body)` → fórmula JavaScript (`$prop('...')`, el cuerpo termina en `return`). En el Pitwall, `jtext`/`jrect` envuelven esto. Cada fórmula JS es independiente, por eso utilidades como `JS_FMT_LAP` o `JS_NUM` se concatenan en cada una.
- Los colores son ARGB `#AARRGGBB`.

### Pantallas y navegación

- Carrera, Qualy y Práctica ocupan el mismo sitio de la rotación: `only_in()` les pone `ScreenEnabledExpression` según `SessionTypeName` y los interruptores del plugin (`ApexDashPlugin.PantallaQualy`/`.PantallaPractica`; sin plugin, la Carrera fija). Comparten `top_blocks()`, `gear_block()` y `bottom_row()`.
- Rotación con los botones de página de SimHub: Carrera/Qualy/Práctica, Pitwall (Clasificación), Neumáticos, Estrategia (índices 0–6 en `InGameScreensIndexs` de la metadata). En reposo solo se muestra la pantalla de espera.
- Sin plugin, Carrera tiene una pantalla por cada combinación de posición de sus dos paneles táctiles (`LEFT_VIEWS`, `RIGHT_VIEWS`) y el toque navega. Con plugin hay una sola pantalla por tipo de sesión (`session_screen()`), con todas las vistas en los dos paneles (`plugin_panel`), visibles según `ApexDashPlugin.Vista_<pantalla>_<lado>`; el toque lanza la acción `Siguiente_…`. Una vista nueva va en `LEFT_VIEWS`/`RIGHT_VIEWS`/`EXTRA_VIEWS`, necesita su clave en `Core/Paneles.cs` y su captura en `capturas_apex.py`, y sus `Visible` deben ser JS (`show_if` los combina). Esas pantallas fijas y las demás pestañas del Pitwall son pantallas extra al final de la lista, con `ingame=False`, a las que se llega tocando (`goto_button` con `ScreenId`). Al añadir pantallas a la rotación, actualiza los índices de la metadata en `build()`.
- `relatives()` en `generar_apex_dash.py` ya no se usa (lo sustituyó el Pitwall); el comentario de cabecera del archivo está desactualizado en eso.

### Ajustes habituales

`OUT_W` para otra resolución, la paleta al principio de `generar_apex_dash.py`, fuente `Cousine`.
