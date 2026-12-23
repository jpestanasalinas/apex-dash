// Grabadora de vueltas de Apex Dash (se ejecuta como variable del dashboard en SimHub).
// Divide la vuelta en M tramos finos por posicion en pista y guarda velocidad, acelerador, freno,
// tiempo de paso y cuanto actuan ABS y TC. Al cerrar cada vuelta:
//  - reduce la ultima y la mejor a N tramos para los graficos de telemetria (l, b);
//  - hace el analisis de ingeniero (e): detecta las curvas y compara la ultima vuelta con la
//    referencia curva a curva (tiempo, paso por curva, punto de frenada, gas, ABS y TC).
// El tiempo de cada vuelta se cronometra aqui (cruce de meta interpolado), asi que tambien se analizan
// las vueltas que el juego invalida y deja sin tiempo. Una vuelta es NO VALIDA si el juego no le da
// tiempo oficial o la anula, o si sumas incidentes en ella. La referencia es la mejor vuelta valida; si aun no
// hay ninguna, la mejor no valida.
// Devuelve un JSON {l, b, lt, bt, lv, bv, e, st}, o solo {st} (estado) si aun no hay ninguna vuelta.
//
// Si esta instalado el plugin de SimHub (carpeta plugin/), graba el y aqui solo se devuelve su JSON.
// Cualquier cambio en las reglas de este archivo hay que llevarlo tambien a plugin/ApexDashPlugin/Core.
const delPlugin = $prop('ApexDashPlugin.VueltaJson');
if (delPlugin) return delPlugin;
const N = 100;        // tramos de los graficos
const M = 400;        // tramos del analisis (M multiplo de N)
const R = M / N;
const G = 'DataCorePlugin.GameData.';
function secs(v) {
  if (v === null || v === undefined || String(v).trim().startsWith('-')) return 0;
  const m = String(v).match(/(\d+):(\d+):(\d+(?:\.\d+)?)/);
  return m ? (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]) : (parseFloat(v) || 0);
}
function arr(n, v) { return new Array(n).fill(v); }
function blank() {
  return { s: arr(M, -1), t: arr(M, -1), b: arr(M, -1), tm: arr(M, -1), n: arr(M, 0), a: arr(M, 0), c: arr(M, 0),
           t0: Date.now() };
}
function on(v) { return v === true || +v > 0; }
function num(v) { const x = parseFloat(v); return isNaN(x) ? null : x; }
function incidents() {
  return [num($prop('DataCorePlugin.GameRawData.Telemetry.PlayerCarMyIncidentCount')),
          num($prop('DataCorePlugin.GameRawData.SessionData.DriverInfo.DriverIncidentCount')),
          num($prop('DataCorePlugin.GameRawData.IncidentPoints'))].find(x => x !== null);
}

// ---- cierre de vuelta: rellena huecos y normaliza ----
function fillGaps(v) {
  const o = v.slice();
  let first = o.findIndex(x => x >= 0);
  if (first < 0) return arr(M, 0);
  for (let i = 0; i < first; i++) o[i] = o[first];
  for (let i = first + 1; i < M; i++) if (o[i] < 0) o[i] = o[i - 1];
  return o;
}
function finish(c, lt) {
  const f = { s: fillGaps(c.s), t: fillGaps(c.t), b: fillGaps(c.b),
              a: c.n.map((n, i) => n ? c.a[i] / n : 0), c: c.n.map((n, i) => n ? c.c[i] / n : 0) };
  // tiempos de paso: descarta los incoherentes (valor viejo al cruzar meta, saltos atras) e interpola
  const tm = arr(M + 1, -1);
  let last = 0;
  for (let i = 0; i < M; i++) {
    const v = c.tm[i];
    if (v < 0 || v < last || v > lt + 0.5 || v > (i + 1) / M * lt * 3 + 2) continue;
    tm[i] = v; last = v;
  }
  tm[0] = tm[0] >= 0 ? tm[0] : 0;
  tm[M] = lt;
  let p = 0;
  for (let i = 1; i <= M; i++) {
    if (tm[i] < 0) continue;
    for (let k = p + 1; k < i; k++) tm[k] = tm[p] + (tm[i] - tm[p]) * (k - p) / (i - p);
    p = i;
  }
  f.tm = tm;
  return f;
}
function chartData(c) {
  // N tramos para los graficos: media de los tramos finos con dato (-1 si ninguno)
  const o = { s: arr(N, -1), t: arr(N, -1), b: arr(N, -1) };
  ['s', 't', 'b'].forEach(k => {
    for (let j = 0; j < N; j++) {
      let sum = 0, n = 0;
      for (let q = j * R; q < (j + 1) * R; q++) if (c[k][q] >= 0) { sum += c[k][q]; n++; }
      if (n) o[k][j] = Math.round(sum / n);
    }
  });
  return o;
}

