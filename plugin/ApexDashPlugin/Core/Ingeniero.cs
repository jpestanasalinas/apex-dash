using System;
using System.Collections.Generic;
using System.Linq;

namespace ApexDash.Core
{
    /// <summary>Detecta las curvas y compara una vuelta con la referencia, curva a curva.</summary>
    internal static class Ingeniero
    {
        private const int M = VueltaEnCurso.M;

        private struct Limites { public int A, B; }     // frenada .. final de la recta de salida

        private struct Datos
        {
            public double VMin, Abs, Tc;
            public int? Frenada, Gas;                   // tramos desde el inicio de la curva (Frenada puede ser negativa)
        }

        public static Analisis Analizar(VueltaCerrada v, double tiempo, VueltaCerrada re, double tiempoRef,
                                        string motivo, bool refValida, double longitudPista)
        {
            var curvas = BuscarCurvas((re ?? v).S);
            double metros = Longitud(re ?? v, longitudPista) / M;
            var lista = curvas.Select((c, k) => Comparar(v, re, c, k + 1, metros)).ToList();
            // con referencia, de la que mas tiempo pierde a la que menos; sin ella, por uso de ABS y TC
            lista = (re != null ? lista.OrderByDescending(c => c.Perdida)
                                : lista.OrderByDescending(c => c.Abs + c.Tc).ThenBy(c => c.Numero)).ToList();
            return new Analisis
            {
                Tiempo = tiempo, TiempoReferencia = re != null ? tiempoRef : 0,
                Valida = motivo == "", Motivo = motivo, ReferenciaValida = re == null || refValida,
                NumCurvas = curvas.Count,
                Abs = Num.Redondear(MediaSi(v.Abs, v.B, Todos()) * 100),
                Tc = Num.Redondear(MediaSi(v.Tc, v.T, Todos()) * 100),
                Curvas = lista,
            };
        }

        private static Curva Comparar(VueltaCerrada v, VueltaCerrada re, Limites c, int numero, double metros)
        {
            var x = Medir(v, c);
            var o = new Curva { Numero = numero, VMin = Num.Redondear(x.VMin),
                                Abs = Num.Redondear(x.Abs * 100), Tc = Num.Redondear(x.Tc * 100) };
            double dt = 0, dv = 0;
            double? frenada = null, gas = null;
            if (re != null)
            {
                var y = Medir(re, c);
                dt = TiempoEntre(v, c) - TiempoEntre(re, c);
                dv = x.VMin - y.VMin;
                if (metros > 0)
                {
                    frenada = (x.Frenada - y.Frenada) * metros;
                    gas = (x.Gas - y.Gas) * metros;
                }
                o.Perdida = Math.Floor(dt * 1000 + 0.5) / 1000;
                o.VMinReferencia = Num.Redondear(y.VMin);
                if (frenada.HasValue) o.Frenada = Num.Redondear(frenada.Value);
                if (gas.HasValue) o.Gas = Num.Redondear(gas.Value);
            }
            o.Consejo = Consejo(re != null, dt, o.Abs, o.Tc, dv, frenada, gas);
            return o;
        }

        private static string Consejo(bool hayRef, double dt, int abs, int tc, double dv, double? frenada, double? gas)
        {
            if (abs >= 40) return $"ABS {abs}% en frenada: menos presion";
            if (tc >= 30) return $"TC {tc}% en salida: gas progresivo";
            if (!hayRef) return abs >= 15 ? $"ABS {abs}% en frenada" : tc >= 10 ? $"TC {tc}% en salida" : "";
            if (dt <= -0.05) return "Ganas tiempo aqui";
            if (dt < 0.05) return "OK";
            if (frenada <= -10) return $"Frenas {Num.Redondear(-frenada.Value)} m antes";
            if (frenada >= 10 && dv <= -2) return "Frenas tarde y pierdes vertice";
            if (dv <= -2) return $"Paso por curva {Num.Redondear(dv)} km/h";
            if (gas >= 10) return $"Aceleras {Num.Redondear(gas.Value)} m tarde";
            return "Salida mas lenta";
        }

