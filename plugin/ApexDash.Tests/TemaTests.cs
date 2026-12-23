using ApexDash.Core;
using Xunit;

namespace ApexDash.Tests
{
    public class TemaTests
    {
        [Theory]
        [InlineData(null)]
        [InlineData("Original")]
        [InlineData("No existe")]
        public void SinTemaNoPublicaColor(string nombre)
        {
            Assert.Null(Tema.De(nombre).Color);
            Assert.Null(Tema.De(nombre).ColorOscuro);
        }

        [Fact]
        public void Color()
        {
            Assert.Equal("#FFC1272D", Tema.De("Gules").Color);
            Assert.Equal("#FF3D0C0E", Tema.De("Gules").ColorOscuro);
        }
    }
}