// ---- analisis de ingeniero ----
function W(i) { return ((i % M) + M) % M; }
function smooth(v) {
  const o = arr(M, 0);
  for (let i = 0; i < M; i++) { let s = 0; for (let k = -3; k <= 3; k++) s += v[W(i + k)]; o[i] = s / 7; }
  return o;
}
function findCorners(s) {
  // minimos de velocidad con al menos 12 km/h de caida antes y de subida despues
  const v = smooth(s), win = Math.round(M / 40), D = Math.round(M / 10);
  let mins = [];
  for (let i = 0; i < M; i++) {
    let ok = true;
    for (let k = 1; k <= win && ok; k++) if (v[W(i + k)] < v[i] || v[W(i - k)] <= v[i]) ok = false;
    if (!ok) continue;
    let mb = 0, ma = 0;
    for (let k = 1; k <= D; k++) { mb = Math.max(mb, v[W(i - k)]); ma = Math.max(ma, v[W(i + k)]); }
    if (mb - v[i] >= 12 && ma - v[i] >= 12) mins.push(i);
  }
  if (!mins.length) return [];
  // limites: velocidad maxima entre dos curvas (fin de recta = inicio de la frenada)
  const bnd = mins.map((m, k) => {
    const nx = k + 1 < mins.length ? mins[k + 1] : mins[0] + M;
    let bi = m + 1;
    for (let i = m + 1; i < nx; i++) if (v[W(i)] > v[W(bi)]) bi = i;
    return W(bi);
  });
  // curva k: desde el limite anterior (frenada) hasta el siguiente (incluye la recta de salida)
  return mins.map((m, k) => ({ a: bnd[(k - 1 + mins.length) % mins.length], m: m, b: bnd[k] }));
}
function segTime(L, a, b) { return a < b ? L.tm[b] - L.tm[a] : (L.tm[M] - L.tm[a]) + L.tm[b]; }
function span(a, b) { return W(b - a) || M; }
function cornerStats(L, cn) {
  const n = span(cn.a, cn.b);
  let vmin = 1e9, im = 0;
  for (let k = 0; k < n; k++) { const v = L.s[W(cn.a + k)]; if (v < vmin) { vmin = v; im = k; } }
  let bp = null, tp = null, ab = 0, nb = 0, tc = 0, nt = 0;
  for (let k = 0; k <= im && bp === null; k++) if (L.b[W(cn.a + k)] >= 15) bp = k;
  // la curva empieza donde frena la referencia: si esta vuelta ya venia frenando, busca hacia atras donde empezo
  if (bp === 0) while (bp > -M / 10 && L.b[W(cn.a + bp - 1)] >= 15) bp--;
  for (let k = Math.min(0, bp); k <= im; k++) {
    const i = W(cn.a + k);
    if (L.b[i] > 5) { ab += L.a[i]; nb++; }
  }
  for (let k = im; k < n; k++) {
    const i = W(cn.a + k);
    if (tp === null && L.t[i] >= 90) tp = k;
    if (L.t[i] > 5) { tc += L.c[i]; nt++; }
  }
  return { v: vmin, bp: bp, tp: tp, ab: nb ? ab / nb : 0, tc: nt ? tc / nt : 0 };
}
function lapLength(L) {
  const tl = +($prop(G + 'TrackLength') || 0);
  if (tl > 100) return tl;
  let d = 0;
  for (let i = 0; i < M; i++) d += L.s[i] / 3.6 * (L.tm[i + 1] - L.tm[i]);
  return d > 100 ? d : 0;
}
function advice(dt, x, ref, dv, bd, td) {
  const ab = Math.round(x.ab * 100), tc = Math.round(x.tc * 100);
  if (ab >= 40) return 'ABS ' + ab + '% en frenada: menos presion';
  if (tc >= 30) return 'TC ' + tc + '% en salida: gas progresivo';
  if (!ref) return ab >= 15 ? 'ABS ' + ab + '% en frenada' : tc >= 10 ? 'TC ' + tc + '% en salida' : '';
  if (dt <= -0.05) return 'Ganas tiempo aqui';
  if (dt < 0.05) return 'OK';
  if (bd !== null && bd <= -10) return 'Frenas ' + Math.round(-bd) + ' m antes';
  if (bd !== null && bd >= 10 && dv <= -2) return 'Frenas tarde y pierdes vertice';
  if (dv <= -2) return 'Paso por curva ' + Math.round(dv) + ' km/h';
  if (td !== null && td >= 10) return 'Aceleras ' + Math.round(td) + ' m tarde';
  return 'Salida mas lenta';
}
function analyze(L, lt, ref, rt, lv, why, rv) {
  const cs = findCorners((ref || L).s);
  const mpb = lapLength(ref || L) / M;
  let ab = 0, nb = 0, tc = 0, nt = 0;
  for (let i = 0; i < M; i++) {
    if (L.b[i] > 5) { ab += L.a[i]; nb++; }
    if (L.t[i] > 5) { tc += L.c[i]; nt++; }
  }
  const out = cs.map((cn, k) => {
    const x = cornerStats(L, cn), y = ref ? cornerStats(ref, cn) : null;
    const dt = ref ? segTime(L, cn.a, cn.b) - segTime(ref, cn.a, cn.b) : null;
    const dv = y ? x.v - y.v : 0;
    const bd = y && x.bp !== null && y.bp !== null && mpb ? (x.bp - y.bp) * mpb : null;
    const td = y && x.tp !== null && y.tp !== null && mpb ? (x.tp - y.tp) * mpb : null;
    return { k: k + 1, dt: dt === null ? null : Math.round(dt * 1000) / 1000, vl: Math.round(x.v),
             vr: y ? Math.round(y.v) : null, bd: bd === null ? null : Math.round(bd),
             td: td === null ? null : Math.round(td), ab: Math.round(x.ab * 100), tc: Math.round(x.tc * 100),
             m: advice(dt, x, ref, dv, bd, td) };
  });
  out.sort((p, q) => ref ? (q.dt - p.dt) : (q.ab + q.tc - p.ab - p.tc) || (p.k - q.k));
  return { lt: lt, rt: ref ? rt : 0, lv: lv, why: why, rv: ref ? rv : true, n: cs.length, ab: nb ? Math.round(ab / nb * 100) : 0,
           tc: nt ? Math.round(tc / nt * 100) : 0, c: out };
}

