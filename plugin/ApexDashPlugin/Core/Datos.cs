using System;
using System.Collections.Generic;
using Newtonsoft.Json;

namespace ApexDash.Core
{
    /// <summary>Lectura del juego en un instante.</summary>
    public struct Muestra
    {
        public long AhoraMs;
        public double Posicion;          // 0..1 (o 0..100)
        public int Vueltas;              // vueltas completadas
        public double Velocidad, Acelerador, Freno;
        public double TiempoActual, UltimaVuelta;   // segundos; 0 = sin tiempo
        public bool Abs, Tc;
        public double LongitudPista;     // metros; 0 = desconocida
        public bool Anulada;             // el juego ha invalidado la vuelta en curso
        public string Juego, Circuito, Coche;   // vacio = todavia desconocido
        public double Combustible;       // 0 = desconocido
        public string UnidadCombustible;
        public double TemperaturaPista;  // 0 = desconocida
        public string UnidadTemperatura;
        public bool EnBoxes;             // en el pit lane o parado en boxes
        public Func<double?> Incidentes; // solo se consulta al empezar y al cerrar una vuelta
        public Func<bool> Mojado;        // igual; null = el juego no lo dice
    }

    public static class Tiempo
    {
        public static string Texto(double s) => TimeSpan.FromSeconds(s).ToString(@"m\:ss\.fff");

        /// <summary>Segundos de un tiempo de SimHub; los negativos significan "sin tiempo".</summary>
        public static double Segundos(TimeSpan t)
        {
            if (t < TimeSpan.Zero) return 0;
            return t.Hours * 3600 + t.Minutes * 60 + (t.Ticks % TimeSpan.TicksPerMinute) / (double)TimeSpan.TicksPerSecond;
        }
    }

    // ---- JSON que lee pitwall_apex.py: los nombres cortos son el contrato con el dashboard ----

    public class Salida
    {
        [JsonProperty("l")] public Grafico Ultima;
        [JsonProperty("b")] public Grafico Referencia;
        [JsonProperty("lt")] public double TiempoUltima;
        [JsonProperty("bt")] public double TiempoReferencia;
        [JsonProperty("lv")] public bool UltimaValida;
        [JsonProperty("bv")] public bool ReferenciaValida;
        [JsonProperty("e")] public Analisis Analisis;
        [JsonProperty("st")] public string Estado;
    }

    public class Grafico
    {
        [JsonProperty("s")] public int[] Velocidad;
        [JsonProperty("t")] public int[] Acelerador;
        [JsonProperty("b")] public int[] Freno;
    }

    public class Analisis
    {
        [JsonProperty("lt")] public double Tiempo;
        [JsonProperty("rt")] public double TiempoReferencia;
        [JsonProperty("lv")] public bool Valida;
        [JsonProperty("why")] public string Motivo;
        [JsonProperty("rv")] public bool ReferenciaValida;
        [JsonProperty("n")] public int NumCurvas;
        [JsonProperty("ab")] public int Abs;
        [JsonProperty("tc")] public int Tc;
        [JsonProperty("c")] public List<Curva> Curvas;
    }

    public class Curva
    {
        [JsonProperty("k")] public int Numero;
        [JsonProperty("dt")] public double? Perdida;      // s; positivo = mas lento que la referencia
        [JsonProperty("vl")] public int VMin;
        [JsonProperty("vr")] public int? VMinReferencia;
        [JsonProperty("bd")] public int? Frenada;         // m respecto a la referencia
        [JsonProperty("td")] public int? Gas;             // m respecto a la referencia
        [JsonProperty("ab")] public int Abs;
        [JsonProperty("tc")] public int Tc;
        [JsonProperty("m")] public string Consejo;
    }
}
