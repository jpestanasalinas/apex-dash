using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Input;
using System.Windows.Media;
using System.Windows.Media.Imaging;
using System.Windows.Threading;
using ApexDash.Core;
using SimHub.Plugins.Styles;

namespace ApexDash
{
    /// <summary>Panel de Apex Dash en el menu de SimHub.</summary>
    public partial class PanelAjustes : UserControl
    {
        private const int Filas = 50;
        private static readonly string[] Columnas = { "FECHA", "TIEMPO", "ESTADO", "CONSUMO", "ASFALTO", "PISTA" };

        private readonly ApexDashPlugin plugin;
        private readonly DispatcherTimer reloj = new DispatcherTimer { Interval = TimeSpan.FromSeconds(1) };
        private Resumen mostrado;

        public PanelAjustes(ApexDashPlugin plugin)
        {
            InitializeComponent();
            this.plugin = plugin;
            Nombre.Text = plugin.Ajustes.Nombre;
            Dorsal.Text = plugin.Ajustes.Dorsal;
            SoloSesion.IsChecked = plugin.Ajustes.SoloSesion;
            GuardarHistorial.IsChecked = plugin.Ajustes.GuardarHistorial;
            PantallaQualy.IsChecked = plugin.Ajustes.PantallaQualy;
            PantallaPractica.IsChecked = plugin.Ajustes.PantallaPractica;
            VerCarrera.IsChecked = true;   // crea las vistas
            CrearColores();
            foreach (var _ in Columnas) Tabla.ColumnDefinitions.Add(new ColumnDefinition { Width = GridLength.Auto });
            Mostrar(null);
            // solo se actualiza mientras se ve
            reloj.Tick += (s, e) => Refrescar();
            Loaded += (s, e) => { Refrescar(); reloj.Start(); };
            Unloaded += (s, e) => { reloj.Stop(); GuardarPiloto(); };
        }

        private void Pantalla_Checked(object sender, RoutedEventArgs e)
        {
            var pantalla = (string)((RadioButton)sender).Tag;
            CrearVistas(VistasIzquierda, pantalla + "_i");
            CrearVistas(VistasDerecha, pantalla + "_d");
        }

        private void CrearVistas(Panel donde, string panel)
        {
            donde.Children.Clear();
            var elegidas = Paneles.Elegidas(plugin.Ajustes.Paneles, panel);
            foreach (var vista in Vista.Todas)
            {
                var casilla = new SHToggleCheckbox { Content = vista.Nombre, IsChecked = elegidas.Contains(vista) };
                // la captura tambien marca y desmarca; atenuada si la vista no sale
                var captura = new Image
                {
                    Source = new BitmapImage(new Uri("pack://application:,,,/ApexDashPlugin;component/Capturas/" + vista.Clave + ".png")),
                    Width = 180, Height = 150, Cursor = Cursors.Hand, Margin = new Thickness(0, 0, 0, 8),
                    Opacity = casilla.IsChecked == true ? 1 : 0.3,
                };
                RenderOptions.SetBitmapScalingMode(captura, BitmapScalingMode.HighQuality);
                Action cambiar = () =>
                {
                    if (Paneles.Cambiar(plugin.Ajustes.Paneles, panel, vista, casilla.IsChecked == true)) plugin.AplicarAjustes();
                    else casilla.IsChecked = true;
                    captura.Opacity = casilla.IsChecked == true ? 1 : 0.3;
                };
                casilla.Click += (s, e) => cambiar();
                captura.MouseLeftButtonUp += (s, e) =>
                {
                    casilla.IsChecked = casilla.IsChecked != true;
                    cambiar();
                };
                var tarjeta = new StackPanel { Margin = new Thickness(0, 0, 18, 12), VerticalAlignment = VerticalAlignment.Top };
                tarjeta.Children.Add(captura);
                tarjeta.Children.Add(casilla);
                donde.Children.Add(tarjeta);
            }
        }

        private void CrearColores()
        {
            foreach (var tema in Tema.Todos)
            {
                var muestra = new Border
                {
                    Width = 84, Height = 34, CornerRadius = new CornerRadius(4),
                    Background = (Brush)new BrushConverter().ConvertFromString("#" + tema.Hex),
                };
                var contenido = new StackPanel { Margin = new Thickness(0, 0, 14, 8) };
                contenido.Children.Add(muestra);
                contenido.Children.Add(new TextBlock { Text = tema.Nombre, HorizontalAlignment = HorizontalAlignment.Center });
                var boton = new RadioButton
                {
                    Content = contenido, GroupName = "Tema", IsChecked = tema == Tema.De(plugin.Ajustes.Tema),
                    Margin = new Thickness(0, 0, 10, 0),
                };
                boton.Checked += (s, e) => { plugin.Ajustes.Tema = tema.Nombre; plugin.AplicarAjustes(); };
                Colores.Children.Add(boton);
            }
        }

        private void Refrescar()
        {
            var r = plugin.Resumen;
            if (!ReferenceEquals(r, mostrado)) Mostrar(r);
        }