// ---- estado ----
// bv / bi: mejor vuelta valida / no valida {T, F, ch}; early: cuando se adelanto el contador; msg: ultimo descarte
if (!root.r) root.r = { lap: null, cur: null, pv: null, pend: null, out: '', eng: null, last: null, lastT: 0,
                        lastV: true, bv: null, bi: null, early: 0, msg: '' };
const r = root.r;
// Mientras no hay ninguna vuelta analizada se devuelve solo {st}: el estado que ensena la pestana Ingeniero
function result(st) { return r.out || JSON.stringify({ st: (r.msg ? r.msg + '. ' : '') + st }); }
function filledBins(c) {
  let n = 0;
  for (let j = 0; j < N; j++) {
    for (let q = j * R; q < (j + 1) * R; q++) if (c.s[q] >= 0) { n++; break; }
  }
  return n;
}
let pct = $prop(G + 'TrackPositionPercent');
const lap = $prop(G + 'CompletedLaps');
if (pct === null || pct === undefined || lap === null || lap === undefined) return result('Sin datos de posicion o de vueltas');
pct = +pct;
if (pct > 1.0001) pct = pct / 100;
const now = Date.now();

if (r.cur === null || lap < r.lap) {          // inicio o sesion nueva
  if (r.cur !== null) {
    r.last = null; r.lastT = 0; r.lastV = true; r.bv = null; r.bi = null; r.eng = null; r.out = ''; r.pend = null;
    r.msg = '';
  }
  r.cur = blank(); r.lap = lap; r.cur.inc0 = incidents(); r.pv = null; r.early = 0;
}

