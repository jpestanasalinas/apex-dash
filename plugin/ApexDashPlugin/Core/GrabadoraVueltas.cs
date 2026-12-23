using System;
using Newtonsoft.Json;

namespace ApexDash.Core
{
    /// <summary>
    /// Version C# de grabadora_vueltas.js: mismas reglas y mismo JSON (lo comprueba ApexDash.Tests).
    /// Una vuelta es NO VALIDA si el juego no le da tiempo oficial o la anula, o si sumas incidentes en ella.
    /// La referencia es la mejor vuelta valida; si aun no hay ninguna, la mejor no valida.
    /// Solo aqui (el JS no puede): con un almacen, la mejor valida se conserva entre sesiones, y se llevan
    /// por separado las referencias de seco y mojado. Con un historial, anota cada vuelta y calcula el consumo.
    /// </summary>
    public class GrabadoraVueltas
    {
        private const int N = VueltaEnCurso.N, M = VueltaEnCurso.M;

        private class Pendiente
        {
            public VueltaEnCurso Vuelta;
            public double Propio, OficialAnterior;
            public long DesdeMs;
            public double? Consumo;
            public bool Contada;       // el contador de vueltas del juego la ha confirmado
        }

        private readonly AlmacenReferencias almacen;
        private readonly HistorialVueltas historial;
        private Clave clave;           // null = aun no se sabe el circuito o el coche
        private volatile bool borrar;

        private int vueltas;
        private VueltaEnCurso actual;
        private Pendiente pendiente;
        private readonly Referencia[] validas = new Referencia[2], noValidas = new Referencia[2];   // de esta sesion: [seco, mojado]
        private readonly Referencia[] guardadas = new Referencia[2];
        private bool hayPrevia;
        private double previaPos, previaTiempo;
        private long previaMs;
        private long adelantoMs;       // cuando se adelanto el contador a la posicion (0 = no)
        private string salida = "", mensaje = "";

        // los cambia el panel de ajustes desde otro hilo
        private volatile bool soloSesion, sinHistorial;
        private volatile Resumen resumen;
        private string unidad;

        public GrabadoraVueltas(AlmacenReferencias almacen = null, HistorialVueltas historial = null)
        {
            this.almacen = almacen;
            this.historial = historial;
        }

        /// <summary>Compara solo con las vueltas de esta sesion. La mejor se sigue guardando.</summary>
        public bool SoloSesion { get => soloSesion; set => soloSesion = value; }

        public bool GuardarHistorial { get => !sinHistorial; set => sinHistorial = !value; }

        /// <summary>Lo guardado del circuito y coche actuales; null si aun no se conocen. Se puede leer desde otro hilo.</summary>
        public Resumen Resumen => resumen;

        /// <summary>Olvida la referencia del circuito y coche actuales (se puede llamar desde otro hilo).</summary>
        public void BorrarReferencia() => borrar = true;

        public string SinDatos()
        {
            if (borrar) Borrar();
            return Resultado("Sin datos de posicion o de vueltas");
        }

        public string Actualizar(Muestra m)
        {
            double pos = m.Posicion > 1.0001 ? m.Posicion / 100 : m.Posicion;
            long ahora = m.AhoraMs;

            bool otraClave = CambiarClave(m);
            if (borrar) Borrar();
            if (actual == null || m.Vueltas < vueltas || otraClave)      // inicio, sesion nueva u otro coche o circuito
            {
                if (actual != null)
                {
                    Array.Clear(noValidas, 0, 2);
                    Array.Clear(validas, 0, 2);
                    pendiente = null;
                    salida = mensaje = "";
                }
                actual = new VueltaEnCurso(m, false);
                vueltas = m.Vueltas;
                hayPrevia = false;
                adelantoMs = 0;
            }

            // La vuelta se cierra cuando la POSICION pasa por meta. El contador de vueltas solo la confirma,
            // porque puede llegar un poco antes o despues que la posicion.
            if (hayPrevia && previaPos > 0.8 && pos < 0.2) CruzarMeta(m, pos);
            if (m.Vueltas > vueltas)
            {
                if (pendiente != null && !pendiente.Contada) pendiente.Contada = true;
                else if (pos > 0.8) adelantoMs = ahora;
                vueltas = m.Vueltas;
            }
            if (pendiente != null) RevisarPendiente(m);

            Grabar(m, pos);
            return Resultado(pendiente != null ? "Analizando la vuelta..."
                             : actual.Completa ? "Grabando la vuelta: " + (int)Math.Floor(pos * 100) + "%"
                             : "Esperando a cruzar meta para empezar a grabar");
        }

