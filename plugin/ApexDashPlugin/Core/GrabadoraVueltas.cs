using System;
using Newtonsoft.Json;

namespace ApexDash.Core
{
    /// <summary>
    /// Version C# de grabadora_vueltas.js: mismas reglas y mismo JSON (lo comprueba ApexDash.Tests).
    /// Una vuelta es NO VALIDA si el juego no le da tiempo oficial o si sumas incidentes en ella. La
    /// referencia es la mejor vuelta valida; si aun no hay ninguna, la mejor no valida.
    /// </summary>
    public class GrabadoraVueltas
    {
        private const int N = VueltaEnCurso.N, M = VueltaEnCurso.M;

        private class Mejor { public double Tiempo; public VueltaCerrada Vuelta; public Grafico Grafico; }

        private class Pendiente
        {
            public VueltaEnCurso Vuelta;
            public double Propio, OficialAnterior;
            public long DesdeMs;
            public bool Contada;       // el contador de vueltas del juego la ha confirmado
        }

        private int vueltas;
        private VueltaEnCurso actual;
        private Pendiente pendiente;
        private Mejor mejorValida, mejorNoValida;
        private bool hayPrevia;
        private double previaPos, previaTiempo;
        private long previaMs;
        private long adelantoMs;       // cuando se adelanto el contador a la posicion (0 = no)
        private string salida = "", mensaje = "";

        public string SinDatos() => Resultado("Sin datos de posicion o de vueltas");

        public string Actualizar(Muestra m)
        {
            double pos = m.Posicion > 1.0001 ? m.Posicion / 100 : m.Posicion;
            long ahora = m.AhoraMs;

            if (actual == null || m.Vueltas < vueltas)      // inicio o sesion nueva
            {
                if (actual != null)
                {
                    mejorValida = mejorNoValida = null;
                    pendiente = null;
                    salida = mensaje = "";
                }
                actual = new VueltaEnCurso(ahora, m.Incidentes?.Invoke(), false);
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
                    Contada = adelantoMs > 0 && m.AhoraMs - adelantoMs < 5000,
                };
            }
            else if (actual.Completa) mensaje = "Vuelta descartada: solo hay datos del " + n + "% de la pista";
            actual = new VueltaEnCurso(m.AhoraMs, m.Incidentes?.Invoke(), true);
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
            string motivo = !oficial ? "SIN TIEMPO" : inc > 0 ? "+" + inc.ToString(System.Globalization.CultureInfo.InvariantCulture) + "x" : "";
            pendiente = null;
            mensaje = "";
            Publicar(p.Vuelta, tiempo, motivo, m.LongitudPista);
        }

        private void Publicar(VueltaEnCurso vuelta, double tiempo, string motivo, double longitudPista)
        {
            var o = new Salida { Ultima = vuelta.Grafico(), TiempoUltima = tiempo, UltimaValida = motivo == "", Estado = "" };
            if (tiempo > 0)
            {
                var cerrada = vuelta.Cerrar(tiempo);
                var re = mejorValida ?? mejorNoValida;
                o.Analisis = Ingeniero.Analizar(cerrada, tiempo, re?.Vuelta, re?.Tiempo ?? 0, motivo,
                                                mejorValida != null, longitudPista);
                var nueva = new Mejor { Tiempo = tiempo, Vuelta = cerrada, Grafico = o.Ultima };
                if (motivo == "") { if (mejorValida == null || tiempo <= mejorValida.Tiempo) mejorValida = nueva; }
                else if (mejorNoValida == null || tiempo <= mejorNoValida.Tiempo) mejorNoValida = nueva;
            }
            var b = mejorValida ?? mejorNoValida;
            o.Referencia = b?.Grafico;
            o.TiempoReferencia = b?.Tiempo ?? 0;
            o.ReferenciaValida = mejorValida != null;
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
            if (m.Abs) c.Abs[i]++;
            if (m.Tc) c.Tc[i]++;
        }

        /// <summary>El ultimo analisis o, si aun no hay ninguno, solo {st}: lo que ensena la pestana Ingeniero.</summary>
        private string Resultado(string estado) => salida != "" ? salida
            : JsonConvert.SerializeObject(new { st = (mensaje != "" ? mensaje + ". " : "") + estado });
    }
}
