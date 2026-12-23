using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json;

namespace ApexDash.Core
{
    /// <summary>Una vuelta del historial. No se modifica una vez creada (la lee tambien el panel de ajustes).</summary>
    public sealed class RegistroVuelta
    {
        public DateTime Fecha;
        public double Tiempo;
        public string Motivo = "";       // vacio = valida
        public bool Mojado, Boxes;       // Boxes: paso por el pit lane o reposto
        public double? Consumo;          // null = no se puede saber
        public string Unidad;            // del consumo, segun los ajustes de SimHub
        public double? Pista;            // temperatura del asfalto
        public string UnidadPista;
    }

    /// <summary>Lo guardado de un circuito y coche, para el panel de ajustes. No se modifica una vez creado.</summary>
    public sealed class Resumen
    {
        public Clave Clave;
        public double Seco, Mojado;      // tiempo de las referencias; 0 = no hay
        public double Consumo;           // por vuelta; 0 = desconocido
        public string Unidad;
        public RegistroVuelta[] Vueltas; // de la mas antigua a la mas reciente
    }

    /// <summary>
    /// Historial de vueltas de cada juego, circuito y coche: un archivo con una linea JSON por vuelta, al que
    /// solo se anade. De el sale el consumo habitual.
    /// </summary>
    public sealed class HistorialVueltas
    {
        public const int EnMemoria = 500;        // vueltas que se leen del archivo
        private const int ParaConsumo = 20;

        private static readonly JsonSerializerSettings Formato =
            new JsonSerializerSettings { NullValueHandling = NullValueHandling.Ignore };

        private readonly string carpeta;
        private readonly Action<string, Exception> avisar;
        private readonly ColaDisco cola;
        private readonly Dictionary<string, RegistroVuelta[]> memoria = new Dictionary<string, RegistroVuelta[]>();

        public HistorialVueltas(string carpeta, Action<string, Exception> avisar)
        {
            this.carpeta = carpeta;
            this.avisar = avisar;
            cola = new ColaDisco(avisar);
        }

        /// <summary>Las ultimas vueltas, de la mas antigua a la mas reciente.</summary>
        internal RegistroVuelta[] Leer(Clave c)
        {
            string ruta = Ruta(c);
            if (memoria.TryGetValue(ruta, out var v)) return v;
            v = new RegistroVuelta[0];
            try
            {
                if (File.Exists(ruta))
                {
                    var lineas = File.ReadAllLines(ruta);
                    var leidas = lineas.Skip(Math.Max(0, lineas.Length - EnMemoria)).Where(l => l.Length > 0)
                                       .Select(Interpretar).ToList();
                    v = leidas.Where(r => r != null).ToArray();
                    if (v.Length < leidas.Count)
                        avisar((leidas.Count - v.Length) + " lineas ignoradas en el historial " + ruta, null);
                }
            }
            catch (Exception e) { avisar("No se puede leer el historial " + ruta, e); }
            return memoria[ruta] = v;
        }

        internal void Anadir(Clave c, RegistroVuelta r)
        {
            string ruta = Ruta(c);
            var antes = Leer(c);
            memoria[ruta] = antes.Skip(Math.Max(0, antes.Length + 1 - EnMemoria)).Concat(new[] { r }).ToArray();
            cola.Encolar("No se puede guardar el historial " + ruta, () =>
            {
                Directory.CreateDirectory(Path.GetDirectoryName(ruta));
                // el salto va delante: si un corte deja una linea a medias, no estropea la siguiente
                File.AppendAllText(ruta, "\n" + JsonConvert.SerializeObject(r, Formato));
            });
        }

        /// <summary>Espera a que terminen las escrituras pendientes.</summary>
        public void Cerrar() => cola.Cerrar();

        /// <summary>
        /// Mediana de las ultimas vueltas con consumo conocido, para que no pesen las lentas ni las de coche de
        /// seguridad. Prefiere las de la misma pista (seco o mojado). 0 = no hay datos.
        /// </summary>
        internal static double Consumo(IEnumerable<RegistroVuelta> vueltas, bool mojado, string unidad)
        {
            var con = vueltas.Where(v => v.Consumo > 0 && v.Unidad == unidad).ToList();
            var iguales = con.Where(v => v.Mojado == mojado).ToList();
            if (iguales.Count > 0) con = iguales;
            var x = con.Skip(Math.Max(0, con.Count - ParaConsumo)).Select(v => v.Consumo.Value).OrderBy(v => v).ToList();
            if (x.Count == 0) return 0;
            return (x[(x.Count - 1) / 2] + x[x.Count / 2]) / 2;
        }

        private static RegistroVuelta Interpretar(string linea)
        {
            try
            {
                var r = JsonConvert.DeserializeObject<RegistroVuelta>(linea);
                return r != null && r.Tiempo > 0 ? r : null;
            }
            catch (JsonException) { return null; }
        }

        private string Ruta(Clave c) => c.Ruta(carpeta) + ".jsonl";
    }
}
