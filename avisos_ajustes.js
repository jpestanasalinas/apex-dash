// Avisos de ajustes en el coche de Apex Dash (se ejecuta como variable del dashboard en SimHub).
// Vigila TC, ABS, reparto de frenada y mapa motor, y durante AVISO_MS despues de cada cambio
// devuelve "AJUSTE|valor|sentido" (sentido: 1 sube, -1 baja). El resto del tiempo devuelve ''.
const AVISO_MS = 2500;
const G = 'DataCorePlugin.GameData.';
const AJUSTES = [['TC', 'TCLevel', 0], ['ABS', 'ABSLevel', 0], ['BB', 'BrakeBias', 1], ['MAP', 'EngineMap', 0]];

// al cambiar de coche, de sesion o salir del juego los valores saltan solos: no son ajustes del piloto
const ctx = [$prop('DataCorePlugin.GameRunning'), $prop('DataCorePlugin.CurrentGame'),
             $prop(G + 'CarModel'), $prop(G + 'SessionTypeName')].join('|');
if (root.ctx !== ctx) { root.ctx = ctx; root.prev = {}; root.aviso = null; }

for (const [nombre, prop, dec] of AJUSTES) {
  const n = parseFloat($prop(G + prop));
  if (isNaN(n) || n < 0 || (nombre === 'BB' && n === 0)) continue;   // sin dato
  const v = n.toFixed(dec);
  const antes = root.prev[nombre];
  root.prev[nombre] = v;
  if (antes !== undefined && antes !== v) {
    root.aviso = { txt: nombre + '|' + v + '|' + (n > parseFloat(antes) ? 1 : -1), hasta: Date.now() + AVISO_MS };
  }
}
return root.aviso && Date.now() < root.aviso.hasta ? root.aviso.txt : '';