        private void Mostrar(Resumen r)
        {
            mostrado = r;
            Borrar.IsEnabled = r != null && (r.Seco > 0 || r.Mojado > 0);
            Titulo.Text = r == null ? "Entra en pista para ver los datos" : r.Clave.Circuito + "  ·  " + r.Clave.Coche;
            Datos.Text = r == null ? "" :
                "Referencia: " + (r.Seco > 0 ? Tiempo.Texto(r.Seco) : "sin vuelta guardada")
                + (r.Mojado > 0 ? "\nReferencia en mojado: " + Tiempo.Texto(r.Mojado) : "")
                + "\nConsumo habitual: " + (r.Consumo > 0 ? Cantidad(r.Consumo, r.Unidad) + " por vuelta" : "sin datos");

            var vueltas = r?.Vueltas.Reverse().Take(Filas).ToList();
            bool hay = vueltas?.Count > 0;
            SinVueltas.Visibility = hay ? Visibility.Collapsed : Visibility.Visible;
            Tabla.Children.Clear();
            Tabla.RowDefinitions.Clear();
            if (!hay) return;
            Fila(Columnas, 0.7, null);
            foreach (var v in vueltas)
                Fila(new[]
                {
                    v.Fecha.ToString("dd/MM/yyyy HH:mm"), Tiempo.Texto(v.Tiempo),
                    v.Motivo == "" ? "Válida" : v.Motivo == "ANULADA" ? "Anulada" : v.Motivo == "SIN TIEMPO" ? "Sin tiempo" : v.Motivo,
                    v.Consumo.HasValue ? Cantidad(v.Consumo.Value, v.Unidad) : v.Boxes ? "Boxes" : "–",
                    v.Pista.HasValue ? v.Pista.Value.ToString("0.0") + (v.UnidadPista == "Fahrenheit" ? " °F" : " °C") : "–",
                    v.Mojado ? "Mojado" : "",
                }, v.Motivo == "" ? 1 : 0.6, v.Motivo == "" && v.Tiempo == vueltas.Where(x => x.Motivo == "").Min(x => x.Tiempo)
                                             ? Brushes.MediumOrchid : null);
        }

        private void Fila(string[] celdas, double opacidad, Brush color)
        {
            int fila = Tabla.RowDefinitions.Count;
            Tabla.RowDefinitions.Add(new RowDefinition { Height = GridLength.Auto });
            for (int i = 0; i < celdas.Length; i++)
            {
                var t = new TextBlock { Text = celdas[i], Opacity = opacidad, Margin = new Thickness(0, 3, 28, 3) };
                if (color != null && i == 1) t.Foreground = color;
                Grid.SetRow(t, fila);
                Grid.SetColumn(t, i);
                Tabla.Children.Add(t);
            }
        }

        private static string Cantidad(double x, string unidad) =>
            x.ToString("0.00") + (unidad == null || unidad.StartsWith("L", StringComparison.OrdinalIgnoreCase) ? " L" : " " + unidad);

        private void Piloto_LostFocus(object sender, RoutedEventArgs e) => GuardarPiloto();

        private void Piloto_KeyDown(object sender, KeyEventArgs e)
        {
            if (e.Key == Key.Enter) GuardarPiloto();
        }

        private void GuardarPiloto()
        {
            string nombre = Piloto.Nombre(Nombre.Text), dorsal = Piloto.Dorsal(Dorsal.Text);
            Nombre.Text = nombre;
            Dorsal.Text = dorsal;
            if (nombre == plugin.Ajustes.Nombre && dorsal == plugin.Ajustes.Dorsal) return;
            plugin.Ajustes.Nombre = nombre;
            plugin.Ajustes.Dorsal = dorsal;
            plugin.AplicarAjustes();
        }

        private void Ajuste_Click(object sender, RoutedEventArgs e)
        {
            plugin.Ajustes.SoloSesion = SoloSesion.IsChecked == true;
            plugin.Ajustes.GuardarHistorial = GuardarHistorial.IsChecked == true;
            plugin.Ajustes.PantallaQualy = PantallaQualy.IsChecked == true;
            plugin.Ajustes.PantallaPractica = PantallaPractica.IsChecked == true;
            plugin.AplicarAjustes();
        }

        private async void Borrar_Click(object sender, RoutedEventArgs e)
        {
            var r = await SHMessageBox.Show(
                "Se borrará tu mejor vuelta de este circuito y coche, en seco y en mojado. Quedará una copia .bak en la carpeta de datos. El historial no se toca.",
                "Borrar la referencia", MessageBoxButton.OKCancel, MessageBoxImage.Question);
            if (r == System.Windows.Forms.DialogResult.OK) plugin.BorrarReferencia();
        }

        private void Abrir_Click(object sender, RoutedEventArgs e)
        {
            Directory.CreateDirectory(plugin.Carpeta);
            Process.Start("explorer.exe", "\"" + plugin.Carpeta + "\"");
        }
    }
}
