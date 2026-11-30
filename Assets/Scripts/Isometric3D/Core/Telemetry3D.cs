using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;

namespace StealthCastle.Isometric3D.Core
{
    /// <summary>
    /// Причина обнаружения. Одно поле на всё: экран смерти, индикатор подозрения и телеметрия —
    /// поэтому «понятная смерть» из ГДД и метрика §15 считаются одинаково
    /// </summary>
    public enum DetectionCause3D { SeenUndisguised, SeenMovingForm, Noise, Scent, Inspector, Magic, Scanner, Alert }

    /// <summary>
    /// Телеметрия забегов: одна строка JSON на событие, файл на забег —
    /// persistentDataPath/telemetry/run_*.jsonl. Первая строка (run_start) — заголовок: версия схемы, билд, снаряжение.
    /// Покадровое не пишется: время по режимам движения копится и уходит одной строкой в level_end.
    /// Вне забега события молча отбрасываются.
    /// </summary>
    public static class Telemetry3D
    {
        public const int SchemaVersion = 1;
        public static bool Enabled = true;

        public static string RunId { get; private set; }
        public static string FilePath { get; private set; }
        public static int EventCount { get; private set; }
        public static bool InRun => writer != null;
        public static bool InLevel { get; private set; }
        public static int Level { get; private set; }

        /// <summary>Счётчики текущего уровня — для панели F1 и строки level_end</summary>
        public class LevelStats
        {
            public float idle, slow, walk, run, formStill, formMove; // Секунды по режимам (только в Playing)
            public float cooldown, cooldownIdle;                // На откате и из них стоя на месте (гипотеза ГДД «игрок просто ждёт»)
            public int forms, chases, chests, noiseHeard, checks; // checks — страж пошёл проверять по шкале подозрения
            public float Total => idle + slow + walk + run + formStill + formMove;
        }
        public static readonly LevelStats Current = new LevelStats();

        private static StreamWriter writer;
        private static float runStartTime;
        private static float levelStartTime;
        private static readonly TelemetryEvent3D Builder = new TelemetryEvent3D();

        public static string Folder => Path.Combine(Application.persistentDataPath, "telemetry");

        // --- Забег и уровень -------------------------------------------------------------

        public static void BeginRun(int seed, ArtifactData3D artifact, Meta.MetaProgress3D progress,
            Player.PlayerController3D player)
        {
            if (!Enabled) return;
            if (InRun) EndRun("restarted", 0, 0);

            RunId = System.DateTime.Now.ToString("yyyyMMdd_HHmmss", CultureInfo.InvariantCulture) + "_" + (seed & 0xffff).ToString("x4");
            Directory.CreateDirectory(Folder);
            FilePath = Path.Combine(Folder, $"run_{RunId}.jsonl");
            writer = new StreamWriter(FilePath, false, new UTF8Encoding(false));
            EventCount = 0;
            runStartTime = Time.realtimeSinceStartup;
            InLevel = false;
            Level = 0;
            EnsureSampler();

            var upgrades = new StringBuilder("{");
            if (progress != null)
            {
                for (int i = 0; i < progress.upgrades.Count; i++)
                {
                    if (i > 0) upgrades.Append(',');
                    upgrades.Append(Quote(progress.upgrades[i].id)).Append(':').Append(progress.upgrades[i].level);
                }
            }
            upgrades.Append('}');

            var disguise = player != null ? player.GetComponent<Mechanics.DisguiseSystem3D>() : null;
            var e = Event("run_start")
                .Int("schema", SchemaVersion)
                .Str("build", Application.version)
                .Str("unity", Application.unityVersion)
                .Str("platform", Application.platform.ToString())
                .Bool("editor", Application.isEditor)
                .Int("seed", seed)
                .Str("artifact", artifact != null ? artifact.name : "")
                .Raw("upgrades", upgrades.ToString())
                .Int("runsBefore", progress != null ? progress.runs : 0)
                .Bool("testRun", World.TestRun3D.Active); // Тестовый забег по выбранным кускам — в статистику не мешать
            if (player != null)
                e.Num("walkSpeed", player.WalkSpeed).Num("runSpeed", player.RunSpeed).Num("crawlSpeed", player.CrawlSpeed);
            if (disguise != null)
                e.Num("formTime", disguise.TotalTime).Num("scanRadius", disguise.ScanRadius);
            e.Raw("balance", BalanceProfile3D.Active.ToJson()); // Снимок: сессии до и после правок баланса сравнимы
            e.Send();
        }

