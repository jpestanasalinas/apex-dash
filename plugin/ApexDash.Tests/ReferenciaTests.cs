using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ApexDash.Core;
using Newtonsoft.Json.Linq;
using Xunit;

namespace ApexDash.Tests
{
    /// <summary>La referencia guardada en disco: cada `Sesion` usa un almacen nuevo, como al reabrir SimHub.</summary>
    public sealed class ReferenciaTests : IDisposable
    {
        private readonly string carpeta = Path.Combine(Path.GetTempPath(), "apexdash-" + Guid.NewGuid().ToString("N"));
        private readonly List<string> avisos = new List<string>();

        public void Dispose() { if (Directory.Exists(carpeta)) Directory.Delete(carpeta, true); }

        private string[] Archivos(string patron = "*.json") =>
            Directory.Exists(carpeta) ? Directory.GetFiles(carpeta, patron, SearchOption.AllDirectories) : new string[0];

        /// <summary>Devuelve las salidas distintas, en orden.</summary>
        private List<JObject> Sesion(Opciones o, Action<GrabadoraVueltas, int> cada = null)
        {
            o.Vueltas++;       // el simulador acaba en meta: hace falta un poco mas para que se cierre la ultima
            o.Circuito = o.Circuito ?? "monza";
            o.Coche = o.Coche ?? "gt3";
            var almacen = new AlmacenReferencias(carpeta, (t, e) => { lock (avisos) avisos.Add(t); });
            var g = new GrabadoraVueltas(almacen);
            var salidas = new List<string>();
            int i = 0;
            foreach (var m in Simulador.Generar(o))
            {
                cada?.Invoke(g, i++);
                string s = g.Actualizar(m);
                if (salidas.Count == 0 || salidas[salidas.Count - 1] != s) salidas.Add(s);
            }
            almacen.Cerrar();
            return salidas.Select(JObject.Parse).ToList();
        }

        private static List<JObject> Vueltas(List<JObject> s) => s.Where(x => x["l"] != null).ToList();
        private static double MejorValida(List<JObject> s) => Vueltas(s).Where(x => (bool)x["lv"]).Min(x => (double)x["lt"]);

        [Fact]
        public void LaPrimeraVueltaDeOtraSesionSeComparaConLaGuardada()
        {
            var antes = Sesion(new Opciones { Semilla = 1, Vueltas = 3 });
            var despues = Sesion(new Opciones { Semilla = 2, Vueltas = 1 });
            Assert.DoesNotContain("Referencia guardada", (string)antes[0]["st"]);
            Assert.Contains("Referencia guardada: " + Tiempo.Texto(MejorValida(antes)), (string)despues[0]["st"]);
            var primera = Vueltas(despues)[0];
            Assert.Equal(MejorValida(antes), (double)primera["e"]["rt"], 9);
            Assert.True((bool)primera["e"]["rv"]);
            Assert.All(primera["e"]["c"], c => Assert.NotEqual(JTokenType.Null, c["dt"].Type));
            Assert.Empty(avisos);
        }

        [Fact]
        public void SeQuedaConLaMejorDeTodasLasSesiones()
        {
            double mejor = Enumerable.Range(1, 3).Min(s => MejorValida(Sesion(new Opciones { Semilla = s, Vueltas = 2 })));
            var archivo = JObject.Parse(File.ReadAllText(Assert.Single(Archivos())));
            Assert.Equal(mejor, (double)archivo["Referencia"]["Tiempo"], 9);
            Assert.Empty(Archivos("*.tmp"));
        }

        [Fact]
        public void SesionNuevaSinCerrarSimHubConservaLaReferencia()
        {
            var s = Vueltas(Sesion(new Opciones { Semilla = 10, SesionNuevaTras = 3, Vueltas = 6 }));
            double mejor = s.Take(2).Min(x => (double)x["lt"]);
            Assert.Contains(s.Skip(2), x => Math.Abs((double)x["e"]["rt"] - mejor) < 1e-9);
            Assert.All(s.Skip(1), x => Assert.True((double)x["e"]["rt"] > 0));
        }

