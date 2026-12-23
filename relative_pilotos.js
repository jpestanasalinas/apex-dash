// Variable del dashboard "apxrel": dorsal, licencia, SR, iRating y marca de los coches del relative
// y marca de cada piloto de la parrilla (para la clasificacion).
// Se calcula una vez para las siete filas, en lugar de recorrer la parrilla en cada celda.
// Devuelve un JSON {me, DriverAhead_00, ..., DriverBehind_02}, cada uno con {num, l, s, r, c, f}, mas m = {posicion: marca}.
// En juegos sin licencias ni iRating (AC EVO) l, s y r quedan vacios.
// La bandera (f) es 'dq', 'black', 'repair' (averia, la "meatball") o vacia; solo la publica iRacing.
// La marca (c, m) es el nombre del PNG de logos/; vacia si el coche no se reconoce.
const P = 'PersistantTrackerPlugin.';
const tot = parseInt($prop('DataCorePlugin.GameData.OpponentsCount')) || 0;

// se busca en el nombre del coche; los modelos sin la marca en el nombre van como alias
const MARCAS = [
  ['porsche', /porsche/], ['ferrari', /ferrari/], ['bmw', /bmw/], ['mercedes-benz', /mercedes/],
  ['audi', /audi/], ['mclaren', /mclaren/], ['lamborghini', /lamborghini/], ['aston-martin', /aston/],
  ['ford', /ford|mustang/], ['chevrolet', /chevrolet|chevy|corvette|camaro/], ['toyota', /toyota|gr86/],
  ['honda', /honda/], ['acura', /acura/], ['mazda', /mazda|mx-?5/], ['cadillac', /cadillac/],
  ['lexus', /lexus/], ['nissan', /nissan/], ['hyundai', /hyundai/], ['alpine', /alpine/],
  ['dallara', /dallara/], ['ligier', /ligier/], ['radical', /radical/]
];
function marca(p) {
  const coche = p > 0 ? String(drivercarname(p) || '').toLowerCase() : '';
  const m = coche ? MARCAS.find(function (x) { return x[1].test(coche); }) : null;
  return m ? m[0] : '';
}

const marcas = {};
const porCoche = {};
for (let p = 1; p <= tot + 1; p++) {
  if (!driveravailable(p)) continue;
  porCoche[String(drivername(p) || '') + '|' + String(drivercarnumber(p) || '')] = p;
  marcas[p] = marca(p);
}

// iRacing da las banderas de cada coche en un array por CarIdx; el coche se localiza por su dorsal
const RAW = 'DataCorePlugin.GameRawData.';
const banderas = $prop(RAW + 'Telemetry.CarIdxSessionFlags');
const inscritos = banderas ? $prop(RAW + 'SessionData.DriverInfo.CompetingDrivers') : null;
const carIdx = {};
for (let i = 0; inscritos && i < inscritos.length; i++) {
  carIdx[String(inscritos[i].CarNumber)] = Number(inscritos[i].CarIdx);
}
// bits de irsdk_Flags, de mas a menos grave
const BANDERAS = [['dq', 0x20000], ['black', 0x10000], ['repair', 0x100000]];
function bandera(num) {
  const i = carIdx[num];
  const v = i === undefined ? 0 : Number(banderas[i]) || 0;
  const b = BANDERAS.find(function (x) { return (v & x[1]) !== 0; });
  return b ? b[0] : '';
}

function datos(p, num) {
  const lic = p > 0 ? String(driverlicencestring(p) || '').trim() : '';
  const sr = lic.match(/\d+(\.\d+)?/);
  const ir = p > 0 ? parseFloat(driveriracingirating(p)) : 0;
  return {
    num: num ? '#' + num : '',
    c: marca(p),
    f: bandera(num),
    l: lic.charAt(0).toUpperCase(),
    s: sr ? sr[0] : '',
    r: ir > 0 ? (ir / 1000).toFixed(1) + 'k' : ''
  };
}

const yo = getplayerleaderboardposition();
const res = { me: datos(yo, yo > 0 ? String(drivercarnumber(yo) || '') : ''), m: marcas };
['Ahead', 'Behind'].forEach(function (lado) {
  for (let i = 0; i < 3; i++) {
    const slot = 'Driver' + lado + '_0' + i;
    const nombre = String($prop(P + slot + '_Name') || '');
    const num = String($prop(P + slot + '_CarNumber') || '');
    const p = nombre ? porCoche[nombre + '|' + num] : 0;
    res[slot] = nombre ? datos(p || 0, num) : { num: '', l: '', s: '', r: '', c: '', f: '' };
  }
});
return JSON.stringify(res);