        public static void BeginLevel(int level, int layoutVariant, IReadOnlyList<GameObject> pieces)
        {
            if (!InRun) return;
            if (InLevel) EndLevel("restart");
            Level = level;
            InLevel = true;
            levelStartTime = Time.realtimeSinceStartup;
            Current.idle = Current.slow = Current.walk = Current.run = Current.formStill = Current.formMove = 0f;
            Current.cooldown = Current.cooldownIdle = 0f;
            Current.forms = Current.chases = Current.chests = Current.noiseHeard = Current.checks = 0;

            var names = new StringBuilder("[");
            int guards = 0;
            for (int i = 0; pieces != null && i < pieces.Count; i++)
            {
                if (pieces[i] == null) continue;
                if (names.Length > 1) names.Append(',');
                names.Append(Quote(PieceName(pieces[i])));
                guards += pieces[i].GetComponentsInChildren<Enemies.EnemyAI3D>(true).Length;
            }
            names.Append(']');
            int exits = 0;
            for (int i = 0; pieces != null && i < pieces.Count; i++)
                if (pieces[i] != null) exits += pieces[i].GetComponentsInChildren<World.LevelExit3D>(true).Length;
            Event("level_start").Int("variant", layoutVariant).Raw("pieces", names.ToString()).Int("guards", guards).Int("exits", exits).Send();
        }

        /// <summary>outcome: cleared, caught, restart, abandoned</summary>
        public static void EndLevel(string outcome)
        {
            if (!InRun || !InLevel) return;
            Event("level_end")
                .Str("outcome", outcome)
                .Num("time", Current.Total) // Игровое время (Playing), без планирования на общем плане
                .Num("wall", Time.realtimeSinceStartup - levelStartTime)
                .Num("idle", Current.idle).Num("slow", Current.slow).Num("walk", Current.walk).Num("run", Current.run)
                .Num("formStill", Current.formStill).Num("formMove", Current.formMove)
                .Num("cooldown", Current.cooldown).Num("cooldownIdle", Current.cooldownIdle)
                .Int("forms", Current.forms).Int("chases", Current.chases).Int("chests", Current.chests)
                .Int("noiseHeard", Current.noiseHeard).Int("checks", Current.checks)
                .Send();
            InLevel = false;
        }

        /// <summary>reason: death, debug_home</summary>
        public static void EndRun(string reason, int levelsCleared, int loot)
        {
            if (!InRun) return;
            if (InLevel) EndLevel(reason == "death" ? "caught" : "abandoned");
            Event("run_end")
                .Str("reason", reason)
                .Int("levelsCleared", levelsCleared)
                .Int("loot", loot)
                .Num("duration", Time.realtimeSinceStartup - runStartTime)
                .Send();
            writer.Dispose();
            writer = null;
        }

        // --- События ---------------------------------------------------------------------

        /// <summary>
        /// Новое событие: Telemetry3D.Event("chase_start").Str("cause", ...).At(pos).Send().
        /// Вне забега билдер ничего не пишет
        /// </summary>
        public static TelemetryEvent3D Event(string type)
        {
            Builder.Begin(InRun ? type : null, Time.realtimeSinceStartup - runStartTime, Level);
            return Builder;
        }

        internal static void Write(string line)
        {
            if (writer == null) return;
            writer.WriteLine(line);
            writer.Flush(); // Событий мало, зато файл цел даже после падения редактора
            EventCount++;
        }

