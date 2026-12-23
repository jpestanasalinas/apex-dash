using System;
using System.Globalization;
using System.IO;
using ApexDash.Core;
using GameReaderCommon;
using SimHub.Plugins;

namespace ApexDash
{
    /// <summary>
    /// Publica ApexDashPlugin.VueltaJson, que sustituye a la grabadora JS del dashboard.
    /// OJO: el nombre de la clase es el prefijo de la propiedad; grabadora_vueltas.js depende de el.
    /// </summary>
    [PluginName("Apex Dash")]
    [PluginDescription("Graba y analiza las vueltas para el dashboard Apex Dash")]
    [PluginAuthor("Apex Dash")]
    public class ApexDashPlugin : IPlugin, IDataPlugin
    {
        private static readonly string[] PropsIncidentes =
        {
            "DataCorePlugin.GameRawData.Telemetry.PlayerCarMyIncidentCount",
            "DataCorePlugin.GameRawData.SessionData.DriverInfo.DriverIncidentCount",
            "DataCorePlugin.GameRawData.IncidentPoints",
        };

        private const string PropMojado = "DataCorePlugin.GameRawData.Telemetry.WeatherDeclaredWet";   // solo iRacing

        private GrabadoraVueltas grabadora;
        private AlmacenReferencias almacen;
        private Func<double?> incidentes;
        private Func<bool> mojado;

        // null = sin plugin a efectos del dashboard, que vuelve a su propia grabadora
        private volatile string vueltaJson;

        public PluginManager PluginManager { get; set; }

        public void Init(PluginManager pluginManager)
        {
            // SimHub da la ruta relativa a su carpeta
            string carpeta = Path.Combine(AppDomain.CurrentDomain.BaseDirectory,
                                          pluginManager.GetCommonStoragePath("ApexDash", "Referencias"));
            almacen = new AlmacenReferencias(carpeta, (texto, e) => SimHub.Logging.Current.Error("Apex Dash: " + texto, e));
            grabadora = new GrabadoraVueltas(almacen);
            incidentes = LeerIncidentes;
            mojado = LeerMojado;
            this.AddAction("BorrarReferencia", (a, b) => grabadora?.BorrarReferencia());
            this.AttachDelegate("VueltaJson", () => vueltaJson);
            SimHub.Logging.Current.Info("Apex Dash: plugin iniciado");
        }

        public void DataUpdate(PluginManager pluginManager, ref GameData data)
        {
            if (grabadora == null) return;
            try
            {
                var d = data.GameRunning ? data.NewData : null;
                if (d == null)
                {
                    vueltaJson = grabadora.SinDatos();
                    return;
                }
                vueltaJson = grabadora.Actualizar(new Muestra
                {
                    AhoraMs = DateTimeOffset.UtcNow.ToUnixTimeMilliseconds(),
                    Posicion = d.TrackPositionPercent,
                    Vueltas = d.CompletedLaps,
                    Velocidad = d.SpeedKmh,
                    Acelerador = d.Throttle,
                    Freno = d.Brake,
                    TiempoActual = Tiempo.Segundos(d.CurrentLapTime),
                    UltimaVuelta = Tiempo.Segundos(d.LastLapTime),
                    Abs = d.ABSActive > 0,
                    Tc = d.TCActive > 0,
                    LongitudPista = d.TrackLength,
                    Anulada = !d.IsLapValid,
                    Juego = data.GameName,
                    Circuito = string.IsNullOrEmpty(d.TrackIdWithConfig) ? d.TrackNameWithConfig : d.TrackIdWithConfig,
                    Coche = string.IsNullOrEmpty(d.CarId) ? d.CarModel : d.CarId,
                    Incidentes = incidentes,
                    Mojado = mojado,
                });
            }
            catch (Exception e)
            {
                // se apaga hasta el proximo reinicio de plugins: el dashboard sigue con su grabadora JS
                grabadora = null;
                vueltaJson = null;
                SimHub.Logging.Current.Error("Apex Dash: la grabadora se ha detenido", e);
            }
        }

        public void End(PluginManager pluginManager) => almacen?.Cerrar();

        private bool LeerMojado()
        {
            var v = PluginManager.GetPropertyValue(PropMojado);
            return v is bool b ? b : v is IConvertible && Convert.ToString(v, CultureInfo.InvariantCulture) == "1";
        }

        private double? LeerIncidentes()
        {
            foreach (var prop in PropsIncidentes)
            {
                var v = PluginManager.GetPropertyValue(prop);
                if (v != null && double.TryParse(Convert.ToString(v, CultureInfo.InvariantCulture), NumberStyles.Float,
                                                 CultureInfo.InvariantCulture, out var n) && !double.IsNaN(n))
                    return n;
            }
            return null;
        }
    }
}