        private static List<Limites> BuscarCurvas(double[] s)
        {
            // minimos de velocidad con al menos 12 km/h de caida antes y de subida despues
            var v = Suavizar(s);
            const int ventana = M / 40, alcance = M / 10;
            var minimos = new List<int>();
            for (int i = 0; i < M; i++)
            {
                bool ok = true;
                for (int k = 1; k <= ventana && ok; k++) if (v[W(i + k)] < v[i] || v[W(i - k)] <= v[i]) ok = false;
                if (!ok) continue;
                double antes = 0, despues = 0;
                for (int k = 1; k <= alcance; k++)
                {
                    antes = Math.Max(antes, v[W(i - k)]);
                    despues = Math.Max(despues, v[W(i + k)]);
                }
                if (antes - v[i] >= 12 && despues - v[i] >= 12) minimos.Add(i);
            }
            // limites: velocidad maxima entre dos curvas (fin de recta = inicio de la frenada)
            var fin = new int[minimos.Count];
            for (int k = 0; k < fin.Length; k++)
            {
                int sig = k + 1 < fin.Length ? minimos[k + 1] : minimos[0] + M;
                int mejor = minimos[k] + 1;
                for (int i = minimos[k] + 1; i < sig; i++) if (v[W(i)] > v[W(mejor)]) mejor = i;
                fin[k] = W(mejor);
            }
            return fin.Select((b, k) => new Limites { A = fin[(k - 1 + fin.Length) % fin.Length], B = b }).ToList();
        }

        private static Datos Medir(VueltaCerrada v, Limites c)
        {
            int n = W(c.B - c.A);
            if (n == 0) n = M;
            double vmin = 1e9;
            int vertice = 0;
            for (int k = 0; k < n; k++)
            {
                double x = v.S[W(c.A + k)];
                if (x < vmin) { vmin = x; vertice = k; }
            }
            var o = new Datos { VMin = vmin };
            for (int k = 0; k <= vertice && o.Frenada == null; k++) if (v.B[W(c.A + k)] >= 15) o.Frenada = k;
            // la curva empieza donde frena la referencia: si esta vuelta ya venia frenando, busca hacia atras donde empezo
            if (o.Frenada == 0) while (o.Frenada > -M / 10 && v.B[W(c.A + o.Frenada.Value - 1)] >= 15) o.Frenada--;
            int inicio = Math.Min(0, o.Frenada ?? 0);
            for (int k = vertice; k < n && o.Gas == null; k++) if (v.T[W(c.A + k)] >= 90) o.Gas = k;
            o.Abs = MediaSi(v.Abs, v.B, Enumerable.Range(c.A + inicio, vertice - inicio + 1));
            o.Tc = MediaSi(v.Tc, v.T, Enumerable.Range(c.A + vertice, n - vertice));
            return o;
        }

        /// <summary>Media de `valor` en los tramos donde se pisa el pedal (mas del 5 %).</summary>
        private static double MediaSi(double[] valor, double[] pedal, IEnumerable<int> tramos)
        {
            double suma = 0;
            int n = 0;
            foreach (int t in tramos)
            {
                int i = W(t);
                if (pedal[i] > 5) { suma += valor[i]; n++; }
            }
            return n > 0 ? suma / n : 0;
        }

        private static IEnumerable<int> Todos() => Enumerable.Range(0, M);

        private static double TiempoEntre(VueltaCerrada v, Limites c) =>
            c.A < c.B ? v.Tm[c.B] - v.Tm[c.A] : v.Tm[M] - v.Tm[c.A] + v.Tm[c.B];

        private static double Longitud(VueltaCerrada v, double pista)
        {
            if (pista > 100) return pista;
            double d = 0;
            for (int i = 0; i < M; i++) d += v.S[i] / 3.6 * (v.Tm[i + 1] - v.Tm[i]);
            return d > 100 ? d : 0;
        }

        private static double[] Suavizar(double[] v)
        {
            var o = new double[M];
            for (int i = 0; i < M; i++)
            {
                double s = 0;
                for (int k = -3; k <= 3; k++) s += v[W(i + k)];
                o[i] = s / 7;
            }
            return o;
        }

        private static int W(int i) => ((i % M) + M) % M;
    }
}