        internal static void CountForm() { if (InLevel) Current.forms++; }
        internal static void CountChase() { if (InLevel) Current.chases++; }
        internal static void CountChest() { if (InLevel) Current.chests++; }
        internal static void CountNoiseHeard() { if (InLevel) Current.noiseHeard++; }
        internal static void CountCheck() { if (InLevel) Current.checks++; }

        /// <summary>Кусок уровня, в котором точка (по плану x, z), или пустая строка</summary>
        public static string PieceAt(Vector3 position)
        {
            var generator = Object.FindFirstObjectByType<World.LevelGenerator3D>();
            if (generator == null) return "";
            float half = World.LevelPiece3D.Size * 0.5f;
            foreach (var piece in generator.SpawnedPieces)
            {
                if (piece == null) continue;
                var delta = position - piece.transform.position;
                if (Mathf.Abs(delta.x) <= half && Mathf.Abs(delta.z) <= half) return PieceName(piece);
            }
            return "";
        }

        private static string PieceName(GameObject piece) => piece.name.Replace("(Clone)", "");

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

        // --- Время по режимам движения ---------------------------------------------------

        private static void EnsureSampler()
        {
            if (Object.FindFirstObjectByType<TelemetrySampler3D>() != null) return;
            var go = new GameObject("Telemetry3D") { hideFlags = HideFlags.HideInHierarchy };
            Object.DontDestroyOnLoad(go);
            go.AddComponent<TelemetrySampler3D>();
        }

        internal static void Sample(float dt)
        {
            if (!InLevel) return;
            var manager = GameManager3D.Instance;
            if (manager == null || manager.CurrentState != GameManager3D.GameState.Playing) return;
            var player = Object.FindFirstObjectByType<Player.PlayerController3D>();
            if (player == null) return;

            var disguise = player.GetComponent<Mechanics.DisguiseSystem3D>();
            if (disguise != null && !disguise.IsDisguised && disguise.CooldownRemaining > 0f)
            {
                Current.cooldown += dt;
                if (!player.IsMoving) Current.cooldownIdle += dt;
            }
            switch (player.CurrentMode)
            {
                case Player.PlayerController3D.MoveMode.Form:
                    if (player.IsMoving) Current.formMove += dt; else Current.formStill += dt;
                    break;
                case Player.PlayerController3D.MoveMode.Slow: Current.slow += dt; break;
                case Player.PlayerController3D.MoveMode.Walk: Current.walk += dt; break;
                case Player.PlayerController3D.MoveMode.Run: Current.run += dt; break;
                default: Current.idle += dt; break;
            }
        }
    }

    /// <summary>Строка события: поля добавляются по цепочке, Send() пишет её в файл забега</summary>
    public sealed class TelemetryEvent3D
    {
        private readonly StringBuilder sb = new StringBuilder(256);
        private bool active;

        internal void Begin(string type, float time, int level)
        {
            sb.Clear();
            active = type != null;
            if (!active) return;
            sb.Append("{\"t\":").Append(time.ToString("0.00", CultureInfo.InvariantCulture))
              .Append(",\"run\":").Append(Telemetry3D.Quote(Telemetry3D.RunId))
              .Append(",\"lvl\":").Append(level)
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

        /// <summary>Позиция в плане и кусок уровня</summary>
        public TelemetryEvent3D At(Vector3 position)
        {
            if (!active) return this;
            return Num("x", position.x).Num("z", position.z).Str("piece", Telemetry3D.PieceAt(position));
        }

        public void Send()
        {
            if (!active) return;
            active = false;
            Telemetry3D.Write(sb.Append('}').ToString());
        }
    }

    /// <summary>Копит время по режимам движения игрока каждый кадр</summary>
    public class TelemetrySampler3D : MonoBehaviour
    {
        private void Update() => Telemetry3D.Sample(Time.deltaTime);

        private void OnApplicationQuit() => Telemetry3D.EndRun("quit", 0, 0);
    }
}
