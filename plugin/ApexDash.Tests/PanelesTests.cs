using System.Collections.Generic;
using System.Linq;
using ApexDash.Core;
using Xunit;

namespace ApexDash.Tests
{
    public class PanelesTests
    {
        private static Vista V(string clave) => Vista.Todas.Single(v => v.Clave == clave);

        private static string[] Claves(Dictionary<string, List<string>> g, string panel) =>
            Paneles.Elegidas(g, panel).Select(v => v.Clave).ToArray();

        [Fact]
        public void CadaPanelTieneSuSeleccion()
        {
            var g = new Dictionary<string, List<string>>();
            Assert.True(Paneles.Cambiar(g, "qualy_i", V("relative"), true));
            Assert.Equal(new[] { "relative", "tiempos" }, Claves(g, "qualy_i"));
            Assert.Equal(new[] { "tiempos" }, Claves(g, "practica_i"));
        }

        [Fact]
        public void NoQuitaLaUltima()
        {
            var g = new Dictionary<string, List<string>>();
            Assert.False(Paneles.Cambiar(g, "qualy_d", V("clasificacion"), false));
            Assert.Equal(new[] { "clasificacion" }, Claves(g, "qualy_d"));
        }

        [Fact]
        public void PasaDeUnaAOtraYVuelve()
        {
            var elegidas = Paneles.Elegidas(new Dictionary<string, List<string>>(), "carrera_d");
            Assert.Equal("mapa", Paneles.Siguiente(elegidas, "pedales"));
            Assert.Equal("pedales", Paneles.Siguiente(elegidas, "mapa"));
            Assert.Equal("pedales", Paneles.Siguiente(elegidas, "relative"));
        }

        [Fact]
        public void MigraLasOcultas()
        {
            var g = new Dictionary<string, List<string>>();
            var ocultas = new HashSet<string> { "relative" };
            Paneles.Migrar(g, ocultas);
            Assert.Equal(new[] { "gaps", "tiempos" }, Claves(g, "carrera_i"));
            Assert.Empty(ocultas);
        }
    }
}
