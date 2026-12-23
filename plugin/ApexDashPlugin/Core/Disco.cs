using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using System.Text;
using System.Threading.Tasks;

namespace ApexDash.Core
{
    /// <summary>De que son los datos guardados: cada combinacion de juego, circuito y coche tiene los suyos.</summary>
    public sealed class Clave
    {
        public readonly string Juego, Circuito, Coche;

        public Clave(string juego, string circuito, string coche) { Juego = juego; Circuito = circuito; Coche = coche; }

        public bool Es(string juego, string circuito, string coche) =>
            Juego == juego && Circuito == circuito && Coche == coche;

        /// <summary>Ruta sin extension, valida para Windows.</summary>
        internal string Ruta(string carpeta) =>
            Path.Combine(carpeta, Nombre(Juego), Nombre(Circuito), Nombre(Coche));

        /// <summary>Nombre valido para Windows; la huella distingue los que quedarian iguales al limpiarlos.</summary>
        private static string Nombre(string s)
        {
            string limpio = new string(s.Take(40).Select(x => char.IsLetterOrDigit(x) || x == '-' ? x : '_').ToArray());
            using (var sha = SHA1.Create())
                return limpio + "-" + BitConverter.ToString(sha.ComputeHash(Encoding.UTF8.GetBytes(s)), 0, 4).Replace("-", "");
        }
    }

    /// <summary>Escrituras en segundo plano y en orden. Un fallo se registra, pero no para la grabadora.</summary>
    internal sealed class ColaDisco
    {
        private readonly Action<string, Exception> avisar;
        private Task cola = Task.CompletedTask;

        public ColaDisco(Action<string, Exception> avisar) { this.avisar = avisar; }

        public void Encolar(string siFalla, Action tarea)
        {
            cola = cola.ContinueWith(_ =>
            {
                try { tarea(); }
                catch (Exception e) { avisar(siFalla, e); }
            }, TaskScheduler.Default);
        }

        /// <summary>Espera a que terminen las escrituras pendientes.</summary>
        public void Cerrar() => cola.Wait(3000);
    }
}
