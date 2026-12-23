using System.Linq;

namespace ApexDash.Core
{
    /// <summary>Nombre y dorsal de la pantalla de espera, ajustados a lo que cabe en ella.</summary>
    public static class Piloto
    {
        public const int MaxNombre = 24, MaxDorsal = 3;

        /// <summary>Sin espacios sobrantes y con un maximo de MaxNombre letras.</summary>
        public static string Nombre(string s)
        {
            var limpio = string.Join(" ", (s ?? "").Split((char[])null, System.StringSplitOptions.RemoveEmptyEntries));
            return limpio.Length > MaxNombre ? limpio.Substring(0, MaxNombre).TrimEnd() : limpio;
        }

        /// <summary>Solo cifras, hasta MaxDorsal. Es texto para conservar los ceros (007).</summary>
        public static string Dorsal(string s) =>
            new string((s ?? "").Where(c => c >= '0' && c <= '9').Take(MaxDorsal).ToArray());
    }
}
