// Meteorologia de la sesion de Apex Dash (se ejecuta como variable del dashboard en SimHub).
// Ni el SDK de iRacing ni AC EVO publican la prevision, asi que se guarda una muestra por minuto de las
// condiciones actuales para ver como van cambiando. Devuelve un JSON {now, ini, m10, m20} (muestra
// actual, primera de la sesion y las de hace 10 y 20 minutos; null si no hay) o '' si no hay datos.
// Cada muestra: {air, road, rain, wet, decl, sky, hum, wind, dir}; null = el juego no lo publica.
const CADA_MS = 60000;
const GUARDA_MS = 21 * 60000;     // lo justo para la columna de hace 20 minutos
const G = 'DataCorePlugin.GameData.';
const T = 'DataCorePlugin.GameRawData.Telemetry.';   // solo iRacing
function num(v) {
  if (v === true) return 1;
  if (v === false) return 0;
  const x = parseFloat(v);
  return isNaN(x) ? null : x;
}
function temp(v) { const x = num(v); return x === null || x === 0 ? null : x; }

const ctx = [$prop('DataCorePlugin.GameRunning'), $prop('DataCorePlugin.CurrentGame'),
             $prop(G + 'TrackName'), $prop(G + 'SessionTypeName')].join('|');
if (root.ctx !== ctx) { root.ctx = ctx; root.ini = null; root.hist = []; }

const m = {
  air: temp($prop(G + 'AirTemperature')), road: temp($prop(G + 'RoadTemperature')),
  rain: num($prop(T + 'Precipitation')),        // 0..1
  wet: num($prop(T + 'TrackWetness')),          // 1 seca .. 7 inundada; 0 desconocido
  decl: num($prop(T + 'WeatherDeclaredWet')),
  sky: num($prop(T + 'Skies')),
  hum: num($prop(T + 'RelativeHumidity')),      // 0..1
  wind: num($prop(T + 'WindVel')),              // m/s
  dir: num($prop(T + 'WindDir')),               // radianes, 0 = norte
};
if (m.air === null && m.road === null) return '';     // cargando o sin juego

const now = Date.now();
if (!root.ini) root.ini = m;
const h = root.hist;
if (!h.length || now - h[h.length - 1].t >= CADA_MS) h.push({ t: now, m: m });
while (h.length && now - h[0].t > GUARDA_MS) h.shift();
function hace(min) {
  for (let i = h.length - 1; i >= 0; i--) if (now - h[i].t >= min * 60000) return h[i].m;
  return null;
}
return JSON.stringify({ now: m, ini: root.ini, m10: hace(10), m20: hace(20) });