// La vuelta se cierra cuando la POSICION pasa por meta. El contador de vueltas solo la confirma, porque puede
// llegar un poco antes o despues que la posicion.
if (r.pv && r.pv.pct > 0.8 && pct < 0.2) {
  const n = filledBins(r.cur);
  if (n >= N * 0.9) {
    // cruce de meta interpolado entre la ultima lectura de la vuelta y la primera de la nueva
    const pv = r.pv, rest = Math.max(0, 1 - pv.pct), into = Math.max(0, pct);
    const own = pv.t + (rest + into > 0 ? rest / (rest + into) : 1) * (now - pv.wall) / 1000;
    r.pend = { data: r.cur, own: own, inc0: r.cur.inc0, prevLT: secs($prop(G + 'LastLapTime')), since: now,
               ok: r.early > 0 && now - r.early < 5000 };
  } else if (r.cur.full) r.msg = 'Vuelta descartada: solo hay datos del ' + n + '% de la pista';
  r.cur = blank(); r.cur.full = true; r.cur.inc0 = incidents(); r.early = 0;
}
if (lap > r.lap) {
  if (r.pend && !r.pend.ok) r.pend.ok = true;
  else if (pct > 0.8) r.early = now;
  r.lap = lap;
}

// vuelta pendiente: esperamos (hasta 3 s) a que el juego publique el tiempo oficial de la vuelta
if (r.pend && !r.pend.ok) {
  if (now - r.pend.since > 5000) {            // p. ej. vuelta a boxes: la posicion salta pero no hay vuelta nueva
    r.pend = null; r.msg = 'Vuelta descartada: el juego no la ha contado';
  }
} else if (r.pend) {
  const p = r.pend, lt = secs($prop(G + 'LastLapTime'));
  const official = lt > 0 && (lt !== p.prevLT || Math.abs(lt - p.own) < 0.05);
  if ((lt > 0 && lt !== p.prevLT) || now - p.since > 3000) {
    const T = official ? lt : p.own;
    const inc = incidents(), dInc = (inc !== undefined && p.inc0 !== undefined) ? inc - p.inc0 : 0;
    const why = !official ? 'SIN TIEMPO' : dInc > 0 ? '+' + dInc + 'x' : p.data.anulada ? 'ANULADA' : '';
    const ch = chartData(p.data);
    let st = '';
    r.last = ch; r.lastT = T; r.lastV = !why; r.msg = '';
    if (T > 0) {
      try {
        const F = finish(p.data, T);
        const ref = r.bv || r.bi;
        r.eng = analyze(F, T, ref ? ref.F : null, ref ? ref.T : 0, !why, why, !!r.bv);
        const slot = why ? 'bi' : 'bv';
        if (!r[slot] || T <= r[slot].T) r[slot] = { T: T, F: F, ch: ch };
      } catch (e) { r.eng = null; st = 'Error al analizar la vuelta: ' + e; }
    }
    const b = r.bv || r.bi;
    r.out = JSON.stringify({ l: r.last, b: b ? b.ch : null, lt: r.lastT, bt: b ? b.T : 0, lv: r.lastV,
                             bv: !!r.bv, e: r.eng, st: st });
    r.pend = null;
  }
}

const i = Math.max(0, Math.min(M - 1, Math.floor(pct * M)));
const c = r.cur;
c.s[i] = Math.round(+($prop(G + 'SpeedKmh') || 0));
c.t[i] = Math.round(+($prop(G + 'Throttle') || 0));
c.b[i] = Math.round(+($prop(G + 'Brake') || 0));
const clt = secs($prop(G + 'CurrentLapTime'));
const ct = clt > 0 ? clt : (now - c.t0) / 1000;
// nada mas cruzar meta el cronometro aun puede ser el de la vuelta anterior: finish() descarta esos valores
if (c.tm[i] < 0) c.tm[i] = ct;
r.pv = { pct: pct, t: ct, wall: now };
c.n[i]++;
// nada mas cruzar meta el juego aun puede dar el estado de la vuelta anterior
if (pct > 0.05 && $prop(G + 'IsLapValid') === false) c.anulada = true;
if (on($prop(G + 'ABSActive'))) c.a[i]++;
if (on($prop(G + 'TCActive'))) c.c[i]++;
return result(r.pend ? 'Analizando la vuelta...' : c.full ? 'Grabando la vuelta: ' + Math.floor(pct * 100) + '%'
                                                        : 'Esperando a cruzar meta para empezar a grabar');
