using System;
using System.Collections.Generic;
using System.Linq;
using ApexDash.Core;
using Newtonsoft.Json.Linq;
using Xunit;

namespace ApexDash.Tests
{
    /// <summary>
    /// Dos vueltas iguales salvo la curva 2, que en la segunda se frena antes o despues. Se acelera hasta
    /// frenar, asi que la frenada de la referencia empieza justo en el limite entre dos curvas.
    /// </summary>
    public class FrenadaTests
    {
        private const double L = 2400;
        private static readonly double[] Centro = { 300, 750, 1200, 1650, 2100 }, VMin = { 90, 110, 80, 120, 100 };

        [Theory]
        [InlineData(0)]
        [InlineData(25)]
        [InlineData(60)]
        [InlineData(-20)]
        public void MideLosMetrosDeFrenadaAdelantada(int metros)
        {
            var js = new GrabadoraJs();
            var cs = new GrabadoraVueltas();
            string a = null, b = null;
            foreach (var m in Vueltas(metros)) { a = js.Actualizar(m); b = cs.Actualizar(m); }
            foreach (var json in new[] { a, b })
            {
                var curvas = JObject.Parse(json)["e"]["c"];
                Assert.Equal(5, curvas.Count());
                foreach (var c in curvas)
                {
                    // al venir acelerando, mover la curva de frenada x metros mueve su inicio x * 22 / (22 + 10)
                    int esperado = (int)c["k"] == 2 ? (int)Math.Round(-metros * 22 / 32.0) : 0;
                    Assert.InRange((int)c["bd"], esperado - 7, esperado + 7);   // un tramo son 6 m
                }
            }
        }

        private static IEnumerable<Muestra> Vueltas(double adelanto)
        {
            double s = 0.8 * L, t = 0, inicio = 0, ultima = 0;
            for (int vuelta = 0, i = 0; vuelta < 3 || s < 0.1 * L; i++)
            {
                double v = 230 / 3.6, gas = 100, freno = 0;
                for (int k = 0; k < 5; k++)
                {
                    double x = vuelta == 2 && k == 1 ? adelanto : 0, vm = VMin[k] / 3.6, d = s - Centro[k];
                    if (d > L / 2) d -= L;
                    if (d < -L / 2) d += L;
                    // velocidad constante entre el final de la frenada y el centro de la curva
                    double u = d < -x ? Math.Sqrt(vm * vm + 22 * (-x - d)) : d <= 0 ? vm - 0.01 * d : Math.Sqrt(vm * vm + 10 * d);
                    if (u < v) { v = u; gas = d < -x ? 0 : d <= 0 ? 30 : 100; freno = d < -x ? 85 : 0; }
                }
                if (i % 20 == 0)
                    yield return new Muestra
                    {
                        AhoraMs = 1700000000000 + i, Posicion = s / L, Vueltas = vuelta, Velocidad = v * 3.6, Acelerador = gas,
                        Freno = freno, TiempoActual = t - inicio, UltimaVuelta = ultima, LongitudPista = L, Incidentes = () => null,
                    };
                t += 0.001;
                s += v * 0.001;
                if (s < L) continue;
                s -= L;
                ultima = t - inicio;
                inicio = t;
                vuelta++;
            }
        }
    }
}
