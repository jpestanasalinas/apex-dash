using System;
using System.Collections.Generic;
using ApexDash.Core;

namespace ApexDash.Tests
{
    public class Opciones
    {
        public int Semilla = 1, Vueltas = 5, PasoMs = 50;
        public int RetrasoContadorMs;            // negativo: el contador se adelanta a la posicion
        public int RetrasoOficialMs = 400;
        public double Longitud = 4500;
        public bool SinCronometro, EnPorcentaje, SinCurvas, SinIncidentes;
        public HashSet<int> SinTiempo = new HashSet<int>();
        public HashSet<int> ConIncidente = new HashSet<int>();
        public HashSet<int> Anuladas = new HashSet<int>();
        public string Circuito, Coche;           // null = el juego no los da
        public Func<bool> Mojado;
        public double ConsumoVuelta;             // 0 = el juego no da el combustible
        public HashSet<int> PorBoxes = new HashSet<int>();   // en esas vueltas pasa por el pit lane y reposta
        public int VueltaABoxes = -1;            // en esa vuelta el coche salta a meta sin que cuente
        public int SaltoEnVuelta = -1;           // en esa vuelta faltan datos del 30 % de la pista
        public int SesionNuevaTras = -1;
    }

    /// <summary>Vueltas sinteticas: velocidad con 7 curvas, pedales coherentes y ruido entre vueltas.</summary>
    public static class Simulador
    {
        private static readonly double[] Curvas = { 0.02, 0.17, 0.30, 0.38, 0.56, 0.74, 0.91 };

        public static List<Muestra> Generar(Opciones o)
        {
            var azar = new Random(o.Semilla);
            var res = new List<Muestra>();
            long ahora = 1700000000000, inicioVuelta = ahora - 60000;
            double pos = 0.6, oficial = 0, incidentes = 0;
            int contador = 0;
            double combustible = 60;
            var pendientes = new List<(long cuando, Action hacer)>();

            for (int v = 0; v <= o.Vueltas; v++)
            {
                if (v == o.SesionNuevaTras) { contador = 0; oficial = 0; incidentes = 0; pendientes.Clear(); }
                var prof = new double[Curvas.Length];
                var desp = new double[Curvas.Length];
                for (int k = 0; k < Curvas.Length; k++)
                {
                    prof[k] = 80 + 12 * k + azar.NextDouble() * 14;
                    desp[k] = (azar.NextDouble() - 0.5) * 0.012;
                }
                double ritmo = 0.97 + azar.NextDouble() * 0.06;
                bool adelantado = false, saltado = false, repostado = false;
                while (true)
                {
                    double vel = Velocidad(pos, prof, desp, o.SinCurvas) * ritmo;
                    double pend = Velocidad(Frac(pos + 0.004), prof, desp, o.SinCurvas) * ritmo - vel;
                    double freno = pend < -1 ? Math.Min(100, -pend * 9) : 0;
                    double gas = pend < -0.3 ? 0 : Math.Min(100, 55 + pend * 14 + azar.NextDouble() * 5);
                    for (int i = 0; i < pendientes.Count;)
                        if (pendientes[i].cuando <= ahora) { pendientes[i].hacer(); pendientes.RemoveAt(i); } else i++;
                    double inc = incidentes;
                    res.Add(new Muestra
                    {
                        AhoraMs = ahora, Posicion = o.EnPorcentaje ? pos * 100 : pos, Vueltas = contador,
                        Velocidad = vel, Acelerador = gas, Freno = freno,
                        TiempoActual = o.SinCronometro ? 0 : Tiempo.Segundos(TimeSpan.FromMilliseconds(ahora - inicioVuelta)),
                        UltimaVuelta = oficial, Abs = freno > 45 && azar.NextDouble() < 0.5,
                        Tc = pend > 1 && azar.NextDouble() < 0.25, LongitudPista = o.Longitud,
                        // la anulacion llega a media vuelta y dura hasta un poco despues de meta
                        Anulada = (o.Anuladas.Contains(v) && pos > 0.4) || (o.Anuladas.Contains(v - 1) && pos < 0.01),
                        Juego = "Prueba", Circuito = o.Circuito, Coche = o.Coche, Mojado = o.Mojado,
                        Combustible = o.ConsumoVuelta > 0 ? combustible : 0, UnidadCombustible = "Liters",
                        TemperaturaPista = 30, UnidadTemperatura = "Celsius",
                        EnBoxes = o.PorBoxes.Contains(v) && pos > 0.5 && pos < 0.52,
                        Incidentes = () => o.SinIncidentes ? (double?)null : inc,
                    });
                    ahora += o.PasoMs + azar.Next(0, 4);
                    double paso = vel / 3.6 * o.PasoMs / 1000 / 4500;
                    pos += paso;
                    combustible -= paso * o.ConsumoVuelta;
                    if (o.PorBoxes.Contains(v) && pos > 0.51 && !repostado) { combustible += 20; repostado = true; }
                    if (v == o.VueltaABoxes && pos > 0.95) { pos = 0.05; break; }
                    if (v == o.SaltoEnVuelta && !saltado && pos > 0.4) { pos += 0.3; saltado = true; }
                    if (o.ConIncidente.Contains(v) && pos > 0.5 && pos < 0.51) incidentes++;
                    if (o.RetrasoContadorMs < 0 && !adelantado && pos > 0.995) { contador++; adelantado = true; }
                    if (pos < 1) continue;
                    pos -= 1;
                    double t = Math.Round((ahora - inicioVuelta) / 1000.0, 3);
                    inicioVuelta = ahora;
                    if (!adelantado) pendientes.Add((ahora + o.RetrasoContadorMs, () => contador++));
                    if (!o.SinTiempo.Contains(v)) pendientes.Add((ahora + o.RetrasoOficialMs, () => oficial = t));
                    break;
                }
            }
            return res;
        }

        private static double Velocidad(double p, double[] prof, double[] desp, bool plano)
        {
            if (plano) return 200;
            double v = 250;
            for (int k = 0; k < Curvas.Length; k++)
            {
                double d = Math.Abs(p - Curvas[k] - desp[k]);
                d = Math.Min(d, 1 - d);
                v -= prof[k] * Math.Exp(-d * d / (2 * 0.018 * 0.018));
            }
            return Math.Max(45, v);
        }

        private static double Frac(double x) => x - Math.Floor(x);
    }
}
