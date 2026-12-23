using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;
using Newtonsoft.Json;

namespace ApexDash.Core
{
    /// <summary>De que es la referencia: cada combinacion de juego, circuito y coche tiene la suya.</summary>
    public sealed class Clave
    {
        public readonly string Juego, Circuito, Coche;

        public Clave(string juego, string circuito, string coche) { Juego = juego; Circuito = circuito; Coche = coche; }

        public bool Es(string juego, string circuito, string coche) =>
            Juego == juego && Circuito == circuito && Coche == coche;
    }

    /// <summary>Mejor vuelta con la que se compara. No se modifica una vez creada (se escribe desde otro hilo).</summary>
    internal sealed class Referencia
    {
        public double Tiempo;
        public VueltaCerrada Vuelta;
        public Grafico Grafico;
    }

    /// <summary>
    /// Guarda la mejor vuelta valida de cada combinacion en un JSON, una para seco y otra para mojado.
    /// Las escrituras van en segundo plano y en orden; un fallo de disco se registra, pero no para la grabadora.
    /// </summary>
    public sealed class AlmacenReferencias
    {
        private const int Version = 1;

        private class Archivo
        {
            public int Version;
            public string Juego, Circuito, Coche;
            public bool Mojado;
            public DateTime Fecha;
            public Referencia Referencia;
        }

        private readonly string carpeta;
        private readonly Action<string, Exception> avisar;
        private readonly Dictionary<string, Referencia> memoria = new Dictionary<string, Referencia>();
        private Task cola = Task.CompletedTask;

        public AlmacenReferencias(string carpeta, Action<string, Exception> avisar)
        {
            this.carpeta = carpeta;
            this.avisar = avisar;
        }

        internal Referencia Leer(Clave c, bool mojado)
        {
            string ruta = Ruta(c, mojado);
            if (memoria.TryGetValue(ruta, out var r)) return r;
            try
            {
                if (File.Exists(ruta))
                {
                    var a = JsonConvert.DeserializeObject<Archivo>(File.ReadAllText(ruta));
                    if (a != null && a.Version == Version && Completa(a.Referencia)) r = a.Referencia;
                    else avisar("Referencia ignorada, formato no valido: " + ruta, null);
                }
            }
            catch (Exception e) { avisar("No se puede leer la referencia " + ruta, e); }
            return memoria[ruta] = r;
        }

        internal void Guardar(Clave c, bool mojado, Referencia r)
        {
            string ruta = Ruta(c, mojado);
            memoria[ruta] = r;
            var a = new Archivo { Version = Version, Juego = c.Juego, Circuito = c.Circuito, Coche = c.Coche,
                                  Mojado = mojado, Fecha = DateTime.Now, Referencia = r };
            Encolar("No se puede guardar la referencia " + ruta, () =>
            {
                Directory.CreateDirectory(Path.GetDirectoryName(ruta));
                // se escribe aparte y se cambia de golpe: un corte a medias no estropea la anterior
                string temporal = ruta + ".tmp";
                File.WriteAllText(temporal, JsonConvert.SerializeObject(a));
                if (File.Exists(ruta)) File.Replace(temporal, ruta, null);
                else File.Move(temporal, ruta);
            });
        }

        /// <summary>Olvida las referencias de seco y mojado. Deja una copia .bak por si se borro sin querer.</summary>
        internal void Borrar(Clave c)
        {
            foreach (bool mojado in new[] { false, true })
            {
                string ruta = Ruta(c, mojado);
                memoria[ruta] = null;
                Encolar("No se puede borrar la referencia " + ruta, () =>
                {
                    if (!File.Exists(ruta)) return;
                    File.Copy(ruta, ruta + ".bak", true);
                    File.Delete(ruta);
                });
            }
        }

        /// <summary>Espera a que terminen las escrituras pendientes.</summary>
        public void Cerrar() => cola.Wait(3000);

        private void Encolar(string siFalla, Action tarea)
        {
            cola = cola.ContinueWith(_ =>
            {
                try { tarea(); }
                catch (Exception e) { avisar(siFalla, e); }
            }, TaskScheduler.Default);
        }

        private string Ruta(Clave c, bool mojado) =>
            Path.Combine(carpeta, Nombre(c.Juego), Nombre(c.Circuito), Nombre(c.Coche) + (mojado ? ".mojado" : ".seco") + ".json");

        /// <summary>Nombre valido para Windows; la huella distingue los que quedarian iguales al limpiarlos.</summary>
        private static string Nombre(string s)
        {
            string limpio = new string(s.Take(40).Select(x => char.IsLetterOrDigit(x) || x == '-' ? x : '_').ToArray());
            using (var sha = SHA1.Create())
                return limpio + "-" + BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(s)), 0, 4).Replace("-", "");
        }

        private static bool Completa(Referencia r)
        {
            const int M = VueltaEnCurso.M, N = VueltaEnCurso.N;
            var v = r?.Vuelta;
            var g = r?.Grafico;
            return v != null && g != null && r.Tiempo > 0
                && new[] { v.S, v.T, v.B, v.Abs, v.Tc }.All(x => x?.Length == M) && v.Tm?.Length == M + 1
                && new[] { g.Velocidad, g.Acelerador, g.Freno }.All(x => x?.Length == N);
        }
    }
}