        [Fact]
        public void NoGuardaVueltasNoValidas()
        {
            Sesion(new Opciones { Vueltas = 1, Anuladas = { 1 } });
            Sesion(new Opciones { Vueltas = 1, ConIncidente = { 1 } });
            Sesion(new Opciones { Vueltas = 1, SinTiempo = { 0, 1 } });
            Assert.Empty(Archivos());
        }

        [Fact]
        public void SeparaCircuitoCocheYMojado()
        {
            Sesion(new Opciones { Vueltas = 1 });
            foreach (var o in new[] { new Opciones { Circuito = "spa" }, new Opciones { Coche = "gt4" }, new Opciones { Mojado = () => true } })
            {
                o.Vueltas = 1;
                var s = Sesion(o);
                Assert.DoesNotContain("Referencia guardada", (string)s[0]["st"]);
                Assert.Equal(0, (double)Vueltas(s)[0]["e"]["rt"]);
            }
            Assert.Equal(4, Archivos().Length);
        }

        [Fact]
        public void NombresParecidosNoSeMezclan()
        {
            Sesion(new Opciones { Vueltas = 1, Circuito = "spa/gp" });
            Sesion(new Opciones { Vueltas = 1, Circuito = "spa:gp" });
            Assert.Equal(2, Archivos().Length);
        }

        [Fact]
        public void CambiarDeCocheEnMarchaNoMezclaReferencias()
        {
            var almacen = new AlmacenReferencias(carpeta, (t, e) => avisos.Add(t));
            var g = new GrabadoraVueltas(almacen);
            foreach (var m in Simulador.Generar(new Opciones { Vueltas = 2, Circuito = "monza", Coche = "gt3" })) g.Actualizar(m);
            string st = null;
            foreach (var m in Simulador.Generar(new Opciones { Vueltas = 0, Circuito = "monza", Coche = "gt4" }).Take(1)) st = g.Actualizar(m);
            almacen.Cerrar();
            Assert.Single(Archivos());
            Assert.Equal("Esperando a cruzar meta para empezar a grabar", (string)JObject.Parse(st)["st"]);
        }

        [Fact]
        public void BorrarOlvidaLaReferenciaYDejaCopia()
        {
            Sesion(new Opciones { Vueltas = 1 });
            var s = Sesion(new Opciones { Semilla = 2, Vueltas = 0 }, (g, i) => { if (i == 5) g.BorrarReferencia(); });
            Assert.Contains(s, x => ((string)x["st"]).StartsWith("Referencia borrada"));
            Assert.Empty(Archivos());
            Assert.Single(Archivos("*.bak"));
            Assert.DoesNotContain("Referencia guardada", (string)Sesion(new Opciones { Vueltas = 0 })[0]["st"]);
        }

        [Theory]
        [InlineData("")]
        [InlineData("{ esto no es json")]
        [InlineData("{\"Version\":1,\"Referencia\":{\"Tiempo\":80}}")]
        [InlineData("{\"Version\":99}")]
        public void UnArchivoEstropeadoSeIgnoraYSeReemplaza(string contenido)
        {
            Sesion(new Opciones { Vueltas = 1 });
            string ruta = Assert.Single(Archivos());
            File.WriteAllText(ruta, contenido);
            var s = Sesion(new Opciones { Vueltas = 1 });
            Assert.Equal(0, (double)Vueltas(s)[0]["e"]["rt"]);
            Assert.Single(avisos);
            Assert.True((double)JObject.Parse(File.ReadAllText(ruta))["Referencia"]["Tiempo"] > 0);
        }

        [Fact]
        public void SiNoSePuedeEscribirSigueAnalizando()
        {
            File.WriteAllText(carpeta, "");      // un archivo donde deberia ir la carpeta
            try
            {
                Assert.Equal(2, Vueltas(Sesion(new Opciones { Vueltas = 2 })).Count);
                Assert.NotEmpty(avisos);
            }
            finally { File.Delete(carpeta); }
        }
    }
}
