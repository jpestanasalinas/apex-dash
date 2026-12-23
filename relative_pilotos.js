// Variable del dashboard "apxrel": dorsal, licencia, SR e iRating de los coches del relative.
// Se calcula una vez para las siete filas, en lugar de recorrer la parrilla en cada celda.
// Devuelve un JSON {me, DriverAhead_00, ..., DriverBehind_02}, cada uno con {num, l, s, r}.
// En juegos sin licencias ni iRating (AC EVO) l, s y r quedan vacios.
const P = 'PersistantTrackerPlugin.';
const tot = parseInt($prop('DataCorePlugin.GameData.OpponentsCount')) || 0;

const porCoche = {};
for (let p = 1; p <= tot + 1; p++) {
  if (driveravailable(p)) porCoche[String(drivername(p) || '') + '|' + String(drivercarnumber(p) || '')] = p;
}

function datos(p, num) {
  const lic = p > 0 ? String(driverlicencestring(p) || '').trim() : '';
  const sr = lic.match(/\d+(\.\d+)?/);
  const ir = p > 0 ? parseFloat(driveriracingirating(p)) : 0;
  return {
    num: num ? '#' + num : '',
    l: lic.charAt(0).toUpperCase(),
    s: sr ? sr[0] : '',
    r: ir > 0 ? (ir / 1000).toFixed(1) + 'k' : ''
  };
}

const yo = getplayerleaderboardposition();
const res = { me: datos(yo, yo > 0 ? String(drivercarnumber(yo) || '') : '') };
['Ahead', 'Behind'].forEach(function (lado) {
  for (let i = 0; i < 3; i++) {
    const slot = 'Driver' + lado + '_0' + i;
    const nombre = String($prop(P + slot + '_Name') || '');
    const num = String($prop(P + slot + '_CarNumber') || '');
    const p = nombre ? porCoche[nombre + '|' + num] : 0;
    res[slot] = nombre ? datos(p || 0, num) : { num: '', l: '', s: '', r: '' };
  }
});
return JSON.stringify(res);
