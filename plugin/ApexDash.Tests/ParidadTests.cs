using System;
using System.Collections.Generic;
using System.Linq;
using ApexDash.Core;
using Newtonsoft.Json.Linq;
using Xunit;

namespace ApexDash.Tests
{
    // xUnit ejecuta las clases en paralelo: los casos se reparten en cuatro para tardar menos
    public class ParidadA { [Theory, MemberData(nameof(Paridad.Grupo), 0, MemberType = typeof(Paridad))] public void IgualQueElJs(string caso) => Paridad.MismoResultadoQueElJs(caso); }
    public class ParidadB { [Theory, MemberData(nameof(Paridad.Grupo), 1, MemberType = typeof(Paridad))] public void IgualQueElJs(string caso) => Paridad.MismoResultadoQueElJs(caso); }
    public class ParidadC { [Theory, MemberData(nameof(Paridad.Grupo), 2, MemberType = typeof(Paridad))] public void IgualQueElJs(string caso) => Paridad.MismoResultadoQueElJs(caso); }
    public class ParidadD { [Theory, MemberData(nameof(Paridad.Grupo), 3, MemberType = typeof(Paridad))] public void IgualQueElJs(string caso) => Paridad.MismoResultadoQueElJs(caso); }

    public static class Paridad
    {
        public static readonly Dictionary<string, Opciones> Casos = new Dictionary<string, Opciones>
        {
            ["normal"] = new Opciones(),
            ["contador tarde"] = new Opciones { Semilla = 2, RetrasoContadorMs = 700, RetrasoOficialMs = 1500 },
            ["contador antes"] = new Opciones { Semilla = 3, RetrasoContadorMs = -1 },
            ["sin tiempo oficial"] = new Opciones { Semilla = 4, SinTiempo = { 1, 3 } },
            ["nunca hay tiempo"] = new Opciones { Semilla = 5, SinTiempo = { 0, 1, 2, 3, 4, 5 } },
            ["incidentes"] = new Opciones { Semilla = 6, ConIncidente = { 1, 2, 4 } },
            ["anuladas por el juego"] = new Opciones { Semilla = 16, Anuladas = { 1, 3 } },
            ["vuelta a boxes"] = new Opciones { Semilla = 7, VueltaABoxes = 2 },
            ["boxes en la primera"] = new Opciones { Semilla = 8, VueltaABoxes = 1, Vueltas = 3 },
            ["faltan datos"] = new Opciones { Semilla = 9, SaltoEnVuelta = 1, Vueltas = 3 },
            ["sesion nueva"] = new Opciones { Semilla = 10, SesionNuevaTras = 3, Vueltas = 6 },
            ["posicion 0-100, sin longitud"] = new Opciones { Semilla = 11, EnPorcentaje = true, Longitud = 0 },
            ["sin cronometro ni incidentes"] = new Opciones { Semilla = 12, SinCronometro = true, SinIncidentes = true },
            ["ovalo sin curvas"] = new Opciones { Semilla = 13, SinCurvas = true, Vueltas = 3 },
            ["muestreo a 60 Hz"] = new Opciones { Semilla = 14, PasoMs = 16, Vueltas = 3 },
            ["muestreo lento"] = new Opciones { Semilla = 15, PasoMs = 150 },
        };

        public static IEnumerable<object[]> Grupo(int g) => Casos.Keys.Where((k, i) => i % 4 == g).Select(k => new object[] { k });

        public static void MismoResultadoQueElJs(string caso)
        {
            var js = new GrabadoraJs();
            var cs = new GrabadoraVueltas();
            string antesJs = null, antesCs = null;
            int i = 0, analisis = 0;
            foreach (var m in Simulador.Generar(Casos[caso]))
            {
                string a = js.Actualizar(m), b = cs.Actualizar(m);
                if (a != antesJs || b != antesCs)
                {
                    var ja = JToken.Parse(a);
                    Comparar(ja, JToken.Parse(b), $"{caso}, muestra {i}: ");
                    if (ja["l"] != null) analisis++;
                }
                antesJs = a; antesCs = b;
                i++;
            }
            Assert.True(analisis >= 1, "El caso no ha llegado a analizar ninguna vuelta");
        }

        private static void Comparar(JToken a, JToken b, string donde)
        {
            if (Numero(a) && Numero(b))
            {
                Assert.True(Math.Abs((double)a - (double)b) < 1e-9, $"{donde}{a.Path}: JS {a}, C# {b}");
                return;
            }
            Assert.True(a.Type == b.Type, $"{donde}{a.Path}: JS {a.Type}, C# {b.Type}");
            if (a is JObject oa)
            {
                var ob = (JObject)b;
                Assert.Equal(oa.Properties().Select(p => p.Name).OrderBy(x => x), ob.Properties().Select(p => p.Name).OrderBy(x => x));
                foreach (var p in oa.Properties()) Comparar(p.Value, ob[p.Name], donde);
            }
            else if (a is JArray la)
            {
                var lb = (JArray)b;
                Assert.True(la.Count == lb.Count, $"{donde}{a.Path}: longitud JS {la.Count}, C# {lb.Count}");
                for (int i = 0; i < la.Count; i++) Comparar(la[i], lb[i], donde);
            }
            else Assert.True(JToken.DeepEquals(a, b), $"{donde}{a.Path}: JS {a}, C# {b}");
        }

        private static bool Numero(JToken t) => t.Type == JTokenType.Integer || t.Type == JTokenType.Float;
    }

    public class GrabadoraTests
    {
        private static JObject Ultimo(Opciones o)
        {
            var g = new GrabadoraVueltas();
            string s = null;
            foreach (var m in Simulador.Generar(o)) s = g.Actualizar(m);
            return JObject.Parse(s);
        }

        [Fact]
        public void DetectaLasSieteCurvasYComparaConLaReferencia()
        {
            var e = Ultimo(new Opciones())["e"];
            Assert.Equal(7, (int)e["n"]);
            Assert.True((double)e["rt"] > 0);
            Assert.All(e["c"], c => Assert.NotEqual(JTokenType.Null, c["dt"].Type));
        }

        [Fact]
        public void SinTiempoOficialNoEsValida()
        {
            var r = Ultimo(new Opciones { SinTiempo = { 0, 1, 2, 3, 4, 5 } });
            Assert.False((bool)r["lv"]);
            Assert.False((bool)r["bv"]);
            Assert.Equal("SIN TIEMPO", (string)r["e"]["why"]);
        }

        [Fact]
        public void ElDashboardUsaElPluginSiEstaYSuGrabadoraSiNo()
        {
            var m = Simulador.Generar(new Opciones { Vueltas = 0 })[0];
            var js = new GrabadoraJs { DelPlugin = "{\"st\":\"plugin\"}" };
            Assert.Equal("{\"st\":\"plugin\"}", js.Actualizar(m));
            js.DelPlugin = null;
            Assert.Contains("Esperando a cruzar meta", js.Actualizar(m));
        }

        [Fact]
        public void TiemposNegativosSonSinTiempo()
        {
            Assert.Equal(0, Tiempo.Segundos(TimeSpan.FromSeconds(-1)));
            Assert.Equal(83.456, Tiempo.Segundos(TimeSpan.FromMilliseconds(83456)), 9);
        }
    }
}
