# Apex Dash

Dashboard propio para [SimHub](https://www.simhubdash.com/), pensado para **iRacing** y **AC EVO** y para usarse en un móvil en horizontal (1600×720, formato 20:9).

El dashboard no se edita a mano en el editor de SimHub: lo genera un script de Python, que crea el `.djson` y el paquete `.simhubdash` listo para importar.

![Pantalla Carrera](docs/img/carrera.png)

> Las capturas están hechas sin juego en marcha, por eso los valores aparecen vacíos (`--`, `0`). Las excepciones son el relative y la clasificación, dibujados con datos inventados.

## Pantallas

Las cuatro pantallas principales (Carrera, Pitwall, Neumáticos y Estrategia) rotan con los botones de página de SimHub. Las subpantallas se abren tocando el propio dashboard. Con el plugin, el sitio de Carrera lo ocupa Qualy o Práctica según la sesión.

### Espera

Es lo único que se muestra mientras no hay juego en marcha; un toque abre Carrera.

- Con el [plugin](#plugin-de-simhub-opcional) y tu **nombre o dorsal** puestos en su panel, sale una presentación de piloto con haces de velocidad y el dorsal dejando una estela, en tu color de tema.
- Sin plugin, o con los dos campos vacíos, un reloj con la fecha.

### Carrera

La pantalla principal durante la conducción.

- **Fila superior:** iconos de estado del coche (luces, limpiaparabrisas, motor apagado/contacto/arrancado), incidentes con el límite de la sesión, delta en vivo frente a la mejor vuelta, tiempo de sesión, posición y vuelta.
- **Sectores:** bajo el delta, una barra por sector del circuito: morado si es la mejor de la sesión en tu clase, verde si es tu mejor y amarillo si es más lento. El sector en curso aparece en gris y los pendientes muestran, atenuado, el color de la vuelta anterior.
- **Centro:** marcha, velocidad y RPM.
- **Panel izquierdo intercambiable:** al tocarlo pasa por tres vistas (los puntos de la esquina indican cuál está activa; con el [plugin](#plugin-de-simhub-opcional) puedes elegir qué sale en cada panel):
  1. Gap con el coche de delante y el de detrás, cada uno en una tarjeta con el nombre del piloto, la clase de su coche (con su color) y su licencia con el Safety Rating (solo en iRacing).
  2. Relative de ±3 coches, una tarjeta por piloto: posición (subrayada con el color de su clase), nombre y dorsal, licencia con su Safety Rating, iRating, logo de la marca del coche y gap. Si otro coche tiene bandera negra, de avería o está descalificado, su tarjeta se rodea del color de la bandera (blanco, naranja o rojo) y junto al iRating sale una etiqueta con el icono. Licencia, SR, iRating y banderas solo salen en iRacing. En carrera la posición se actualiza en directo (la de su clase en multiclase); los doblados salen en azul y los que te van a doblar, en naranja.
  3. Tiempos: predicha, última y mejor.

  | Relative | Tiempos |
  |---|---|
  | ![Carrera - Relative](docs/img/carrera-relative.png) | ![Carrera - Tiempos](docs/img/carrera-tiempos.png) |

- **Derecha:** cambio estimado de iRating en carrera (por clase, con la fórmula tipo Elo que ha reconstruido la comunidad), tendencia orientativa del Safety Rating según las curvas por incidente (▲ sube, = se mantiene, ▼ baja) y un panel intercambiable.
- **Panel derecho intercambiable:** al tocarlo alterna entre:
  1. Gráfica en vivo de acelerador (verde) y freno (rojo).
  2. Mapa del circuito con la posición de los coches. Lo dibuja SimHub, así que solo aparece cuando tiene el trazado del circuito.
- **Fila inferior:** TC, ABS, reparto de frenada y mapa motor (TC y ABS se iluminan cuando actúan); combustible, consumo medio y vueltas restantes.
- **Aviso de ajustes:** al cambiar TC, ABS, reparto de frenada o mapa motor, el panel izquierdo muestra en grande durante 2,5 s el ajuste, su valor nuevo y si sube o baja, y la celda correspondiente se rellena con el mismo color.
- **Aviso de bandera:** un cartel parpadeante, como el del pit limiter, con el color de la bandera activa (verde, amarilla, azul, blanca, negra, a cuadros).
- Aviso parpadeante de **PIT LIMITER**.

### Qualy y Práctica

Solo con el [plugin](#plugin-de-simhub-opcional): el dashboard cambia solo según el tipo de sesión, y en su panel puedes desactivar cualquiera de las dos para seguir con la de Carrera (práctica incluye pruebas, warmup y hotlap). Comparten con ella la fila superior, la marcha y la fila inferior.

En cada una de las tres pantallas eliges qué vistas salen a la izquierda y a la derecha de la marcha, entre estas (un toque pasa de una a otra):

| Vista | De serie en |
|---|---|
| Gaps delante y detrás, Relative | Carrera, izquierda |
| Tiempos de vuelta | Carrera, Qualy y Práctica, izquierda |
| Pedales, Mapa del circuito (a la derecha llevan encima iRating y SR) | Carrera, derecha |
| Posición, pole provisional de tu clase, cuánto te falta y huecos en pista | Qualy, derecha |
| Dónde pierdes tiempo: las cuatro curvas con más pérdida en la última vuelta, con un consejo (las de la pestaña Ingeniero) | Práctica, derecha |
| Temperatura y presión de neumáticos, último consumo y temperatura de pista (iRacing solo actualiza las ruedas al parar en boxes) | Ninguna |

Para cambiar de vista desde el volante, asigna un botón a la acción `ApexDashPlugin.Siguiente_<pantalla>_<lado>` (por ejemplo, `Siguiente_qualy_d`) en **Controls and events**.

### Pitwall

Pantalla con cinco pestañas táctiles en la barra lateral. Al llegar desde la rotación se abre en **Clasificación**; las demás se abren tocando su botón. El relative de los coches que tienes cerca está en el panel izquierdo de Carrera.

| Clasificación | Vueltas |
|---|---|
| ![Pitwall - Clasificación](docs/img/pitwall-clasificacion.png) | ![Pitwall - Vueltas](docs/img/pitwall-vueltas.png) |

| Sesión | Ingeniero |
|---|---|
| ![Pitwall - Sesión](docs/img/pitwall-sesion.png) | ![Pitwall - Ingeniero](docs/img/pitwall-ingeniero.png) |

| Meteo | |
|---|---|
| ![Pitwall - Meteo](docs/img/pitwall-meteo.png) | |

- **Clasificación:** 11 filas de la clasificación centradas en tu posición, con posición, clase, dorsal, marca del coche, piloto, licencia con su Safety Rating, iRating, última y mejor vuelta y gap al líder.
- **Vueltas:** tus últimas 5 vueltas, sectores (última y mejor) y la **telemetría de vuelta**: velocidad, acelerador y freno a lo largo del circuito, comparando la última vuelta con la mejor.
- **Sesión:** circuito, tipo de sesión, tiempo restante, posición, temperaturas de pista y aire, mejores vueltas y resumen de combustible.
- **Ingeniero:** al cerrar cada vuelta detecta las curvas por los mínimos de velocidad y compara la última vuelta con tu mejor vuelta anterior, curva a curva: tiempo perdido o ganado, velocidad mínima, punto de frenada y de gas a fondo (en metros), y cuánto actúan el ABS en la frenada y el TC en la salida. Ordena las curvas de la que más tiempo pierde a la que menos y da un consejo para cada una. Los porcentajes de ABS y TC dependen de que el juego publique cuándo actúan. El tiempo de cada vuelta lo cronometra el propio dashboard, así que también se analizan las vueltas que el juego invalida (salidas de pista); se marcan como **NO VALIDA** si el juego no les da tiempo oficial o las anula, o si sumas incidentes, y solo sirven de referencia mientras no tengas ninguna vuelta válida.
- **Meteo:** temperaturas de aire y asfalto, lluvia, estado de la pista, cielo, viento, humedad y si la sesión está declarada en mojado, más su evolución (al entrar, hace 20 y 10 minutos y ahora). **No es una previsión:** ni el SDK de iRacing ni AC EVO la publican. Lluvia, pista, cielo, viento, humedad y neumáticos solo salen en iRacing.

### Neumáticos

![Pantalla Neumáticos](docs/img/neumaticos.png)

Para cada rueda: temperatura en tres zonas (exterior, centro e interior, colocadas como se ven desde el coche), presión, desgaste y temperatura del freno. Las zonas se colorean por temperatura: azul frío (< 70 °C), verde ok (70–95 °C), amarillo alto (95–105 °C), rojo muy alto (≥ 105 °C). En el centro, temperaturas de agua y aceite y el reparto de frenada.

### Estrategia

![Pantalla Estrategia](docs/img/estrategia.png)

Combustible restante, consumo medio y de la última vuelta, vueltas que da el depósito, vueltas que quedan de carrera, litros que faltan para terminar (con una vuelta de margen), sesión, tiempo restante y si estás en pista o en el pit lane.

## Instalación

1. Descarga [`Apex Dash.simhubdash`](Apex%20Dash.simhubdash).
2. Haz doble clic sobre el archivo, o en SimHub ve a **Dash Studio → Import dashboard** y elígelo.
3. Para verlo en el móvil, abre en su navegador `http://<IP-del-PC>:8888` y elige **Apex Dash**.

## Plugin de SimHub (opcional)

El plugin graba y analiza las vueltas (telemetría y pestaña Ingeniero) aunque no haya ningún dashboard abierto. Si no está instalado, el dashboard usa su propia grabadora, que olvida tu mejor vuelta al empezar otra sesión.

Con el plugin, **tu mejor vuelta válida se guarda** y sirve de referencia en las sesiones siguientes, así que ya la primera vuelta se compara con ella:

- Hay una por juego, circuito (con su variante) y coche. En iRacing, además, una para seco y otra para mojado, según si la sesión está declarada en mojado.
- Mientras no completas una vuelta, la pestaña Ingeniero indica el tiempo de la referencia guardada.
- Para empezar de cero con un circuito y coche, asigna un botón a la acción `ApexDashPlugin.BorrarReferencia` en **Controls and events**. Borra la de seco y la de mojado, y deja una copia `.bak`.

También guarda un **historial de vueltas** por circuito y coche (tiempo, si es válida, consumo y temperatura del asfalto). De él sale tu **consumo habitual**: la mediana de tus últimas 20 vueltas sin paso por boxes. Los dos se ven en el panel del plugin; el combustible del dashboard sigue usando el consumo medio que calcula SimHub.

En el menú de SimHub, **Apex Dash** abre el panel del plugin, donde puedes:

- en la pestaña **Pantallas**, activar las pantallas de qualy y práctica y elegir, para cada pantalla, qué vistas salen en los paneles izquierdo y derecho (al menos una por lado), con una imagen de cada una;
- poner tu nombre y dorsal para la pantalla de espera;
- elegir el color de tema de todo el dashboard: el cian original, gules, borgoña, púrpura, lapislázuli, verdigrís, musgo, oro viejo o cobre;
- comparar solo con las vueltas de la sesión en lugar de con la guardada;
- dejar de guardar el historial;
- ver la referencia, el consumo y las últimas 50 vueltas del circuito y coche actuales;
- borrar la referencia o asignarle un botón del volante.

Las vueltas se guardan en `PluginsData\Common\ApexDash`, dentro de la carpeta de SimHub.

Para instalarlo:


1. Cierra SimHub.
2. Copia [`plugin/dist/ApexDashPlugin.dll`](plugin/dist/ApexDashPlugin.dll) a la carpeta de SimHub (`C:\Program Files (x86)\SimHub`; Windows pedirá permisos de administrador).
3. Abre SimHub y activa **Apex Dash** cuando avise del plugin nuevo.
4. Importa también la versión actual de `Apex Dash.simhubdash`: las anteriores no leen el plugin.

Para quitarlo, cierra SimHub y borra la DLL.

Para compilarlo hace falta el [SDK de .NET](https://dotnet.microsoft.com/download) y tener SimHub instalado. La DLL se deja en `plugin/dist`:

```powershell
dotnet build plugin/ApexDashPlugin -c Release
```

Los tests comparan el plugin con `grabadora_vueltas.js` sobre vueltas simuladas y prueban la referencia guardada, el historial y el consumo:

```powershell
dotnet test plugin/ApexDash.Tests
```

## Generar el dashboard

Requisitos: Python 3 y [Pillow](https://pypi.org/project/pillow/) (para dibujar los iconos).

```powershell
pip install pillow
```

```powershell
python generar_apex_dash.py
```

Esto crea la carpeta `Apex Dash/` (con `.djson`, `.djson.metadata` y `.djson.ressources`) y el paquete `Apex Dash.simhubdash`. Se le puede pasar otra carpeta de salida como argumento, por ejemplo la de dashboards de SimHub:

```powershell
python generar_apex_dash.py "C:\Program Files (x86)\SimHub\DashTemplates"
```

### Archivos

| Archivo | Qué hace |
|---|---|
| [`generar_apex_dash.py`](generar_apex_dash.py) | Script principal: paleta, componentes reutilizables y las pantallas Carrera, Neumáticos y Estrategia. |
| [`espera_apex.py`](espera_apex.py) | Pantalla de espera (presentación del piloto o reloj). |
| [`tema_apex.py`](tema_apex.py) | Sustituye el color de acento por el tema elegido en el plugin. |
| [`pitwall_apex.py`](pitwall_apex.py) | Pantalla Pitwall y sus pestañas (Clasificación, Vueltas, Sesión, Ingeniero, Meteo). |
| [`grabadora_vueltas.js`](grabadora_vueltas.js) | Variable del dashboard que divide la vuelta en 400 tramos y guarda velocidad, acelerador, freno, tiempo de paso y actuación de ABS y TC; da la telemetría de la última vuelta y la mejor y el análisis de la pestaña Ingeniero. |
| [`avisos_ajustes.js`](avisos_ajustes.js) | Variable del dashboard que detecta los cambios de TC, ABS, reparto de frenada y mapa motor para el aviso en Carrera. |
| [`meteo_sesion.js`](meteo_sesion.js) | Variable del dashboard que guarda una muestra por minuto de las condiciones meteorológicas para la pestaña Meteo. |
| [`relative_pilotos.js`](relative_pilotos.js) | Variable del dashboard que reúne el dorsal, la licencia, el SR, el iRating y la bandera de los coches del relative, y la marca del coche de cada piloto. |
| [`logos_apex.py`](logos_apex.py) | Prepara los logos de `logos/` (siluetas blancas a partir de [Simple Icons](https://simpleicons.org) y [car-logos-dataset](https://github.com/filippofilip95/car-logos-dataset); marcas registradas de sus propietarios). |
| [`plugin/`](plugin) | Plugin opcional de SimHub en C# que sustituye a `grabadora_vueltas.js`, y sus tests. |
| [`iconos_apex.py`](iconos_apex.py) | Dibuja los iconos PNG de luces, limpiaparabrisas, motor y bandera a cuadros. |
| [`portada_apex.py`](portada_apex.py) | Dibuja la portada que SimHub muestra en la lista de dashboards. |

### Ajustes

- **Resolución:** el diseño se hace sobre 1280×720 y se estira en horizontal hasta `OUT_W` (1600 por defecto, para pantallas 20:9). Cambia `OUT_W` en `generar_apex_dash.py` para otro formato.
- **Colores:** la paleta está al principio de `generar_apex_dash.py` (`PANEL`, `ACCENT`, `GREEN`, `RED`…).
- **Fuente:** `Cousine`.
