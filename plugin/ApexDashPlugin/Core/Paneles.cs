using System.Collections.Generic;
using System.Linq;

namespace ApexDash.Core
{
    /// <summary>Lo que se puede ver en un panel. Las claves son las de las vistas de generar_apex_dash.py.</summary>
    public class Vista
    {
        public string Clave { get; }
        public string Nombre { get; }

        private Vista(string clave, string nombre)
        {
            Clave = clave;
            Nombre = nombre;
        }

        public static readonly IReadOnlyList<Vista> Todas = new[]
        {
            new Vista("gaps", "Gaps delante y detrás"),
            new Vista("relative", "Relative"),
            new Vista("tiempos", "Tiempos de vuelta"),
            new Vista("pedales", "Pedales"),
            new Vista("mapa", "Mapa del circuito"),
            new Vista("clasificacion", "Posición y pole"),
            new Vista("neumaticos", "Neumáticos (iRacing: en boxes)"),
            new Vista("curvas", "Dónde pierdes tiempo"),
        };
    }

    /// <summary>
    /// Vistas elegidas en cada panel de Carrera, Qualy y Practica. Un panel se identifica por pantalla y lado
    /// ("qualy_d"). Solo se guardan los paneles que el usuario ha cambiado.
    /// </summary>
    public static class Paneles
    {
        private static readonly Dictionary<string, string[]> Defecto = new Dictionary<string, string[]>
        {
            { "carrera_i", new[] { "gaps", "relative", "tiempos" } },
            { "carrera_d", new[] { "pedales", "mapa" } },
            { "qualy_i", new[] { "tiempos" } },
            { "qualy_d", new[] { "clasificacion" } },
            { "practica_i", new[] { "tiempos" } },
            { "practica_d", new[] { "curvas" } },
        };

        public static IEnumerable<string> Todos => Defecto.Keys;

        /// <summary>Las vistas de un panel, en el orden en que se pasa de una a otra. Nunca vacia.</summary>
        public static List<Vista> Elegidas(IDictionary<string, List<string>> guardadas, string panel)
        {
            if (guardadas.TryGetValue(panel, out var claves) && claves != null)
            {
                var elegidas = Vista.Todas.Where(v => claves.Contains(v.Clave)).ToList();
                if (elegidas.Count > 0) return elegidas;
            }
            return Vista.Todas.Where(v => Defecto[panel].Contains(v.Clave)).ToList();
        }

        /// <summary>Pone o quita una vista de un panel. No deja quitar la ultima.</summary>
        public static bool Cambiar(IDictionary<string, List<string>> guardadas, string panel, Vista vista, bool visible)
        {
            var claves = Elegidas(guardadas, panel).Select(v => v.Clave).ToList();
            if (!visible && claves.Count == 1 && claves[0] == vista.Clave) return false;
            claves.Remove(vista.Clave);
            if (visible) claves.Add(vista.Clave);
            guardadas[panel] = claves;
            return true;
        }

        /// <summary>La vista que sigue a la actual; la primera si la actual ya no esta elegida.</summary>
        public static string Siguiente(IReadOnlyList<Vista> elegidas, string actual) =>
            elegidas[(Posicion(elegidas, actual) + 1) % elegidas.Count].Clave;

        /// <summary>Indice de la vista actual, o -1 si ya no esta elegida.</summary>
        public static int Posicion(IReadOnlyList<Vista> elegidas, string actual)
        {
            for (int i = 0; i < elegidas.Count; i++)
                if (elegidas[i].Clave == actual) return i;
            return -1;
        }

        /// <summary>Pasa a los paneles de Carrera las vistas ocultas que guardaban las versiones anteriores.</summary>
        public static void Migrar(IDictionary<string, List<string>> guardadas, ICollection<string> ocultas)
        {
            if (ocultas.Count == 0) return;
            foreach (var panel in new[] { "carrera_i", "carrera_d" })
                if (!guardadas.ContainsKey(panel))
                    guardadas[panel] = Defecto[panel].Where(c => !ocultas.Contains(c)).ToList();
            ocultas.Clear();
        }
    }
}
