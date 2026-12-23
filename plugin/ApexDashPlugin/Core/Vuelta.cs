using System;
using System.Linq;

namespace ApexDash.Core
{
    /// <summary>Vuelta en curso, dividida en M tramos por posicion en pista. -1 = tramo sin dato.</summary>
    internal class VueltaEnCurso
    {
        public const int N = 100;      // tramos de los graficos
        public const int M = 400;      // tramos del analisis (multiplo de N)
        private const int R = M / N;

        public readonly double[] S = Vacio(), T = Vacio(), B = Vacio(), Tm = Vacio();
        public readonly int[] Lecturas = new int[M], Abs = new int[M], Tc = new int[M];
        public readonly long InicioMs;
        public readonly double? Incidentes;
        public readonly bool Completa;     // empezo en meta
        public readonly bool Mojado;       // al empezarla
        public bool Anulada;
        public bool Boxes;                 // paso por el pit lane o reposto
        private readonly double combustibleInicio;
        private double combustible;

        public VueltaEnCurso(Muestra m, bool completa)
        {
            InicioMs = m.AhoraMs;
            Incidentes = m.Incidentes?.Invoke();
            Mojado = m.Mojado?.Invoke() ?? false;
            Completa = completa;
            combustibleInicio = combustible = m.Combustible;
        }

        public void Combustible(Muestra m)
        {
            // sube mas de lo que oscila la lectura: ha repostado
            if (m.EnBoxes || m.Combustible > combustible + 0.3) Boxes = true;
            combustible = m.Combustible;
        }

        /// <summary>Lo gastado en la vuelta, o null si no se puede saber. Se llama con la primera lectura tras meta.</summary>
        public double? Consumo(double ahora)
        {
            double c = combustibleInicio - ahora;
            return Completa && !Boxes && ahora > 0 && c > 0.01 ? Math.Round(c, 3) : (double?)null;
        }

        private static double[] Vacio() => Enumerable.Repeat(-1.0, M).ToArray();

        public int TramosConDatos()
        {
            int n = 0;
            for (int j = 0; j < N; j++)
                for (int q = j * R; q < (j + 1) * R; q++)
                    if (S[q] >= 0) { n++; break; }
            return n;
        }

        public Grafico Grafico() => new Grafico { Velocidad = Reducir(S), Acelerador = Reducir(T), Freno = Reducir(B) };

        private static int[] Reducir(double[] v)
        {
            var o = new int[N];
            for (int j = 0; j < N; j++)
            {
                double suma = 0;
                int n = 0;
                for (int q = j * R; q < (j + 1) * R; q++) if (v[q] >= 0) { suma += v[q]; n++; }
                o[j] = n > 0 ? Num.Redondear(suma / n) : -1;
            }
            return o;
        }

        /// <summary>Rellena huecos e interpola los tiempos de paso para poder analizarla.</summary>
        public VueltaCerrada Cerrar(double tiempo)
        {
            var tm = Enumerable.Repeat(-1.0, M + 1).ToArray();
            double ultimo = 0;
            for (int i = 0; i < M; i++)
            {
                // descarta los incoherentes: valor viejo al cruzar meta, saltos atras
                double v = Tm[i];
                if (v < 0 || v < ultimo || v > tiempo + 0.5 || v > (i + 1) / (double)M * tiempo * 3 + 2) continue;
                tm[i] = v;
                ultimo = v;
            }
            if (tm[0] < 0) tm[0] = 0;
            tm[M] = tiempo;
            int p = 0;
            for (int i = 1; i <= M; i++)
            {
                if (tm[i] < 0) continue;
                for (int k = p + 1; k < i; k++) tm[k] = tm[p] + (tm[i] - tm[p]) * (k - p) / (i - p);
                p = i;
            }
            return new VueltaCerrada
            {
                S = Rellenar(S), T = Rellenar(T), B = Rellenar(B), Tm = tm,
                Abs = Proporcion(Abs), Tc = Proporcion(Tc),
            };
        }

        private double[] Proporcion(int[] activo) =>
            activo.Select((a, i) => Lecturas[i] > 0 ? a / (double)Lecturas[i] : 0).ToArray();

        private static double[] Rellenar(double[] v)
        {
            int primero = Array.FindIndex(v, x => x >= 0);
            if (primero < 0) return new double[M];
            var o = (double[])v.Clone();
            for (int i = 0; i < primero; i++) o[i] = o[primero];
            for (int i = primero + 1; i < M; i++) if (o[i] < 0) o[i] = o[i - 1];
            return o;
        }
    }

    /// <summary>Vuelta terminada y sin huecos. Tm tiene M + 1 valores: el ultimo es el tiempo de vuelta.</summary>
    internal class VueltaCerrada
    {
        public double[] S, T, B, Tm, Abs, Tc;
    }

    internal static class Num
    {
        /// <summary>Redondeo de Math.round de JavaScript (.5 siempre hacia arriba).</summary>
        public static int Redondear(double x) => (int)Math.Floor(x + 0.5);
    }
}
