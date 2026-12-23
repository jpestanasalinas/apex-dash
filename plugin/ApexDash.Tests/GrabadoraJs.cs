using System;
using System.IO;
using System.Reflection;
using ApexDash.Core;
using Jint;
using Jint.Native;

namespace ApexDash.Tests
{
    /// <summary>Ejecuta grabadora_vueltas.js como SimHub: cuerpo de funcion con $prop y root persistente.</summary>
    public class GrabadoraJs
    {
        // el Jint de SimHub se apoya en otras DLL de su carpeta (System.Memory...), con sus propias versiones
        static GrabadoraJs()
        {
            string simhub = Environment.GetEnvironmentVariable("SIMHUB_INSTALL_PATH") ?? @"C:\Program Files (x86)\SimHub\";
            AppDomain.CurrentDomain.AssemblyResolve += (s, e) =>
            {
                string dll = Path.Combine(simhub, new AssemblyName(e.Name).Name + ".dll");
                return File.Exists(dll) ? Assembly.LoadFrom(dll) : null;
            };
        }

        private readonly Engine motor = new Engine();
        private readonly JsValue funcion;
        private Muestra m;
        public string DelPlugin;

        public GrabadoraJs()
        {
            motor.SetValue("$prop", new Func<string, object>(Propiedad));
            motor.SetValue("__ahora", new Func<double>(() => m.AhoraMs));
            string js = File.ReadAllText(Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "grabadora_vueltas.js"));
            motor.Execute("Date.now = __ahora; var root = {}; function __f() {\n" + js + "\n}");
            funcion = motor.GetValue("__f");
        }

        public string Actualizar(Muestra muestra)
        {
            m = muestra;
            return motor.Invoke(funcion).AsString();
        }

        private object Propiedad(string nombre)
        {
            const string G = "DataCorePlugin.GameData.";
            switch (nombre)
            {
                case "ApexDashPlugin.VueltaJson": return DelPlugin;
                case G + "TrackPositionPercent": return m.Posicion;
                case G + "CompletedLaps": return m.Vueltas;
                case G + "SpeedKmh": return m.Velocidad;
                case G + "Throttle": return m.Acelerador;
                case G + "Brake": return m.Freno;
                case G + "CurrentLapTime": return m.TiempoActual;
                case G + "LastLapTime": return m.UltimaVuelta;
                case G + "ABSActive": return m.Abs ? 1 : 0;
                case G + "TCActive": return m.Tc ? 1 : 0;
                case G + "IsLapValid": return !m.Anulada;
                case G + "TrackLength": return m.LongitudPista;
                case "DataCorePlugin.GameRawData.Telemetry.PlayerCarMyIncidentCount": return m.Incidentes();
                default: return null;
            }
        }
    }
}
