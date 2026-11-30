using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

namespace StealthCastle.Isometric3D.Core
{
    /// <summary>
    /// Телеметрия игровой сессии: одна строка JSON на событие, файл на запуск игры —
    /// persistentDataPath/telemetry/run_*.jsonl. Первая строка (run_start) — заголовок: версия схемы, билд, баланс.
    /// Сессию открывает World3D при входе в первую сцену мира. Вне сессии события молча отбрасываются.
    /// 2026-11-30 (схема 2): уровни, куски, снаряжение роглайта и счётчики формы/погонь удалены.
    /// </summary>
    public static class Telemetry3D
    {
        public const int SchemaVersion = 2;
        public static bool Enabled = true;

        public static string RunId { get; private set; }
        public static string FilePath { get; private set; }
        public static int EventCount { get; private set; }
        public static bool InSession => writer != null;

        private static StreamWriter writer;
        private static float startTime;
        private static readonly TelemetryEvent3D Builder = new TelemetryEvent3D();

        public static string Folder => Path.Combine(Application.persistentDataPath, "telemetry");

        // --- Сессия ----------------------------------------------------------------------

        public static void BeginSession(int seed, Player.PlayerController3D player)
        {
            if (!Enabled) return;
            if (InSession) EndSession("restarted");

            RunId = System.DateTime.Now.ToString("yyyyMMdd_HHmmss", CultureInfo.InvariantCulture) + "_" + (seed & 0xffff).ToString("x4");
            Directory.CreateDirectory(Folder);
            FilePath = Path.Combine(Folder, $"run_{RunId}.jsonl");
            writer = new StreamWriter(FilePath, false, new UTF8Encoding(false));
            EventCount = 0;
            startTime = Time.realtimeSinceStartup;
            Application.quitting -= OnQuit;
            Application.quitting += OnQuit;

            var e = Event("run_start")
                .Int("schema", SchemaVersion)
                .Str("build", Application.version)
                .Str("unity", Application.unityVersion)
                .Str("platform", Application.platform.ToString())
                .Bool("editor", Application.isEditor)
                .Int("seed", seed);
            if (player != null)
                e.Num("walkSpeed", player.WalkSpeed).Num("runSpeed", player.RunSpeed).Num("slowSpeed", player.SlowSpeed);
            e.Raw("balance", BalanceProfile3D.Active.ToJson()); // Снимок: сессии до и после правок баланса сравнимы
            e.Send();
        }

        /// <summary>reason: quit, restarted</summary>
        public static void EndSession(string reason)
        {
            if (!InSession) return;
            Event("run_end")
                .Str("reason", reason)
                .Num("duration", Time.realtimeSinceStartup - startTime)
                .Send();
            writer.Dispose();
            writer = null;
        }

        private static void OnQuit() => EndSession("quit");

        // --- События ---------------------------------------------------------------------

        /// <summary>
        /// Новое событие: Telemetry3D.Event("morok_touch").Str("who", ...).At(pos).Send().
        /// Вне сессии билдер ничего не пишет
        /// </summary>
        public static TelemetryEvent3D Event(string type)
        {
            Builder.Begin(InSession ? type : null, Time.realtimeSinceStartup - startTime);
            return Builder;
        }

        internal static void Write(string line)
        {
            if (writer == null) return;
            writer.WriteLine(line);
            writer.Flush(); // Событий мало, зато файл цел даже после падения редактора
            EventCount++;
        }

        internal static string Quote(string value)
        {
            var sb = new StringBuilder(value.Length + 2).Append('"');
            foreach (char c in value)
            {
                switch (c)
                {
                    case '"': sb.Append("\\\""); break;
                    case '\\': sb.Append("\\\\"); break;
                    case '\n': sb.Append("\\n"); break;
                    case '\r': break;
                    default: sb.Append(c); break;
                }
            }
            return sb.Append('"').ToString();
        }
    }

    /// <summary>Строка события: поля добавляются по цепочке, Send() пишет её в файл сессии</summary>
    public sealed class TelemetryEvent3D
    {
        private readonly StringBuilder sb = new StringBuilder(256);
        private bool active;

        internal void Begin(string type, float time)
        {
            sb.Clear();
            active = type != null;
            if (!active) return;
            sb.Append("{\"t\":").Append(time.ToString("0.00", CultureInfo.InvariantCulture))
              .Append(",\"run\":").Append(Telemetry3D.Quote(Telemetry3D.RunId))
              .Append(",\"type\":").Append(Telemetry3D.Quote(type));
        }

        public TelemetryEvent3D Str(string key, string value)
        {
            if (active) sb.Append(',').Append(Telemetry3D.Quote(key)).Append(':').Append(Telemetry3D.Quote(value ?? ""));
            return this;
        }

        public TelemetryEvent3D Num(string key, float value)
        {
            if (active) sb.Append(',').Append(Telemetry3D.Quote(key)).Append(':').Append(value.ToString("0.###", CultureInfo.InvariantCulture));
            return this;
        }

        public TelemetryEvent3D Int(string key, int value)
        {
            if (active) sb.Append(',').Append(Telemetry3D.Quote(key)).Append(':').Append(value);
            return this;
        }

        public TelemetryEvent3D Bool(string key, bool value)
        {
            if (active) sb.Append(',').Append(Telemetry3D.Quote(key)).Append(':').Append(value ? "true" : "false");
            return this;
        }

        /// <summary>Готовый JSON (массив или объект)</summary>
        public TelemetryEvent3D Raw(string key, string json)
        {
            if (active) sb.Append(',').Append(Telemetry3D.Quote(key)).Append(':').Append(json);
            return this;
        }

        /// <summary>Позиция в плане (x, z)</summary>
        public TelemetryEvent3D At(Vector3 position)
        {
            if (!active) return this;
            return Num("x", position.x).Num("z", position.z);
        }

        public void Send()
        {
            if (!active) return;
            active = false;
            Telemetry3D.Write(sb.Append('}').ToString());
        }
    }
}
