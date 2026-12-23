using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;

namespace ApexDash.Core
{
    /// <summary>Color de acento del dashboard. El original es el cian, que el dashboard trae de serie.</summary>
    public sealed class Tema
    {
        private Tema(string nombre, string hex) { Nombre = nombre; Hex = hex; }

        public string Nombre { get; }
        public string Hex { get; }   // RRGGBB

        public static readonly IReadOnlyList<Tema> Todos = new[]
        {
            new Tema("Original", "00B8D4"), new Tema("Gules", "C1272D"), new Tema("Borgoña", "A33B5E"),
            new Tema("Púrpura", "8E5FC2"), new Tema("Lapislázuli", "4A74C9"), new Tema("Verdigrís", "3FA58E"),
            new Tema("Musgo", "7C9A3D"), new Tema("Oro viejo", "C9A227"), new Tema("Cobre", "C0723A"),
        };

        /// <summary>El tema con ese nombre; el original si no existe.</summary>
        public static Tema De(string nombre) => Todos.FirstOrDefault(t => t.Nombre == nombre) ?? Todos[0];

        // null con el original: el dashboard usa entonces sus propios colores
        public string Color => this == Todos[0] ? null : "#FF" + Hex;

        /// <summary>Version apagada, para el fondo de la fila resaltada.</summary>
        public string ColorOscuro => this == Todos[0] ? null : "#FF" + string.Concat(Enumerable.Range(0, 3).Select(
            i => ((int)(int.Parse(Hex.Substring(i * 2, 2), NumberStyles.HexNumber) * 0.32)).ToString("X2")));
    }
}
