using System.Collections.Generic;
using System.Linq;

namespace ApexDash.Core
{
    /// <summary>
    /// Vistas de los paneles tactiles de Carrera que se pueden ocultar. Las claves son las de LEFT_VIEWS y
    /// RIGHT_VIEWS en generar_apex_dash.py. Se guardan las ocultas, para que una vista nueva salga de serie.
    /// </summary>
    public class Vista
    {
        public string Clave { get; }
        public string Nombre { get; }

        private Vista(string clave, string nombre)
        {
            Clave = clave;
            Nombre = nombre;
        }

        public static readonly IReadOnlyList<Vista> Izquierda = new[]
        {
            new Vista("gaps", "Gaps delante y detrás"),
            new Vista("relative", "Relative"),
            new Vista("tiempos", "Tiempos de vuelta"),
        };

        public static readonly IReadOnlyList<Vista> Derecha = new[]
        {
            new Vista("pedales", "Pedales"),
            new Vista("mapa", "Mapa del circuito"),
        };

        /// <summary>Muestra u oculta una vista. No deja ocultar la ultima visible de un lado.</summary>
        public static bool Cambiar(ISet<string> ocultas, IReadOnlyList<Vista> lado, Vista vista, bool visible)
        {
            if (visible) ocultas.Remove(vista.Clave);
            else if (lado.Any(v => v != vista && !ocultas.Contains(v.Clave))) ocultas.Add(vista.Clave);
            else return false;
            return true;
        }
    }
}
