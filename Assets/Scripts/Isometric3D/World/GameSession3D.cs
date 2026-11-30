using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Состояние игры, которое живёт между сценами (S1): часы суток, мана, рюкзак, сундук, монеты, задания,
    /// собранные точки, светлячок — и сохранение всего этого (world3d.json). Создаётся при первом обращении,
    /// переживает загрузку сцен (DontDestroyOnLoad). Время суток идёт в любой сцене — и дома, и в лесу.
    /// Компоненты сцены (DayNight3D, Inventory3D, Mana3D, QuestBoard3D, ResourceNode3D, Firefly3D) только
    /// показывают и меняют это состояние
    /// </summary>
    [DefaultExecutionOrder(-200)]
    public class GameSession3D : MonoBehaviour
    {
        private const int SaveVersion = 2;
        private static readonly float[] ClockSpeeds = { 1f, 10f, 60f };

        private static GameSession3D instance;
        private static bool quitting;

        /// <summary>Сессия (создаётся при первом обращении и загружает сохранение)</summary>
        public static GameSession3D Instance
        {
            get
            {
                if (instance == null && !quitting) Create();
                return instance;
            }
        }

        /// <summary>Сессия уже есть — без создания (для отписок при выгрузке сцены)</summary>
        public static GameSession3D Existing => instance;
        public static string FilePath => Path.Combine(Application.persistentDataPath, "world3d.json");

        // --- Часы ---------------------------------------------------------------------------
        public bool IsNight { get; private set; }
        public int Day { get; private set; } = 1;
        public float Elapsed { get; private set; }
        public float ClockSpeed { get; private set; } = 1f;
        public float PhaseLength => IsNight ? Core.BalanceProfile3D.Active.nightLength : Core.BalanceProfile3D.Active.dayLength;
        public float Remaining => Mathf.Max(0f, PhaseLength - Elapsed);
        /// <summary>true — наступила ночь, false — день</summary>
        public event Action<bool> PhaseChanged;

        // --- Состояние героини и дома ----------------------------------------------------------
        public float Mana { get; set; }
        /// <summary>Спасённые духи леса: каждый ослабляет туман по всему лесу (M1a, Fog3D.Global; спасение — Z2)</summary>
        public int SpiritsSaved { get; private set; }

        /// <summary>Дух леса спасён — туман слабеет навсегда</summary>
        public void SaveSpirit()
        {
            SpiritsSaved++;
            Core.Telemetry3D.Event("spirit_saved").Int("count", SpiritsSaved).Num("fog", Fog3D.Global).Send();
            SaveSoon();
        }
        public int[] Carried { get; private set; } = new int[Resources3D.Count];
        public int[] Stash { get; private set; } = new int[Resources3D.Count];
        public int Coins { get; set; }
        public QuestBoard3D.Quest DayQuest { get; set; }
        public QuestBoard3D.Quest NightQuest { get; set; }
        public bool FireflyOn { get; set; } = true;

        // --- Свечи и алтари (2026-11-26) ---
        /// <summary>Запас свечей по видам (WitchcraftProfile3D.tiers)</summary>
        public int[] CandleStock
        {
            get => candleStock ??= StartStock(); // Не в инициализаторе поля: Resources.Load нельзя звать из конструктора MonoBehaviour
            private set => candleStock = value;
        }
        private int[] candleStock;
        /// <summary>Вид свечи в руке; -1 — в руке нет свечи</summary>
        public int CandleTier { get; set; } = -1;
        /// <summary>Сколько секунд осталось гореть свече в руке</summary>
        public float CandleLeft { get; set; }
        /// <summary>Свеча в руке зажжена</summary>
        public bool CandleLit { get; set; }
        [Serializable]
        public class AltarState
        {
            public int tier = -1;   // -1 — свечи нет
            public float left;      // сколько ей осталось гореть, с
            public bool lit;        // горит (свеча может стоять погашенной — мороки задули)
        }
        private readonly Dictionary<string, AltarState> altars = new Dictionary<string, AltarState>();
        /// <summary>Состояние алтаря по ключу «сцена/имя»; null — ещё не трогали</summary>
        public AltarState GetAltar(string key) => altars.TryGetValue(key, out var a) ? a : null;
        public void SetAltar(string key, AltarState state) { altars[key] = state; SaveSoon(); }

        private static int[] StartStock()
        {
            var tiers = WitchcraftProfile3D.Default.tiers;
            var stock = new int[tiers.Length];
            for (int i = 0; i < tiers.Length; i++) stock[i] = tiers[i].startStock;
            return stock;
        }

        /// <summary>Длина запаса = число видов в профиле (вид добавили — массив растёт)</summary>
        public void FitCandleStock()
        {
            int n = WitchcraftProfile3D.Default.tiers.Length;
            if (CandleStock.Length == n) return;
            var stock = new int[n];
            Array.Copy(CandleStock, stock, Mathf.Min(n, CandleStock.Length));
            CandleStock = stock;
        }
        /// <summary>Телеметрия сессии уже начата (один файл на запуск, а не на сцену)</summary>
        public bool TelemetryStarted { get; set; }

        /// <summary>Метка, у которой появится героиня в следующей сцене (переход через калитку); null — обычный старт</summary>
        public string PendingSpawn { get; private set; }
        public bool Traveling { get; private set; }

        // Собранные точки: «сцена/имя» → ночной ли ресурс (отрастают, когда наступает их фаза)
        private readonly Dictionary<string, bool> collected = new Dictionary<string, bool>();

        [SerializeField] private float autosaveInterval = 20f;
        private float saveTimer;
        private bool suppressSave;

        // Без перезагрузки домена (Enter Play Mode Options) статика пережила бы прошлый запуск
        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics()
        {
            instance = null;
            quitting = false;
        }

        private static void Create()
        {
            var go = new GameObject("GameSession3D");
            DontDestroyOnLoad(go);
            instance = go.AddComponent<GameSession3D>();
            instance.ResetState();
            instance.Load();
        }

        private void Awake()
        {
            if (instance != null && instance != this) { Destroy(gameObject); return; }
            instance = this;
        }

        private void OnApplicationQuit()
        {
            Save();
            quitting = true;
        }

        private void OnDestroy()
        {
            if (instance == this) instance = null;
        }

        private void Update()
        {
            // Время суток идёт только в игре: на экране поимки (timeScale 0) часы стоят сами
            Elapsed += Time.deltaTime * ClockSpeed;
            if (Elapsed >= PhaseLength) SetNight(!IsNight, DayNight3D.Source.Timer);

            saveTimer += Time.unscaledDeltaTime;
            if (saveTimer >= autosaveInterval) Save();
        }

        // --- Часы: смена фазы -----------------------------------------------------------------

        /// <summary>Переключить фазу сейчас (таймер, отладка, сон). Новая фаза начинается с начала</summary>
        public void SetNight(bool night, DayNight3D.Source source)
        {
            if (!night && IsNight) Day++;
            IsNight = night;
            Elapsed = 0f;
            BeginPhase(source);
        }

        /// <summary>Следующее утро (поимка): ночью — рассвет, днём — остаток дня и ночь пропускаются</summary>
        public void SetMorning(DayNight3D.Source source)
        {
            if (IsNight)
            {
                SetNight(false, source);
                return;
            }
            Day++;
            Elapsed = 0f;
            BeginPhase(source);
        }

        public float CycleClockSpeed()
        {
            int i = Array.IndexOf(ClockSpeeds, ClockSpeed);
            ClockSpeed = ClockSpeeds[(i + 1) % ClockSpeeds.Length];
            return ClockSpeed;
        }

        private void BeginPhase(DayNight3D.Source source)
        {
            // Отрастает всё, чья фаза наступила, — даже в сцене, которая сейчас не загружена
            var regrown = new List<string>();
            foreach (var pair in collected) if (pair.Value == IsNight) regrown.Add(pair.Key);
            foreach (var key in regrown) collected.Remove(key);

            Core.Telemetry3D.Event(IsNight ? "night_start" : "day_start")
                .Int("day", Day)
                .Str("source", source.ToString().ToLowerInvariant())
                .Send();
            PhaseChanged?.Invoke(IsNight);
            SaveSoon();
        }

        // --- Переходы между сценами (S3) ----------------------------------------------------

        private const float TravelFade = 0.35f;
        private float fade;
        private Texture2D black;

        /// <summary>Калитка: затемнение → сохранение → загрузка сцены → героиня у метки spawn → свет</summary>
        public void Travel(string scene, string spawn, string reason = "gate")
        {
            if (Traveling) return;
            StartCoroutine(TravelRoutine(scene, spawn, TravelFade, 0f, null, null, reason));
        }

        /// <summary>
        /// Дорога домой после проигрыша (S4; сейчас — поимка, потом — «морок забирает», M2):
        /// затемнение fadeTime → atDark (ещё в старой сцене: потеря несённого, утро, мана) → подпись на чёрном
        /// не меньше holdTime, пока грузится дом → героиня у метки spawn → свет. Одно затемнение на весь путь
        /// </summary>
        public void ReturnHome(string scene, string spawn, float fadeTime, float holdTime,
            System.Action atDark, System.Func<string> message, string reason)
        {
            if (Traveling) return;
            StartCoroutine(TravelRoutine(scene, spawn, fadeTime, holdTime, atDark, message, reason));
        }

        /// <summary>World3D забирает метку при старте сцены</summary>
        public string TakePendingSpawn()
        {
            var spawn = PendingSpawn;
            PendingSpawn = null;
            return spawn;
        }

        private System.Collections.IEnumerator TravelRoutine(string scene, string spawn, float fadeTime, float holdTime,
            System.Action atDark, System.Func<string> message, string reason)
        {
            Traveling = true;
            var from = UnityEngine.SceneManagement.SceneManager.GetActiveScene().name;
            Core.Telemetry3D.Event("travel").Str("from", from).Str("to", scene).Str("phase", IsNight ? "night" : "day")
                .Str("reason", reason).Send();
            var player = FindFirstObjectByType<Player.PlayerController3D>();
            if (player != null) player.SetInputEnabled(false);
            for (float t = 0f; t < fadeTime; t += Time.unscaledDeltaTime)
            {
                fade = t / fadeTime;
                yield return null;
            }
            fade = 1f;
            atDark?.Invoke();
            fadeText = message?.Invoke();
            float shownAt = Time.unscaledTime;
            Save();
            PendingSpawn = spawn;
            var load = UnityEngine.SceneManagement.SceneManager.LoadSceneAsync(scene);
            while (load != null && !load.isDone) yield return null;
            yield return null; // Start новой сцены прошёл: героиня уже у метки
            while (Time.unscaledTime - shownAt < holdTime) yield return null;
            fadeText = null;
            for (float t = 0f; t < fadeTime; t += Time.unscaledDeltaTime)
            {
                fade = 1f - t / fadeTime;
                yield return null;
            }
            fade = 0f;
            Traveling = false;
        }

        private string fadeText;
        private GUIStyle fadeStyle;

        private void OnGUI()
        {
            if (fade <= 0f) return;
            if (black == null)
            {
                black = new Texture2D(1, 1);
                black.SetPixel(0, 0, Color.black);
                black.Apply();
            }
            if (fadeStyle == null)
            {
                // Как подпись затемнения в World3D (сон, поимка в сцене)
                fadeStyle = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.MiddleCenter, fontSize = Mathf.RoundToInt(Screen.height / 24f) };
                fadeStyle.normal.textColor = new Color(0.9f, 0.88f, 0.8f);
            }
            GUI.depth = -100;
            GUI.color = new Color(1f, 1f, 1f, fade);
            GUI.DrawTexture(new Rect(0f, 0f, Screen.width, Screen.height), black);
            if (!string.IsNullOrEmpty(fadeText)) GUI.Label(new Rect(0f, 0f, Screen.width, Screen.height), fadeText, fadeStyle);
            GUI.color = Color.white;
        }

        // --- Собранные точки -----------------------------------------------------------------

        public bool IsCollected(string key) => collected.ContainsKey(key);
        public void MarkCollected(string key, bool nightKind) => collected[key] = nightKind;

        // --- Сохранение ----------------------------------------------------------------------

        [Serializable]
        private class QuestSave
        {
            public bool has;
            public int kind;
            public int amount;
            public int reward;
            public bool done;
        }

        [Serializable]
        private class Data
        {
            public int version = SaveVersion;
            public string savedAt;
            public int day = 1;
            public bool night;
            public float elapsed;
            public float mana = -1f;
            public int[] carried;
            public int[] stash;
            public int coins;
            public bool fireflyOff;
            public int spiritsSaved;
            public QuestSave dayQuest;
            public QuestSave nightQuest;
            public List<string> collected = new List<string>(); // «сцена/имя|1» — ночной, «|0» — дневной
            public int[] candleStock;
            public int candleTier = -1;
            public float candleLeft;
            public bool candleLit;
            public List<string> altars = new List<string>(); // «сцена/имя|вид|осталось|горит»
        }

        /// <summary>Сохранить в ближайшем кадре (подписчики события ещё обновляют своё состояние)</summary>
        public void SaveSoon() => saveTimer = autosaveInterval;

        public void Save()
        {
            saveTimer = 0f;
            if (suppressSave) return;
            try
            {
                var data = new Data
                {
                    savedAt = DateTime.Now.ToString("s"),
                    day = Day,
                    night = IsNight,
                    elapsed = Elapsed,
                    mana = Mana,
                    carried = (int[])Carried.Clone(),
                    stash = (int[])Stash.Clone(),
                    coins = Coins,
                    fireflyOff = !FireflyOn,
                    spiritsSaved = SpiritsSaved,
                    dayQuest = Pack(DayQuest),
                    nightQuest = Pack(NightQuest),
                    candleStock = (int[])CandleStock.Clone(),
                    candleTier = CandleTier,
                    candleLeft = CandleLeft,
                    candleLit = CandleLit,
                };
                foreach (var pair in altars)
                    data.altars.Add($"{pair.Key}|{pair.Value.tier}|{pair.Value.left.ToString(System.Globalization.CultureInfo.InvariantCulture)}|{(pair.Value.lit ? 1 : 0)}");
                foreach (var pair in collected) data.collected.Add(pair.Key + (pair.Value ? "|1" : "|0"));
                File.WriteAllText(FilePath, JsonUtility.ToJson(data, true));
            }
            catch (Exception e)
            {
                Debug.LogWarning("[GameSession3D] Save failed: " + e.Message);
            }
        }

        private void Load()
        {
            Data data;
            try
            {
                if (!File.Exists(FilePath)) return;
                data = JsonUtility.FromJson<Data>(File.ReadAllText(FilePath));
            }
            catch (Exception e)
            {
                Debug.LogWarning("[GameSession3D] Load failed, starting fresh: " + e.Message);
                return;
            }
            if (data == null) return;

            Day = Mathf.Max(1, data.day);
            IsNight = data.night;
            Elapsed = Mathf.Clamp(data.elapsed, 0f, Mathf.Max(0f, PhaseLength - 1f));
            if (data.mana >= 0f) Mana = Mathf.Min(data.mana, Core.BalanceProfile3D.Active.manaMax);
            Copy(data.carried, Carried);
            Copy(data.stash, Stash);
            Coins = data.coins;
            FireflyOn = !data.fireflyOff;
            SpiritsSaved = Mathf.Max(0, data.spiritsSaved);
            DayQuest = Unpack(data.dayQuest);
            NightQuest = Unpack(data.nightQuest);
            if (data.candleStock != null && data.candleStock.Length > 0)
            {
                CandleStock = (int[])data.candleStock.Clone();
                CandleTier = data.candleTier;
                CandleLeft = data.candleLeft;
                CandleLit = data.candleLit;
            }
            FitCandleStock();
            foreach (var entry in data.altars ?? new List<string>())
            {
                var parts = entry.Split('|');
                if (parts.Length < 4) continue;
                float.TryParse(parts[2], System.Globalization.NumberStyles.Float, System.Globalization.CultureInfo.InvariantCulture, out float left);
                altars[parts[0]] = new AltarState { tier = int.TryParse(parts[1], out int t) ? t : -1, left = left, lit = parts[3] == "1" };
            }
            foreach (var entry in data.collected ?? new List<string>())
            {
                if (data.version < 2)
                {
                    // v1: только имя точки в сцене мира; ночные — лунник и светлячки
                    bool nightKind = entry.StartsWith("Moonflower") || entry.StartsWith("Firefly");
                    collected["Isometric3D_World/" + entry] = nightKind;
                    continue;
                }
                int bar = entry.LastIndexOf('|');
                if (bar > 0) collected[entry.Substring(0, bar)] = entry.EndsWith("|1");
            }
            Debug.Log($"[GameSession3D] Loaded: day {Day}, {(IsNight ? "night" : "day")}, saved {data.savedAt}");
        }

        /// <summary>F1: удалить сохранение и начать мир заново (сцена перезагружается)</summary>
        public void ResetWorld()
        {
            if (File.Exists(FilePath)) File.Delete(FilePath);
            ResetState();
            Core.Telemetry3D.Event("world_reset").Send();
            suppressSave = true; // Выгрузка сцены не должна записать старое состояние обратно
            Core.GameManager3D.Instance?.ReloadActiveScene();
            suppressSave = false;
        }

        private void ResetState()
        {
            Day = 1;
            IsNight = false;
            Elapsed = 0f;
            ClockSpeed = 1f;
            Mana = Core.BalanceProfile3D.Active.manaMax;
            Carried = new int[Resources3D.Count];
            Stash = new int[Resources3D.Count];
            Coins = 0;
            DayQuest = null;
            NightQuest = null;
            FireflyOn = true;
            SpiritsSaved = 0;
            collected.Clear();
            CandleStock = StartStock();
            CandleTier = -1;
            CandleLeft = 0f;
            CandleLit = false;
            altars.Clear();
        }

        private static void Copy(int[] from, int[] to)
        {
            for (int i = 0; i < to.Length; i++) to[i] = from != null && i < from.Length ? from[i] : 0;
        }

        private static QuestSave Pack(QuestBoard3D.Quest q) => q == null ? new QuestSave() : new QuestSave
        {
            has = true, kind = (int)q.kind, amount = q.amount, reward = q.reward, done = q.done,
        };

        private static QuestBoard3D.Quest Unpack(QuestSave s) => s == null || !s.has ? null : new QuestBoard3D.Quest
        {
            kind = (ResourceKind3D)s.kind, amount = s.amount, reward = s.reward, done = s.done,
        };
    }
}
