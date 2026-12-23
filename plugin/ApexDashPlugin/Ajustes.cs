using System.Collections.Generic;

namespace ApexDash
{
    /// <summary>Lo que se guarda del panel de ajustes (PluginsData/Common/ApexDashPlugin.Ajustes.json).</summary>
    public class Ajustes
    {
        public bool SoloSesion { get; set; }
        public bool GuardarHistorial { get; set; } = true;
        public string Nombre { get; set; } = "";
        public string Dorsal { get; set; } = "";
        public string Tema { get; set; } = "";
        public HashSet<string> Ocultas { get; set; } = new HashSet<string>();
    }
}