        /// <summary>Devuelve true si ha cambiado de coche o circuito (no si es la primera vez que se conocen).</summary>
        private bool CambiarClave(Muestra m)
        {
            if (string.IsNullOrEmpty(m.Juego) || string.IsNullOrEmpty(m.Circuito) || string.IsNullOrEmpty(m.Coche)) return false;
            if (clave != null && clave.Es(m.Juego, m.Circuito, m.Coche)) return false;
            bool otra = clave != null;
            clave = new Clave(m.Juego, m.Circuito, m.Coche);
            for (int i = 0; i < 2; i++) guardadas[i] = almacen?.Leer(clave, i == 1);
            unidad = m.UnidadCombustible;
            Resumir(m.Mojado?.Invoke() ?? false);
            return otra;
        }

        private void Resumir(bool mojado)
        {
            if (clave == null) return;
            var vueltas = historial?.Leer(clave) ?? new RegistroVuelta[0];
            resumen = new Resumen
            {
                Clave = clave, Seco = guardadas[0]?.Tiempo ?? 0, Mojado = guardadas[1]?.Tiempo ?? 0,
                Vueltas = vueltas, Consumo = HistorialVueltas.Consumo(vueltas, mojado, unidad), Unidad = unidad,
            };
        }

        /// <summary>La mejor valida: de la sesion o, si se quiere, tambien de las guardadas.</summary>
        private Referencia MejorValida(int pista)
        {
            var v = validas[pista];
            var g = soloSesion ? null : guardadas[pista];
            return g != null && (v == null || g.Tiempo < v.Tiempo) ? g : v;
        }

        private void Borrar()
        {
            borrar = false;
            if (clave != null) almacen?.Borrar(clave);
            Array.Clear(validas, 0, 2);
            Array.Clear(noValidas, 0, 2);
            Array.Clear(guardadas, 0, 2);
            Resumir(actual?.Mojado ?? false);
            salida = "";
            mensaje = "Referencia borrada";
        }

        private void CruzarMeta(Muestra m, double pos)
        {
            int n = actual.TramosConDatos();
            if (n >= N * 0.9)
            {
                // cruce interpolado entre la ultima lectura de la vuelta y la primera de la nueva
                double falta = Math.Max(0, 1 - previaPos), dentro = Math.Max(0, pos);
                double parte = falta + dentro > 0 ? falta / (falta + dentro) : 1;
                pendiente = new Pendiente
                {
                    Vuelta = actual,
                    Propio = previaTiempo + parte * (m.AhoraMs - previaMs) / 1000,
                    OficialAnterior = m.UltimaVuelta,
                    DesdeMs = m.AhoraMs,
                    Consumo = actual.Consumo(m.Combustible),
                    Contada = adelantoMs > 0 && m.AhoraMs - adelantoMs < 5000,
                };
            }
            else if (actual.Completa) mensaje = "Vuelta descartada: solo hay datos del " + n + "% de la pista";
            actual = new VueltaEnCurso(m, true);
            adelantoMs = 0;
        }

        /// <summary>Espera (hasta 3 s) a que el juego publique el tiempo oficial y entonces analiza la vuelta.</summary>
        private void RevisarPendiente(Muestra m)
        {
            var p = pendiente;
            long espera = m.AhoraMs - p.DesdeMs;
            if (!p.Contada)
            {
                if (espera > 5000)      // p. ej. vuelta a boxes: la posicion salta pero no hay vuelta nueva
                {
                    pendiente = null;
                    mensaje = "Vuelta descartada: el juego no la ha contado";
                }
                return;
            }
            double lt = m.UltimaVuelta;
            bool nuevo = lt > 0 && lt != p.OficialAnterior;
            if (!nuevo && espera <= 3000) return;

            bool oficial = nuevo || (lt > 0 && Math.Abs(lt - p.Propio) < 0.05);
            double tiempo = oficial ? lt : p.Propio;
            double inc = (m.Incidentes?.Invoke() - p.Vuelta.Incidentes) ?? 0;
            string motivo = !oficial ? "SIN TIEMPO"
                : inc > 0 ? "+" + inc.ToString(System.Globalization.CultureInfo.InvariantCulture) + "x"
                : p.Vuelta.Anulada ? "ANULADA" : "";
            // si ha cambiado a mitad de vuelta, cuenta como mojado
            bool mojado = p.Vuelta.Mojado || (m.Mojado?.Invoke() ?? false);
            pendiente = null;
            mensaje = "";
            Publicar(p.Vuelta, tiempo, motivo, mojado ? 1 : 0, m.LongitudPista);
            Anotar(m, p, tiempo, motivo, mojado);
        }

