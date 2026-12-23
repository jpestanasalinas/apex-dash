using System.Collections.Generic;
using ApexDash.Core;
using Xunit;

namespace ApexDash.Tests
{
    public class VistasTests
    {
        [Fact]
        public void OcultaYVuelveAMostrar()
        {
            var ocultas = new HashSet<string>();
            var relative = Vista.Izquierda[1];
            Assert.True(Vista.Cambiar(ocultas, Vista.Izquierda, relative, false));
            Assert.Contains("relative", ocultas);
            Assert.True(Vista.Cambiar(ocultas, Vista.Izquierda, relative, true));
            Assert.Empty(ocultas);
        }

        [Fact]
        public void NoOcultaLaUltimaDeUnLado()
        {
            var ocultas = new HashSet<string>();
            Assert.True(Vista.Cambiar(ocultas, Vista.Derecha, Vista.Derecha[0], false));
            Assert.False(Vista.Cambiar(ocultas, Vista.Derecha, Vista.Derecha[1], false));
            Assert.Equal(new[] { "pedales" }, ocultas);
        }
    }
}
