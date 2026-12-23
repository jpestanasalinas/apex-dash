using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using ApexDash.Core;
using Newtonsoft.Json.Linq;
using Xunit;

namespace ApexDash.Tests
{
    /// <summary>Historial de vueltas, consumo y comparacion solo con la sesion.</summary>
    public sealed class HistorialTests : IDisposable
    {
        private readonly string carpeta = Path.Combine(Path.GetTempPath(), "apexdash-" + Guid.NewGuid().ToString("N"));
        private readonly List<string> avisos = new List<string>();

        public void Dispose() { if (Directory.Exists(carpeta)) Directory.Delete(carpeta, true); }

        private string Archivo() => Assert.Single(Directory.GetFiles(carpeta, "*.jsonl", SearchOption.AllDirectories));

        private (GrabadoraVueltas g, List<JObject> vueltas) Sesion(Opciones o, Action<GrabadoraVueltas> ajustar = null)
        {
            o.Vueltas++;       // el simulador acaba en meta: hace falta un poco mas para que se cierre la ultima
            o.Circuito = o.Circuito ?? "monza";
            o.Coche = o.Coche ?? "gt3";
            Action<string, Exception> avisar = (t, e) => { lock (avisos) avisos.Add(t); };
            var almacen = new AlmacenReferencias(Path.Combine(carpeta, "r"), avisar);
            var historial = new HistorialVueltas(Path.Combine(carpeta, "h"), avisar);
            var g = new GrabadoraVueltas(almacen, historial);
            ajustar?.Invoke(g);
            var salidas = new List<string>();
            foreach (var m in Simulador.Generar(o))
            {
                string s = g.Actualizar(m);
                if (salidas.LastOrDefault() != s) salidas.Add(s);
            }
            almacen.Cerrar();
            historial.Cerrar();
            return (g, salidas.Select(JObject.Parse).Where(x => x["l"] != null).ToList());
        }

        [Fact]
        public void AnotaTodasLasVueltasYSeConservan()
        {
            var a = Sesion(new Opciones { Vueltas = 3, Anuladas = { 2 }, ConsumoVuelta = 2.5 });
            var b = Sesion(new Opciones { Semilla = 2, Vueltas = 2, ConsumoVuelta = 2.5 });
            var v = b.g.Resumen.Vueltas;
            Assert.Equal(a.vueltas.Concat(b.vueltas).Select(x => (double)x["lt"]), v.Select(x => x.Tiempo));
            Assert.Equal(new[] { "", "ANULADA", "", "", "" }, v.Select(x => x.Motivo));
            Assert.All(v, x => Assert.Equal(30, x.Pista));
            Assert.Empty(avisos);
        }

        [Fact]
        public void MideElConsumoSinContarLasVueltasDeBoxes()
        {
            var r = Sesion(new Opciones { Vueltas = 4, PorBoxes = { 2 }, ConsumoVuelta = 2.5 }).g.Resumen;
            Assert.Equal(new[] { false, true, false, false }, r.Vueltas.Select(x => x.Boxes));
            Assert.Null(r.Vueltas[1].Consumo);
            Assert.All(new[] { 0, 2, 3 }, i => Assert.InRange(r.Vueltas[i].Consumo.Value, 2.45, 2.55));
            Assert.InRange(r.Consumo, 2.45, 2.55);
            Assert.Equal("Liters", r.Unidad);
        }

        [Fact]
        public void ElConsumoGuardadoEstaDisponibleAntesDeLaPrimeraVuelta()
        {
            Sesion(new Opciones { Vueltas = 2, ConsumoVuelta = 2.5 });
            Assert.InRange(Sesion(new Opciones { Vueltas = -1, ConsumoVuelta = 9 }).g.Resumen.Consumo, 2.45, 2.55);
            Assert.Equal(0, Sesion(new Opciones { Vueltas = -1, Coche = "gt4" }).g.Resumen.Consumo);
        }

        [Fact]
        public void SinCombustibleNoHayConsumo()
        {
            var r = Sesion(new Opciones { Vueltas = 2 }).g.Resumen;
            Assert.Equal(2, r.Vueltas.Length);
            Assert.All(r.Vueltas, x => Assert.Null(x.Consumo));
            Assert.Equal(0, r.Consumo);
        }

        [Fact]
        public void ElConsumoEsLaMedianaDeLaMismaPistaYUnidad()
        {
            RegistroVuelta V(double c, bool mojado = false, string u = "Liters") =>
                new RegistroVuelta { Tiempo = 80, Consumo = c, Mojado = mojado, Unidad = u };
            var v = new[] { V(2), V(2.2), V(9), V(1, true), V(0.5, false, "Gallons") };
            Assert.Equal(2.2, HistorialVueltas.Consumo(v, false, "Liters"));
            Assert.Equal(1, HistorialVueltas.Consumo(v, true, "Liters"));
            Assert.Equal(0.5, HistorialVueltas.Consumo(v, true, "Gallons"));        // en mojado no hay: usa seco
            Assert.Equal(2.1, HistorialVueltas.Consumo(v.Take(2), false, "Liters"), 9);
            Assert.Equal(3, HistorialVueltas.Consumo(Enumerable.Repeat(V(5), 30).Concat(Enumerable.Repeat(V(3), 20)), false, "Liters"));
        }

        [Fact]
        public void SePuedeDesactivar()
        {
            var s = Sesion(new Opciones { Vueltas = 2 }, g => g.GuardarHistorial = false);
            Assert.Equal(2, s.vueltas.Count);
            Assert.False(Directory.Exists(Path.Combine(carpeta, "h")));
        }

        [Fact]
        public void UnaLineaAMediasSoloSePierdeElla()
        {
            Sesion(new Opciones { Vueltas = 2 });
            File.AppendAllText(Archivo(), "\n{\"Fecha\":\"2026-");
            Assert.Equal(3, Sesion(new Opciones { Vueltas = 1 }).g.Resumen.Vueltas.Length);
            Assert.Single(avisos);
        }

        [Fact]
        public void SoloSesionNoUsaLaGuardadaNiLaEmpeora()
        {
            double Guardada() => JObject.Parse(File.ReadAllText(Assert.Single(
                Directory.GetFiles(carpeta, "*.json", SearchOption.AllDirectories))))["Referencia"].Value<double>("Tiempo");

            // se busca una semilla lenta y otra rapida para que la guardada sea mejor que las de la sesion
            var ritmo = Enumerable.Range(1, 6).ToDictionary(s => s, s => Simulador.Generar(new Opciones { Semilla = s, Vueltas = 2 }).Last().UltimaVuelta);
            int rapida = ritmo.OrderBy(x => x.Value).First().Key, lenta = ritmo.OrderBy(x => x.Value).Last().Key;
            Sesion(new Opciones { Semilla = rapida, Vueltas = 1 });
            double antes = Guardada();
            var s2 = Sesion(new Opciones { Semilla = lenta, Vueltas = 1 }, g => g.SoloSesion = true);
            Assert.Equal(0, (double)s2.vueltas[0]["e"]["rt"]);
            Assert.True((double)s2.vueltas[0]["lt"] > antes, "la vuelta de la sesion deberia ser mas lenta");
            Assert.Equal((double)s2.vueltas[0]["lt"], (double)s2.vueltas[0]["bt"]);
            Assert.Equal(antes, Guardada());
            Assert.Equal(antes, s2.g.Resumen.Seco);
        }
    }
}