        private void Anotar(Muestra m, Pendiente p, double tiempo, string motivo, bool mojado)
        {
            if (clave == null) return;
            unidad = m.UnidadCombustible;
            if (historial != null && !sinHistorial && tiempo > 0)
                historial.Anadir(clave, new RegistroVuelta
                {
                    Fecha = DateTimeOffset.FromUnixTimeMilliseconds(m.AhoraMs).LocalDateTime,
                    Tiempo = Math.Round(tiempo, 3), Motivo = motivo, Mojado = mojado, Boxes = p.Vuelta.Boxes,
                    Consumo = p.Consumo, Unidad = p.Consumo.HasValue ? unidad : null,
                    Pista = m.TemperaturaPista != 0 ? Math.Round(m.TemperaturaPista, 1) : (double?)null,
                    UnidadPista = m.TemperaturaPista != 0 ? m.UnidadTemperatura : null,
                });
            Resumir(mojado);
        }

        private void Publicar(VueltaEnCurso vuelta, double tiempo, string motivo, int pista, double longitudPista)
        {
            var o = new Salida { Ultima = vuelta.Grafico(), TiempoUltima = tiempo, UltimaValida = motivo == "", Estado = "" };
            if (tiempo > 0)
            {
                var cerrada = vuelta.Cerrar(tiempo);
                var valida = MejorValida(pista);
                var re = valida ?? noValidas[pista];
                o.Analisis = Ingeniero.Analizar(cerrada, tiempo, re?.Vuelta, re?.Tiempo ?? 0, motivo,
                                                valida != null, longitudPista);
                var mejores = motivo == "" ? validas : noValidas;
                var nueva = new Referencia { Tiempo = tiempo, Vuelta = cerrada, Grafico = o.Ultima };
                if (mejores[pista] == null || tiempo <= mejores[pista].Tiempo) mejores[pista] = nueva;
                if (motivo == "" && almacen != null && clave != null
                    && (guardadas[pista] == null || tiempo <= guardadas[pista].Tiempo))
                {
                    guardadas[pista] = nueva;
                    almacen.Guardar(clave, pista == 1, nueva);
                }
            }
            var mejor = MejorValida(pista);
            var b = mejor ?? noValidas[pista];
            o.Referencia = b?.Grafico;
            o.TiempoReferencia = b?.Tiempo ?? 0;
            o.ReferenciaValida = mejor != null;
            salida = JsonConvert.SerializeObject(o);
        }

        private void Grabar(Muestra m, double pos)
        {
            int i = Math.Max(0, Math.Min(M - 1, (int)Math.Floor(pos * M)));
            var c = actual;
            c.S[i] = Num.Redondear(m.Velocidad);
            c.T[i] = Num.Redondear(m.Acelerador);
            c.B[i] = Num.Redondear(m.Freno);
            double t = m.TiempoActual > 0 ? m.TiempoActual : (m.AhoraMs - c.InicioMs) / 1000.0;
            // nada mas cruzar meta el cronometro aun puede ser el de la vuelta anterior: Cerrar() lo descarta
            if (c.Tm[i] < 0) c.Tm[i] = t;
            hayPrevia = true;
            previaPos = pos; previaTiempo = t; previaMs = m.AhoraMs;
            c.Lecturas[i]++;
            // nada mas cruzar meta el juego aun puede dar el estado de la vuelta anterior
            if (m.Anulada && pos > 0.05) c.Anulada = true;
            c.Combustible(m);
            if (m.Abs) c.Abs[i]++;
            if (m.Tc) c.Tc[i]++;
        }

        /// <summary>El ultimo analisis o, si aun no hay ninguno, solo {st}: lo que ensena la pestana Ingeniero.</summary>
        private string Resultado(string estado)
        {
            if (salida != "") return salida;
            var guardada = actual == null || soloSesion ? null : guardadas[actual.Mojado ? 1 : 0];
            return JsonConvert.SerializeObject(new
            {
                st = (mensaje != "" ? mensaje + ". " : "") + estado
                     + (guardada != null ? ". Referencia guardada: " + Tiempo.Texto(guardada.Tiempo) : ""),
            });
        }
    }
}
