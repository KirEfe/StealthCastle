using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Состояние игры, которое живёт между сценами (S1): часы суток, мана, рюкзак, сундук, спасённые Хранители,
    /// собранные точки, свечи и алтари — и сохранение всего этого (world3d.json). Создаётся при первом обращении,
    /// переживает загрузку сцен (DontDestroyOnLoad). Время суток идёт в любой сцене — и дома, и в лесу.
    /// Компоненты сцены (DayNight3D, Inventory3D, Mana3D, ResourceNode3D, Candle3D, Altar3D) только
    /// показывают и меняют это состояние.
    /// Сохранение v3 (2026-11-30): монеты, задания доски и флаг Светлячка удалены; spiritsSaved → keepersSaved
    /// (старые файлы читаются: см. Load)
    /// </summary>
    [DefaultExecutionOrder(-200)]
    public class GameSession3D : MonoBehaviour
    {
        private const int SaveVersion = 6; // v6 (2026-12-02): пролог; старые сохранения — пролог пройден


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
        /// <summary>Спасённые Хранители: каждый ослабляет туман по всему лесу (M1a, Fog3D.Global)</summary>
        public int KeepersSaved { get; private set; }

        /// <summary>Хранитель спасён — туман слабеет навсегда</summary>
        public void SaveKeeper()
        {
            KeepersSaved++;
            Core.Telemetry3D.Event("keeper_saved").Int("count", KeepersSaved).Num("fog", Fog3D.Global).Send();
            SaveSoon();
        }
        // --- Ход игры: флаги и счётчики (К1, v4) ---------------------------------------------
        // Ключи — SliceKeys3D. «Морок забирает» их не трогает: задания продолжаются с того же шага
        private readonly HashSet<string> flags = new HashSet<string>();
        private readonly Dictionary<string, int> counters = new Dictionary<string, int>();
        private readonly List<string> gifts = new List<string>();
        /// <summary>Флаг или счётчик изменился (строка задания, реплики, предметы мира)</summary>
        public event Action ProgressChanged;

        public bool HasFlag(string key) => !string.IsNullOrEmpty(key) && flags.Contains(key);
        public IEnumerable<string> Flags => flags;

        public void SetFlag(string key, bool on = true)
        {
            if (string.IsNullOrEmpty(key)) return;
            if (on ? !flags.Add(key) : !flags.Remove(key)) return;
            Core.Telemetry3D.Event("flag").Str("key", key).Bool("on", on).Send();
            Progress();
        }

        public int GetCounter(string key) => !string.IsNullOrEmpty(key) && counters.TryGetValue(key, out int n) ? n : 0;
        public IEnumerable<KeyValuePair<string, int>> Counters => counters;

        public void SetCounter(string key, int value)
        {
            if (string.IsNullOrEmpty(key) || GetCounter(key) == value) return;
            counters[key] = value;
            Core.Telemetry3D.Event("counter").Str("key", key).Int("value", value).Send();
            Progress();
        }

        public int AddCounter(string key, int delta = 1)
        {
            SetCounter(key, GetCounter(key) + delta);
            return GetCounter(key);
        }

        // Дары (К11): какие есть и активный; реестр даров и их применение — этап 4
        public IReadOnlyList<string> Gifts => gifts;
        public string ActiveGift { get; private set; }
        public bool HasGift(string id) => gifts.Contains(id);

        public void GiveGift(string id)
        {
            if (string.IsNullOrEmpty(id) || gifts.Contains(id)) return;
            gifts.Add(id);
            PreviousGift = ActiveGift;
            ActiveGift = id; // Новый дар сразу в руке: им пользуются на обратном пути (02 §14, шаг 8)
            Core.Telemetry3D.Event("gift_get").Str("gift", id).Send();
            Progress();
        }

        /// <summary>Дар, который был активным до текущего (короткое Q, К11); не сохраняется</summary>
        public string PreviousGift { get; private set; }

        public void SetActiveGift(string id)
        {
            if (!gifts.Contains(id) || ActiveGift == id) return;
            PreviousGift = ActiveGift;
            ActiveGift = id;
            Core.Telemetry3D.Event("gift_select").Str("gift", id).Send();
            Progress();
        }

        /// <summary>Без пролога — стартовые дары из GiftsProfile3D (Огонь), если даров нет совсем. С прологом Огонь даёт ниша камина (К25)</summary>
        private void EnsureStartGifts()
        {
            if (gifts.Count > 0 || SliceProfile3D.Default.prologue.enabled) return;
            foreach (var id in GiftsProfile3D.Default.startGifts)
                if (!string.IsNullOrEmpty(id) && !gifts.Contains(id)) gifts.Add(id);
            if (ActiveGift == null && gifts.Count > 0) ActiveGift = gifts[0];
        }

        /// <summary>Пролог пройден (пропуск F1 — К27; сохранения до v6): флаги шагов, дар Огонь; свечи Рябины — по запросу</summary>
        public void MarkPrologueDone(bool giveCandles)
        {
            foreach (var f in SliceKeys3D.PrologueAll) flags.Add(f);
            var p = SliceProfile3D.Default.prologue;
            if (!string.IsNullOrEmpty(p.giftId) && !gifts.Contains(p.giftId))
            {
                gifts.Add(p.giftId);
                if (ActiveGift == null) ActiveGift = p.giftId;
            }
            if (giveCandles) AddPrologueCandles();
            Core.Telemetry3D.Event("prologue_marked_done").Bool("candles", giveCandles).Send();
            Progress();
        }

        /// <summary>Рябина отдаёт свои свечи (конец пролога, К26)</summary>
        public void AddPrologueCandles()
        {
            FitCandleStock();
            var p = SliceProfile3D.Default.prologue;
            for (int i = 0; i < CandleStock.Length; i++) CandleStock[i] += p.StartCandles(i);
            SaveSoon();
        }

        /// <summary>Часы стоят: идёт пролог в своей сцене (SliceProfile3D.prologue.pauseClock)</summary>
        public bool ClockStopped
        {
            get
            {
                var p = SliceProfile3D.Default.prologue;
                return p.pauseClock && SliceProfile3D.PrologueRunning(this)
                       && UnityEngine.SceneManagement.SceneManager.GetActiveScene().name == p.scene;
            }
        }

        private void Progress()
        {
            ProgressChanged?.Invoke();
            SaveSoon();
        }

        // --- Узелок с добычей (К13): один на весь мир --------------------------------------
        public string BundleScene { get; private set; }
        public Vector3 BundlePosition { get; private set; }
        private int[] bundleItems;
        public bool HasBundle => !string.IsNullOrEmpty(BundleScene);

        /// <summary>«Морок забирает»: старый узелок пропадает; несённое (если есть) ложится новым узелком в точке</summary>
        public void DropBundle(string scene, Vector3 at, int[] items)
        {
            if (HasBundle) Core.Telemetry3D.Event("bundle_lost").Str("scene", BundleScene).At(BundlePosition).Send();
            BundleScene = null;
            bundleItems = null;
            int total = 0;
            if (items != null) foreach (var n in items) total += n;
            if (total > 0)
            {
                BundleScene = scene;
                BundlePosition = at;
                bundleItems = (int[])items.Clone();
                Core.Telemetry3D.Event("bundle_drop").Str("scene", scene).Int("count", total).At(at).Send();
            }
            SaveSoon();
        }

        /// <summary>Подобрать узелок: добыча — в сумку, сколько влезет. true — забран целиком (не влезшее остаётся в узелке)</summary>
        public bool TakeBundle()
        {
            if (!HasBundle) return true;
            int total = 0, left = 0;
            for (int i = 0; i < bundleItems.Length; i++)
            {
                int put = Bag.Add(i, bundleItems[i]);
                total += put;
                bundleItems[i] -= put;
                left += bundleItems[i];
            }
            Core.Telemetry3D.Event("bundle_take").Int("count", total).Int("left", left).At(BundlePosition).Send();
            if (left == 0) { BundleScene = null; bundleItems = null; }
            SaveSoon();
            return left == 0;
        }

        // --- Сумка и сундук (К18, К19): ячейки со стопками, числа — ResourcesProfile3D ---------
        private SlotStore3D bag, chest;
        /// <summary>Сумка героини: «морок забирает» → всё содержимое ложится узелком</summary>
        public SlotStore3D Bag => bag ??= NewStore(true);
        /// <summary>Сундук дома: в безопасности</summary>
        public SlotStore3D Chest => chest ??= NewStore(false);

        private SlotStore3D NewStore(bool isBag)
        {
            var p = ResourcesProfile3D.Default;
            var store = isBag ? new SlotStore3D(p.bagSlots, p.bagStack) : new SlotStore3D(p.chestSlots, p.chestStack);
            store.Changed += SaveSoon;
            return store;
        }

        /// <summary>Профиль поменяли (число ячеек, предел) — хранилища подстраиваются, лишнее не пропадает</summary>
        public void FitStores()
        {
            var p = ResourcesProfile3D.Default;
            Bag.Fit(p.bagSlots, p.bagStack);
            Chest.Fit(p.chestSlots, p.chestStack);
        }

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
            if (!ClockStopped) Elapsed += Time.deltaTime * ClockSpeed;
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
            var speeds = Core.BalanceProfile3D.Active.clockSpeeds;
            if (speeds == null || speeds.Length == 0) return ClockSpeed;
            int i = Array.IndexOf(speeds, ClockSpeed);
            ClockSpeed = speeds[(i + 1) % speeds.Length];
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

        private float fade;
        private Texture2D black;

        /// <summary>Калитка: затемнение → сохранение → загрузка сцены → героиня у метки spawn → свет</summary>
        public void Travel(string scene, string spawn, string reason = "gate")
        {
            if (Traveling) return;
            StartCoroutine(TravelRoutine(scene, spawn, Core.BalanceProfile3D.Active.travelFade, 0f, null, null, reason));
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
        private class Data
        {
            public int version = SaveVersion;
            public string savedAt;
            public int day = 1;
            public bool night;
            public float elapsed;
            public float mana = -1f;
            public int[] carried;   // до v5: несённое по видам (читается для миграции)
            public int[] stash;     // до v5: сундук по видам
            public List<string> bag;   // v5: ячейки сумки «вид|число»
            public List<string> chest; // v5: ячейки сундука
            public int keepersSaved;
            public List<string> collected = new List<string>(); // «сцена/имя|1» — ночной, «|0» — дневной
            public int[] candleStock;
            public int candleTier = -1;
            public float candleLeft;
            public bool candleLit;
            public List<string> altars = new List<string>(); // «сцена/имя|вид|осталось|горит»
            // v4 (2026-11-30): ход игры
            public List<string> flags = new List<string>();
            public List<string> counters = new List<string>(); // «ключ|число»
            public List<string> gifts = new List<string>();
            public string activeGift;
            public string bundleScene;   // Узелок (К13): сцена, точка, добыча
            public Vector3 bundlePos;
            public int[] bundleItems;
        }

        /// <summary>
        /// Поля старых сохранений (v1–v2), которых нет в Data: читаются только при миграции.
        /// coins, fireflyOff, dayQuest, nightQuest — отбрасываются (JsonUtility их просто пропускает)
        /// </summary>
        [Serializable]
        private class LegacyData
        {
            public int spiritsSaved;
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
                    bag = Bag.Save(),
                    chest = Chest.Save(),
                    keepersSaved = KeepersSaved,
                    candleStock = (int[])CandleStock.Clone(),
                    candleTier = CandleTier,
                    candleLeft = CandleLeft,
                    candleLit = CandleLit,
                };
                foreach (var pair in altars)
                    data.altars.Add($"{pair.Key}|{pair.Value.tier}|{pair.Value.left.ToString(System.Globalization.CultureInfo.InvariantCulture)}|{(pair.Value.lit ? 1 : 0)}");
                foreach (var pair in collected) data.collected.Add(pair.Key + (pair.Value ? "|1" : "|0"));
                data.flags.AddRange(flags);
                foreach (var pair in counters) data.counters.Add($"{pair.Key}|{pair.Value}");
                data.gifts.AddRange(gifts);
                data.activeGift = ActiveGift;
                data.bundleScene = BundleScene;
                data.bundlePos = BundlePosition;
                data.bundleItems = bundleItems != null ? (int[])bundleItems.Clone() : null;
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
            LegacyData legacy = null;
            try
            {
                if (!File.Exists(FilePath)) return;
                string json = File.ReadAllText(FilePath);
                data = JsonUtility.FromJson<Data>(json);
                if (data != null && data.version < 3) legacy = JsonUtility.FromJson<LegacyData>(json);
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
            if (data.version >= 5)
            {
                Bag.Load(data.bag, KeepKind);
                Chest.Load(data.chest, KeepKind);
            }
            else
            {
                // До v5 — массивы по видам: раскладываем в ячейки. Лунник (2) убран — отбрасывается; v2 хранил 4-й вид — тоже
                MigrateCounts(data.carried, Bag);
                MigrateCounts(data.stash, Chest);
            }
            // v3: spiritsSaved → keepersSaved
            KeepersSaved = Mathf.Max(0, legacy != null ? legacy.spiritsSaved : data.keepersSaved);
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
                // v1 (точки легаси-сцены World, без «|») пропускаются: той сцены больше нет
                int bar = entry.LastIndexOf('|');
                if (bar > 0) collected[entry.Substring(0, bar)] = entry.EndsWith("|1");
            }
            // v4: ход игры. В v3 и раньше полей нет — списки пустые, задания начинаются с начала
            foreach (var key in data.flags ?? new List<string>())
                if (!string.IsNullOrEmpty(key)) flags.Add(key);
            foreach (var entry in data.counters ?? new List<string>())
            {
                int bar = entry.LastIndexOf('|');
                if (bar > 0 && int.TryParse(entry.Substring(bar + 1), out int n)) counters[entry.Substring(0, bar)] = n;
            }
            foreach (var id in data.gifts ?? new List<string>())
                if (!string.IsNullOrEmpty(id) && !gifts.Contains(id)) gifts.Add(id);
            ActiveGift = gifts.Contains(data.activeGift) ? data.activeGift : gifts.Count > 0 ? gifts[0] : null;
            EnsureStartGifts(); // v3 и раньше: даров в сохранении нет
            if (data.version < 6) MarkPrologueDone(false); // До пролога: игрок уже с Огнём и свечами — пролог не начинаем
            if (!string.IsNullOrEmpty(data.bundleScene) && data.bundleItems != null)
            {
                BundleScene = data.bundleScene;
                BundlePosition = data.bundlePos;
                bundleItems = new int[Resources3D.Count];
                Copy(data.bundleItems, bundleItems);
            }
            Debug.Log($"[GameSession3D] Loaded v{data.version}: day {Day}, {(IsNight ? "night" : "day")}, saved {data.savedAt}");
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
            Bag.Clear();
            Chest.Clear();
            FitStores();
            KeepersSaved = 0;
            collected.Clear();
            // С прологом свечей нет: первую делают у камина, остальные отдаёт Рябина (К26)
            CandleStock = SliceProfile3D.Default.prologue.enabled ? new int[WitchcraftProfile3D.Default.tiers.Length] : StartStock();
            CandleTier = -1;
            CandleLeft = 0f;
            CandleLit = false;
            altars.Clear();
            flags.Clear();
            counters.Clear();
            gifts.Clear();
            ActiveGift = null;
            PreviousGift = null;
            EnsureStartGifts();
            BundleScene = null;
            bundleItems = null;
        }

        private static bool KeepKind(int kind) => kind < Resources3D.Count && !Resources3D.Removed((ResourceKind3D)kind);

        private static void MigrateCounts(int[] counts, SlotStore3D into)
        {
            if (counts == null) return;
            for (int i = 0; i < counts.Length && i < 2; i++) // До v5 были только травы (0) и грибы (1); 2 — лунник, 3 — «Светлячки»
                if (counts[i] > 0) into.Add(i, counts[i]);
        }

        private static void Copy(int[] from, int[] to)
        {
            for (int i = 0; i < to.Length; i++) to[i] = from != null && i < from.Length ? from[i] : 0;
        }
    }
}
