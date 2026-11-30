using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Постоянный мир (W1): одна большая локация, собранная руками. Дом с участком — безопасный хаб,
    /// за калиткой — зоны. NavMesh запечён в редакторе (StealthCastle/3D/World/Build World Scene).
    /// Подключает стражей (игрок, баланс, поимка), ставит героиню в точку старта.
    /// W3: выпускает и убирает монстров по смене суток (Monster3D); участок — безопасная зона:
    /// монстры туда не ходят (NavMesh), погоня у забора бросается, поимка на участке не считается
    /// </summary>
    public class World3D : MonoBehaviour
    {
        [SerializeField] private Transform playerSpawn;
        [SerializeField] private LayerMask wallMask; // Стражи не видят сквозь стены, деревья и дома
        [Tooltip("Безопасный участок вокруг дома (мировые координаты)")]
        [SerializeField] private Bounds safeZone = new Bounds(new Vector3(54f, 0f, 12f), new Vector3(36f, 10f, 24f));
        [Tooltip("Где героиня просыпается: после сна и после поимки (W4)")]
        [SerializeField] private Transform wakePoint;
        [SerializeField] private float fadeTime = 0.8f;
        [SerializeField] private float holdTime = 1.6f;
        [Header("Проигрыш → дом (S4)")]
        [Tooltip("Сцена, куда героиня возвращается после поимки (потом — «морок забирает»). Пусто или эта же сцена — просыпается здесь, у wakePoint")]
        [SerializeField] private string homeScene = "Isometric3D_Home";
        [Tooltip("Метка в сцене дома, у которой героиня просыпается (объект с таким именем)")]
        [SerializeField] private string homeWakeSpawn = "WakePoint";

        public static World3D Current { get; private set; }
        public Transform PlayerSpawn => playerSpawn;
        public Bounds SafeZone => safeZone;
        /// <summary>Сцена дома и метка пробуждения (проигрыш, F7 «Домой»)</summary>
        public string HomeScene => homeScene;
        public string HomeWakeSpawn => homeWakeSpawn;
        /// <summary>И3: только вошла в сцену — духи её не замечают (профиль баланса, arrivalGrace)</summary>
        public bool InArrivalGrace => Time.time - arrivedAt < Core.BalanceProfile3D.Active.arrivalGrace;
        private float arrivedAt;
        /// <summary>Идёт затемнение (сон, поимка): управление выключено, монстры героиню не замечают</summary>
        public bool Busy { get; private set; }

        /// <summary>Поймали в мире: несённое теряется. Подписчик — ресурсы (W5)</summary>
        public static event System.Action OnCarriedLost;

        private readonly List<Monster3D> monsters = new List<Monster3D>();
        private Player.PlayerController3D player;

        private void Awake()
        {
            Current = this;
            arrivedAt = Time.time;
            if (GetComponent<FogField3D>() == null) gameObject.AddComponent<FogField3D>(); // Клочья тумана (M1b), только в игре
            // Свеча, огненная искра и алтари (2026-11-26) — только в игре, сцены не пересобираем
            if (GetComponent<Candle3D>() == null) gameObject.AddComponent<Candle3D>();
            if (GetComponent<FireSpell3D>() == null) gameObject.AddComponent<FireSpell3D>();
            foreach (var marker in FindObjectsByType<LevelMarker3D>(FindObjectsSortMode.None))
                if (marker.kind == LevelMarker3D.Kind.Altar && marker.GetComponent<Altar3D>() == null) marker.gameObject.AddComponent<Altar3D>();
            player = FindFirstObjectByType<Player.PlayerController3D>();
            // Сессия в мире пишется как забег: события суток и стелса попадают в один файл
            var session = GameSession3D.Instance;
            if (!session.TelemetryStarted || !Core.Telemetry3D.InRun)
            {
                // Один файл телеметрии на запуск игры, а не на каждую загрузку сцены (S1)
                Core.Telemetry3D.BeginRun(System.Environment.TickCount, null, Meta.MetaProgress3D.Current, player);
                Core.Telemetry3D.Event("world_start").Int("day", session.Day).Bool("night", session.IsNight).Send();
                session.TelemetryStarted = true;
            }
            Core.Telemetry3D.Event("scene_enter").Str("scene", gameObject.scene.name).Send();
            foreach (var guard in GetComponentsInChildren<Enemies.EnemyAI3D>(true))
            {
                guard.PlayerTransform = player != null ? player.transform : null;
                guard.SetWallMask(wallMask);
                guard.ApplyBalance(Core.BalanceProfile3D.Active);
            }
            // Т3: профиль баланса — и героине (скорости, шум, форма); раньше в мире он применялся только к духам,
            // и героиня ходила на значениях префаба (2 / 5 / 8 м/с)
            Core.BalanceProfile3D.Active.ApplyToPlayer(player);
            monsters.AddRange(GetComponentsInChildren<Monster3D>(true));
            Enemies.EnemyAI3D.SafeZone = p => Busy || InArrivalGrace || IsSafe(p); // Участок и затемнение: героиню не видят, не слышат, не ловят
            Enemies.EnemyAI3D.CatchHandler = HandleCaught;
            DayNight3D.OnPhaseChanged += HandlePhaseChanged;
        }

        // В Start: Rigidbody героини готов только после её Awake; монстры уже прошли свой Awake (точка дома, цвет)
        private void Start()
        {
            // Пришла через калитку — к её метке; иначе — обычная точка старта сцены
            var spawnName = GameSession3D.Instance.TakePendingSpawn();
            var spawnPoint = playerSpawn;
            if (!string.IsNullOrEmpty(spawnName))
            {
                var marked = GameObject.Find(spawnName);
                if (marked != null) spawnPoint = marked.transform;
                else Debug.LogWarning($"[World3D] Spawn '{spawnName}' not found in {gameObject.scene.name}");
            }
            if (player != null && spawnPoint != null)
            {
                var capsule = player.GetComponent<CapsuleCollider>();
                player.TeleportTo(spawnPoint.position + Vector3.up * (capsule != null ? capsule.height * 0.5f : 1f));
            }
            bool night = DayNight3D.Current != null && DayNight3D.Current.IsNight;
            foreach (var m in monsters)
            {
                if (!m.ShouldBeOut(night)) m.gameObject.SetActive(false);
            }
        }

        private void OnDestroy()
        {
            DayNight3D.OnPhaseChanged -= HandlePhaseChanged;
            if (Current == this)
            {
                Enemies.EnemyAI3D.SafeZone = null;
                Enemies.EnemyAI3D.CatchHandler = null;
            }
            if (Current == this) Current = null;
        }

        /// <summary>Правки баланса (F8, «Сброс») — духам сцены сразу, без перезагрузки</summary>
        public void ReapplyBalance()
        {
            foreach (var guard in GetComponentsInChildren<Enemies.EnemyAI3D>(true))
                guard.ApplyBalance(Core.BalanceProfile3D.Active);
        }

        public bool IsSafe(Vector3 position)
        {
            var p = new Vector3(position.x, safeZone.center.y, position.z);
            return safeZone.Contains(p);
        }

        private Vector3 PlayerPosition => player != null ? player.transform.position : new Vector3(0f, 0f, -1000f);

        private void HandlePhaseChanged(bool night)
        {
            int outCount = 0;
            foreach (var m in monsters)
            {
                bool shouldBeOut = m.ShouldBeOut(night);
                if (shouldBeOut && !m.IsOut) m.Appear(PlayerPosition);
                else if (!shouldBeOut) m.Leave();
                if (shouldBeOut) outCount++;
            }
            Core.Telemetry3D.Event("monsters").Str("phase", night ? "night" : "day").Int("active", outCount).Send();
        }

        // --- Сон и поимка (W4) -------------------------------------------------------------

        /// <summary>Кровать: ночью — спать до утра, днём — ждать ночи. Время суток меняется в темноте</summary>
        public void Sleep()
        {
            var dayNight = DayNight3D.Current;
            if (Busy || dayNight == null) return;
            bool wasNight = dayNight.IsNight;
            Core.Telemetry3D.Event("sleep").Str("from", wasNight ? "night" : "day").Int("day", dayNight.Day)
                .Num("left", dayNight.Remaining).Send();
            StartCoroutine(Blackout(
                () =>
                {
                    dayNight.SetNight(!wasNight, DayNight3D.Source.Sleep);
                    Mana3D.Current?.RestoreFull(); // Сон восстанавливает ману
                },
                () => wasNight ? $"Утро. День {dayNight.Day}" : $"Стемнело. Ночь {dayNight.Day}"));
        }

        /// <summary>
        /// Поймали: затемнение, героиня просыпается дома следующим утром, несённое потеряно.
        /// Временное правило прототипа — цену поимки решим в полном концепте
        /// </summary>
        private void HandleCaught(Enemies.EnemyAI3D monster)
        {
            var dayNight = DayNight3D.Current;
            if (Busy || InArrivalGrace || IsSafe(PlayerPosition)) return;
            Core.Telemetry3D.Event("caught")
                .Str("monster", monster != null ? monster.name : "")
                .Str("cause", monster != null ? monster.LastDetectionCause.ToString() : "")
                .Str("phase", dayNight != null && dayNight.IsNight ? "night" : "day")
                .Int("day", dayNight != null ? dayNight.Day : 0)
                .At(PlayerPosition)
                .Send();
            System.Func<string> message = () =>
                $"Тебя схватили…\nОчнулась дома. Утро, день {(dayNight != null ? dayNight.Day : 1)}.\nВсё, что несла, потеряно";
            LoseAndWakeHome(message, "caught");
        }

        /// <summary>
        /// Мана кончилась в тумане: «морок забирает» — затемнение, светлячок уводит героиню домой, несённое потеряно
        /// </summary>
        public void MorokTakes()
        {
            var dayNight = DayNight3D.Current;
            if (Busy || IsSafe(PlayerPosition)) return;
            Core.Telemetry3D.Event("morok_took").Str("phase", dayNight != null && dayNight.IsNight ? "night" : "day")
                .Int("day", dayNight != null ? dayNight.Day : 0).At(PlayerPosition).Send();
            System.Func<string> message = () =>
                $"Туман забрал все силы…\nСветлячок вывел тебя домой. Утро, день {(dayNight != null ? dayNight.Day : 1)}.\nВсё, что несла, потеряно";
            LoseAndWakeHome(message, "morok");
        }

        /// <summary>Проигрыш вылазки: затемнение, героиня просыпается дома утром с полной маной, несённое потеряно</summary>
        private void LoseAndWakeHome(System.Func<string> message, string reason)
        {
            var dayNight = DayNight3D.Current;
            if (!string.IsNullOrEmpty(homeScene) && homeScene != gameObject.scene.name)
            {
                // Лес: одно затемнение до самого дома — его ведёт сессия, она живёт между сценами
                Busy = true; // Пока темнеет, ловить и проходить калитки нельзя; флаг уйдёт вместе со сценой
                player?.SetInputEnabled(false);
                GameSession3D.Instance.ReturnHome(homeScene, homeWakeSpawn, fadeTime, holdTime,
                    () =>
                    {
                        OnCarriedLost?.Invoke();
                        dayNight?.SetMorning(DayNight3D.Source.Caught);
                        Mana3D.Current?.RestoreFull();
                    },
                    message, reason);
                return;
            }
            StartCoroutine(Blackout(
                () =>
                {
                    MovePlayer(wakePoint != null ? wakePoint : playerSpawn);
                    OnCarriedLost?.Invoke();
                    dayNight?.SetMorning(DayNight3D.Source.Caught);
                    Mana3D.Current?.RestoreFull(); // Утро дома
                    foreach (var m in monsters)
                    {
                        if (m.gameObject.activeSelf) m.AI.GiveUpChase();
                    }
                },
                message));
        }

        private System.Collections.IEnumerator Blackout(System.Action atDark, System.Func<string> message)
        {
            Busy = true;
            player?.SetInputEnabled(false);
            for (float t = 0f; t < fadeTime; t += Time.unscaledDeltaTime)
            {
                fade = t / fadeTime;
                yield return null;
            }
            fade = 1f;
            atDark?.Invoke();
            DayNight3D.Current?.SnapLight(); // Проснулась — уже светло (или темно), без 8 с перехода
            fadeText = message?.Invoke();
            for (float t = 0f; t < holdTime; t += Time.unscaledDeltaTime) yield return null;
            fadeText = null;
            for (float t = 0f; t < fadeTime; t += Time.unscaledDeltaTime)
            {
                fade = 1f - t / fadeTime;
                yield return null;
            }
            fade = 0f;
            player?.SetInputEnabled(true);
            Busy = false;
        }

        private void MovePlayer(Transform point)
        {
            if (player == null || point == null) return;
            var capsule = player.GetComponent<CapsuleCollider>();
            player.TeleportTo(point.position + Vector3.up * (capsule != null ? capsule.height * 0.5f : 1f));
        }

        private float fade;
        private string fadeText;
        private Texture2D black;
        private GUIStyle fadeStyle;

        private void OnGUI()
        {
            if (fade <= 0f) return;
            if (black == null)
            {
                black = new Texture2D(1, 1);
                black.SetPixel(0, 0, Color.black);
                black.Apply();
                fadeStyle = new GUIStyle(GUI.skin.label) { alignment = TextAnchor.MiddleCenter, fontSize = Mathf.RoundToInt(Screen.height / 24f) };
                fadeStyle.normal.textColor = new Color(0.9f, 0.88f, 0.8f);
            }
            GUI.color = new Color(1f, 1f, 1f, fade);
            GUI.DrawTexture(new Rect(0f, 0f, Screen.width, Screen.height), black);
            if (!string.IsNullOrEmpty(fadeText)) GUI.Label(new Rect(0f, 0f, Screen.width, Screen.height), fadeText, fadeStyle);
            GUI.color = Color.white;
        }
    }
}
