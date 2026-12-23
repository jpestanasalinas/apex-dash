using ApexDash.Core;
using Xunit;

namespace ApexDash.Tests
{
    public class PilotoTests
    {
        [Theory]
        [InlineData(null, "")]
        [InlineData("  Alex   Martín ", "Alex Martín")]
        [InlineData("Maximiliano Fernández de Córdoba", "Maximiliano Fernández de")]
        public void Nombre(string entrada, string esperado) => Assert.Equal(esperado, Piloto.Nombre(entrada));

        [Theory]
        [InlineData(null, "")]
        [InlineData("007", "007")]
        [InlineData("#2a7 ", "27")]
        [InlineData("12345", "123")]
        public void Dorsal(string entrada, string esperado) => Assert.Equal(esperado, Piloto.Dorsal(entrada));
    }
}
