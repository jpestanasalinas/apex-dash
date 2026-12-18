// Grabadora de vueltas de Apex Dash (se ejecuta como variable del dashboard en SimHub).
// Divide la vuelta en M tramos finos por posicion en pista y guarda velocidad, acelerador, freno,
// tiempo de paso y cuanto actuan ABS y TC. Al cerrar cada vuelta:
//  - reduce la ultima y la mejor a N tramos para los graficos de telemetria (l, b);
//  - hace el analisis de ingeniero (e): detecta las curvas y compara la ultima vuelta con la
//    mejor anterior curva a curva (tiempo, paso por curva, punto de frenada, gas, ABS y TC).
// Devuelve un JSON {l, b, lt, bt, e}.
const N = 100;        // tramos de los graficos
const M = 400;        // tramos del analisis (M multiplo de N)
const R = M / N;
const G = 'DataCorePlugin.GameData.';
function secs(v) {
  if (v === null || v === undefined) return 0;
  const m = String(v).match(/(\d+):(\d+):(\d+(?:\.\d+)?)/);
  return m ? (+m[1]) * 3600 + (+m[2]) * 60 + parseFloat(m[3]) : (parseFloat(v) || 0);
}
function arr(n, v) { return new Array(n).fill(v); }
function blank() {
  return { s: arr(M, -1), t: arr(M, -1), b: arr(M, -1), tm: arr(M, -1), n: arr(M, 0), a: arr(M, 0), c: arr(M, 0),
           t0: Date.now() };
}
function on(v) { return v === true || +v > 0; }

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
  for (let k = 0; k <= im; k++) {
    const i = W(cn.a + k);
    if (bp === null && L.b[i] >= 15) bp = k;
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
function analyze(L, lt, ref, rt) {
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
  return { lt: lt, rt: ref ? rt : 0, n: cs.length, ab: nb ? Math.round(ab / nb * 100) : 0,
           tc: nt ? Math.round(tc / nt * 100) : 0, c: out };
}

// ---- estado ----
if (!root.r) root.r = { lap: null, cur: null, last: null, best: null, bestF: null, lastT: 0, bestT: 0, eng: null,
                        out: '', pend: null };
const r = root.r;
let pct = $prop(G + 'TrackPositionPercent');
const lap = $prop(G + 'CompletedLaps');
if (pct === null || pct === undefined || lap === null || lap === undefined) return r.out;
pct = +pct;
if (pct > 1.0001) pct = pct / 100;

// vuelta pendiente: esperamos a que el juego actualice el tiempo de la ultima vuelta
if (r.pend) {
  const lt = secs($prop(G + 'LastLapTime'));
  if (lt !== r.pend.prevLT || Date.now() - r.pend.since > 3000) {
    const c = r.pend.data;
    r.last = chartData(c); r.lastT = lt;
    if (lt > 0) {
      try {
        const F = finish(c, lt);
        r.eng = analyze(F, lt, r.bestF, r.bestT);
        if (!(r.bestT > 0) || lt <= r.bestT) { r.best = r.last; r.bestT = lt; r.bestF = F; }
      } catch (e) { r.eng = null; }
    }
    r.out = JSON.stringify({ l: r.last, b: r.best, lt: r.lastT, bt: r.bestT, e: r.eng });
    r.pend = null;
  }
}

if (r.cur === null || lap < r.lap) {          // inicio o sesion nueva
  if (r.cur !== null && lap < r.lap) {
    r.last = null; r.best = null; r.bestF = null; r.lastT = 0; r.bestT = 0; r.eng = null; r.out = ''; r.pend = null;
  }
  r.cur = blank(); r.lap = lap;
}
if (lap !== r.lap) {
  // solo vueltas completas: al menos el 90 % de los tramos de los graficos con dato
  let filled = 0;
  for (let j = 0; j < N; j++) {
    for (let q = j * R; q < (j + 1) * R; q++) if (r.cur.s[q] >= 0) { filled++; break; }
  }
  if (lap === r.lap + 1 && filled >= N * 0.9) {
    r.pend = { data: r.cur, prevLT: secs($prop(G + 'LastLapTime')), since: Date.now() };
  }
  r.cur = blank(); r.lap = lap;
}
const i = Math.max(0, Math.min(M - 1, Math.floor(pct * M)));
const c = r.cur;
c.s[i] = Math.round(+($prop(G + 'SpeedKmh') || 0));
c.t[i] = Math.round(+($prop(G + 'Throttle') || 0));
c.b[i] = Math.round(+($prop(G + 'Brake') || 0));
if (c.tm[i] < 0) {
  const clt = secs($prop(G + 'CurrentLapTime'));
  c.tm[i] = clt > 0 ? clt : (Date.now() - c.t0) / 1000;
}
c.n[i]++;
if (on($prop(G + 'ABSActive'))) c.a[i]++;
if (on($prop(G + 'TCActive'))) c.c[i]++;
return r.out;
