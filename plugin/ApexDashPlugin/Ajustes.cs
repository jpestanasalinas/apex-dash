using System.Collections.Generic;

namespace ApexDash
{
    /// <summary>Lo que se guarda del panel de ajustes (PluginsData/Common/ApexDashPlugin.Ajustes.json).</summary>
    public class Ajustes
    {
        public bool SoloSesion { get; set; }
        public bool GuardarHistorial { get; set; } = true;
        public bool PantallaQualy { get; set; } = true;
        public bool PantallaPractica { get; set; } = true;
        public string Nombre { get; set; } = "";
        public string Dorsal { get; set; } = "";
        public string Tema { get; set; } = "";
        /// <summary>Vistas de cada panel ("qualy_d"); los que faltan salen como de serie.</summary>
        public Dictionary<string, List<string>> Paneles { get; set; } = new Dictionary<string, List<string>>();
        /// <summary>De versiones anteriores: se pasa a Paneles al arrancar.</summary>
        public HashSet<string> Ocultas { get; set; } = new HashSet<string>();
    }
}
