using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Windows.Controls;
using System.Windows.Media;
using ApexDash.Core;
using GameReaderCommon;
using SimHub.Plugins;

namespace ApexDash
{
    /// <summary>
    /// Publica ApexDashPlugin.VueltaJson, que sustituye a la grabadora JS del dashboard, y el nombre
    /// y dorsal de la pantalla de espera (ApexDashPlugin.Nombre y .Dorsal) y el color de tema (.Color).
    /// OJO: el nombre de la clase es el prefijo de la propiedad; grabadora_vueltas.js depende de el.
    /// </summary>
    [PluginName("Apex Dash")]
    [PluginDescription("Graba y analiza las vueltas para el dashboard Apex Dash")]
    [PluginAuthor("Apex Dash")]
    public class ApexDashPlugin : IPlugin, IDataPlugin, IWPFSettingsV2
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
        private HistorialVueltas historial;
        private Func<double?> incidentes;
        private Func<bool> mojado;

        // null = sin plugin a efectos del dashboard, que vuelve a su propia grabadora
        private volatile string vueltaJson;

        // cadena ya montada: SimHub la lee mientras el panel puede estar cambiando la lista
        private volatile string ocultas = "";

        public PluginManager PluginManager { get; set; }

        internal Ajustes Ajustes { get; private set; } = new Ajustes();
        internal string Carpeta { get; private set; }
        internal Resumen Resumen => grabadora?.Resumen;

        public string LeftMenuTitle => "Apex Dash";
        public ImageSource PictureIcon { get; } = Icono();

        public void Init(PluginManager pluginManager)
        {
            // SimHub da la ruta relativa a su carpeta
            Carpeta = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, pluginManager.GetCommonStoragePath("ApexDash"));
            Action<string, Exception> avisar = (texto, e) => SimHub.Logging.Current.Error("Apex Dash: " + texto, e);
            almacen = new AlmacenReferencias(Path.Combine(Carpeta, "Referencias"), avisar);
            historial = new HistorialVueltas(Path.Combine(Carpeta, "Historial"), avisar);
            Ajustes = this.ReadCommonSettings("Ajustes", () => new Ajustes()) ?? new Ajustes();
            Ajustes.Ocultas = Ajustes.Ocultas ?? new HashSet<string>();
            ocultas = string.Join(",", Ajustes.Ocultas);
            grabadora = new GrabadoraVueltas(almacen, historial)
            {
                SoloSesion = Ajustes.SoloSesion, GuardarHistorial = Ajustes.GuardarHistorial,
            };
            incidentes = LeerIncidentes;
            mojado = LeerMojado;
            this.AddAction("BorrarReferencia", (a, b) => BorrarReferencia());
            this.AttachDelegate("VueltaJson", () => vueltaJson);
            // pantalla de espera del dashboard
            this.AttachDelegate("Nombre", () => Ajustes.Nombre ?? "");
            this.AttachDelegate("Dorsal", () => Ajustes.Dorsal ?? "");
            // color de acento de todo el dashboard (null = el original)
            this.AttachDelegate("Color", () => Tema.De(Ajustes.Tema).Color);
            this.AttachDelegate("ColorOscuro", () => Tema.De(Ajustes.Tema).ColorOscuro);
            // vistas de los paneles de Carrera que no se muestran
            this.AttachDelegate("Ocultas", () => ocultas);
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
                    Combustible = d.Fuel,
                    UnidadCombustible = d.FuelUnit,
                    TemperaturaPista = d.RoadTemperature,
                    UnidadTemperatura = d.TemperatureUnit,
                    EnBoxes = d.IsInPitLane > 0 || d.IsInPit > 0,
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

        public void End(PluginManager pluginManager)
        {
            almacen?.Cerrar();
            historial?.Cerrar();
        }

        public Control GetWPFSettingsControl(PluginManager pluginManager) => new PanelAjustes(this);

        internal void AplicarAjustes()
        {
            this.SaveCommonSettings("Ajustes", Ajustes);
            ocultas = string.Join(",", Ajustes.Ocultas);
            var g = grabadora;
            if (g == null) return;
            g.SoloSesion = Ajustes.SoloSesion;
            g.GuardarHistorial = Ajustes.GuardarHistorial;
        }

        internal void BorrarReferencia() => grabadora?.BorrarReferencia();

        /// <summary>Icono del menu: un vertice de curva.</summary>
        private static ImageSource Icono()
        {
            var lapiz = new Pen(Brushes.White, 3) { StartLineCap = PenLineCap.Round, EndLineCap = PenLineCap.Round, LineJoin = PenLineJoin.Round };
            var g = new DrawingGroup();
            g.Children.Add(new GeometryDrawing(Brushes.Transparent, null, new RectangleGeometry(new System.Windows.Rect(0, 0, 24, 24))));
            g.Children.Add(new GeometryDrawing(null, lapiz, Geometry.Parse("M 3,20 L 12,4 L 21,20")));
            g.Children.Add(new GeometryDrawing(Brushes.White, null, new EllipseGeometry(new System.Windows.Point(12, 17), 2.2, 2.2)));
            var i = new DrawingImage(g);
            i.Freeze();
            return i;
        }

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
