// Grabadora de vueltas de Apex Dash (se ejecuta como variable del dashboard en SimHub).
// Divide la vuelta en N tramos por posición en pista y guarda velocidad, acelerador y freno.
// Devuelve un JSON con la última vuelta completa (l) y la mejor (b), que leen los gráficos.
const N = 100;
const G = 'DataCorePlugin.GameData.';
function secs(v) {
  if (v === null || v === undefined) return 0;
  const m = String(v).match(/(\d+):(\d+):(\d+(?:\.\d+)?)/);
  return m ? (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]) : (parseFloat(v) || 0);
}
function blank() {
  return { s: new Array(N).fill(-1), t: new Array(N).fill(-1), b: new Array(N).fill(-1) };
}
if (!root.r) root.r = { lap: null, cur: null, last: null, best: null, lastT: 0, bestT: 0, out: '', pend: null };
const r = root.r;
let pct = $prop(G + 'TrackPositionPercent');
const lap = $prop(G + 'CompletedLaps');
if (pct === null || pct === undefined || lap === null || lap === undefined) return r.out;
pct = +pct;
if (pct > 1.0001) pct = pct / 100;

// vuelta pendiente: esperamos a que el juego actualice el tiempo de la última vuelta
if (r.pend) {
  const lt = secs($prop(G + 'LastLapTime'));
  if (lt !== r.pend.prevLT || Date.now() - r.pend.since > 3000) {
    r.last = r.pend.data; r.lastT = lt;
    if (lt > 0 && (!(r.bestT > 0) || lt <= r.bestT)) { r.best = r.pend.data; r.bestT = lt; }
    r.out = JSON.stringify({ l: r.last, b: r.best, lt: r.lastT, bt: r.bestT });
    r.pend = null;
  }
}

if (r.cur === null || lap < r.lap) {          // inicio o sesión nueva
  if (r.cur !== null && lap < r.lap) { r.last = null; r.best = null; r.lastT = 0; r.bestT = 0; r.out = ''; r.pend = null; }
  r.cur = blank(); r.lap = lap;
}
if (lap !== r.lap) {
  const filled = r.cur.s.filter(x => x >= 0).length;
  if (lap === r.lap + 1 && filled >= N * 0.9) {   // solo vueltas completas
    r.pend = { data: r.cur, prevLT: secs($prop(G + 'LastLapTime')), since: Date.now() };
  }
  r.cur = blank(); r.lap = lap;
}
const i = Math.max(0, Math.min(N - 1, Math.floor(pct * N)));
r.cur.s[i] = Math.round(+($prop(G + 'SpeedKmh') || 0));
r.cur.t[i] = Math.round(+($prop(G + 'Throttle') || 0));
r.cur.b[i] = Math.round(+($prop(G + 'Brake') || 0));
return r.out;
