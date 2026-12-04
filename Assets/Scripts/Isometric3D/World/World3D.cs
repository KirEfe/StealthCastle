using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Сцена мира (дом или зона леса), собранная руками. Дом с участком — безопасное место, за калиткой — зоны.
    /// Применяет к героине профиль баланса, ставит её в точку старта, ведёт сон и единственный проигрыш —
    /// «морок забирает» (мана кончилась в тумане, 02 §11): затемнение, героиня просыпается дома, несённое потеряно.
    /// 2026-11-30: стражи, монстры по расписанию и «поимка» удалены вместе со стелс-стражем (Р12)
    /// </summary>
    public class World3D : MonoBehaviour
    {
        [SerializeField] private Transform playerSpawn;
        [Tooltip("Где героиня просыпается после проигрыша, если дом — эта же сцена (W4)")]
        [SerializeField] private Transform wakePoint;
        [SerializeField] private float fadeTime = 0.8f;
        [SerializeField] private float holdTime = 1.6f;
        [Header("Проигрыш → дом (S4)")]
        [Tooltip("Сцена, куда героиня возвращается после «морок забирает». Пусто или эта же сцена — просыпается здесь, у wakePoint")]
        [SerializeField] private string homeScene = "Isometric3D_Home";
        [Tooltip("Метка в сцене дома, у которой героиня просыпается (объект с таким именем)")]
        [SerializeField] private string homeWakeSpawn = "WakePoint";

        public static World3D Current { get; private set; }
        public Transform PlayerSpawn => playerSpawn;
        /// <summary>Участок дома этой сцены (FogProfile3D.homePlots): есть ли, вся ли сцена, центр и радиус круга</summary>
        public bool HasHomePlot => plotState != PlotState.None;
        public bool HomePlotWholeScene => plotState == PlotState.Whole;
        public Vector3 HomePlotCenter => plotCenter;
        public float HomePlotRadius => plotRadius;
        private enum PlotState { None, Whole, Circle }
        private PlotState plotState;
        private Vector3 plotCenter;
        private float plotRadius;
        /// <summary>Сцена дома и метка пробуждения (проигрыш, F7 «Домой»)</summary>
        public string HomeScene => homeScene;
        public string HomeWakeSpawn => homeWakeSpawn;
        /// <summary>И3: только вошла в сцену — мороки её не замечают (профиль баланса, arrivalGrace)</summary>
        public bool InArrivalGrace => Time.time - arrivedAt < Core.BalanceProfile3D.Active.arrivalGrace;
        private float arrivedAt;
        /// <summary>Идёт затемнение (сон, проигрыш): управление выключено, мороки героиню не замечают</summary>
        public bool Busy { get; private set; }

        /// <summary>Проигрыш вылазки: несённое теряется. Подписчик — ресурсы (W5)</summary>
        public static event System.Action OnCarriedLost;

        private Player.PlayerController3D player;

        private void Awake()
        {
            Current = this;
            arrivedAt = Time.time;
            ResolveHomePlot();
            if (GetComponent<FogField3D>() == null) gameObject.AddComponent<FogField3D>(); // Клочья тумана (M1b), только в игре
            // Свеча, огненная искра и алтари (2026-11-26) — только в игре, сцены не пересобираем
            if (GetComponent<Candle3D>() == null) gameObject.AddComponent<Candle3D>();
            if (GetComponent<FireSpell3D>() == null) gameObject.AddComponent<FireSpell3D>();
            if (GetComponent<EarthGift3D>() == null) gameObject.AddComponent<EarthGift3D>(); // Дар Земля (К9)
            if (GetComponent<Gifts3D>() == null) gameObject.AddComponent<Gifts3D>();         // Активный дар, Q и колесо (К11)
            if (GetComponent<SliceHud3D>() == null) gameObject.AddComponent<SliceHud3D>(); // Временный вывод среза (строка задания, реплики)
            if (GetComponent<UI.Hud3D>() == null) gameObject.AddComponent<UI.Hud3D>();       // HUD на префабах: подсказка, медальон, карточка страницы
            if (GetComponent<InteractGlint3D>() == null) gameObject.AddComponent<InteractGlint3D>(); // Подсветка предмета с подсказкой
            SliceProfile3D.Bind(gameObject.scene); // Срез: говорящие и Хранители на метках по именам из профиля
            Bundle3D.SpawnIfHere(gameObject.scene); // Узелок с добычей, если лежит в этой сцене (К13)
            foreach (var marker in FindObjectsByType<LevelMarker3D>(FindObjectsSortMode.None))
                if (marker.kind == LevelMarker3D.Kind.Altar && marker.GetComponent<Altar3D>() == null) marker.gameObject.AddComponent<Altar3D>();
            player = FindFirstObjectByType<Player.PlayerController3D>();
            // Одна сессия телеметрии на запуск игры: события всех сцен попадают в один файл (S1)
            var session = GameSession3D.Instance;
            if (!session.TelemetryStarted || !Core.Telemetry3D.InSession)
            {
                Core.Telemetry3D.BeginSession(System.Environment.TickCount, player);
                Core.Telemetry3D.Event("world_start").Int("day", session.Day).Bool("night", session.IsNight).Send();
                session.TelemetryStarted = true;
            }
            Core.Telemetry3D.Event("scene_enter").Str("scene", gameObject.scene.name).Send();
            // Т3: профиль баланса — героине (скорости, шум), иначе она ходила бы на значениях префаба
            Core.BalanceProfile3D.Active.ApplyToPlayer(player);
        }

        // В Start: Rigidbody героини готов только после её Awake
        private void Start()
        {
            // Пришла через калитку — к её метке; иначе — обычная точка старта сцены
            var spawnName = GameSession3D.Instance.TakePendingSpawn();
            if (string.IsNullOrEmpty(spawnName)) spawnName = Prologue3D.NewGameSpawn(gameObject.scene.name); // Новая игра — у калитки двора (К21)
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
        }

        private void OnDestroy()
        {
            if (Current == this) Current = null;
        }

        /// <summary>«Дома»: внутри участка (круг по ограде) или вся сцена — участок. Читают мана, туман, свеча, мороки, светлячок</summary>
        public bool IsSafe(Vector3 position)
        {
            switch (plotState)
            {
                case PlotState.Whole: return true;
                case PlotState.Circle:
                    float dx = position.x - plotCenter.x, dz = position.z - plotCenter.z;
                    return dx * dx + dz * dz <= plotRadius * plotRadius;
                default: return false;
            }
        }

        private void ResolveHomePlot()
        {
            plotState = PlotState.None;
            var plot = FogProfile3D.Default.PlotFor(gameObject.scene.name);
            if (plot == null) return;
            if (plot.wholeScene) { plotState = PlotState.Whole; return; }
            Transform center = null;
            foreach (var root in gameObject.scene.GetRootGameObjects())
            {
                center = FindDeep(root.transform, plot.centerObject);
                if (center != null) break;
            }
            if (center == null)
            {
                Debug.LogError($"[World3D] Участок дома: в сцене {gameObject.scene.name} нет объекта «{plot.centerObject}» (FogProfile3D.homePlots) — участка нет");
                return;
            }
            plotCenter = center.position;
            plotRadius = plot.radius;
            plotState = PlotState.Circle;
        }

        private static Transform FindDeep(Transform t, string name)
        {
            if (t.name == name) return t;
            for (int i = 0; i < t.childCount; i++)
            {
                var found = FindDeep(t.GetChild(i), name);
                if (found != null) return found;
            }
            return null;
        }

        private Vector3 PlayerPosition => player != null ? player.transform.position : new Vector3(0f, 0f, -1000f);



        // --- Сон и проигрыш (W4) -----------------------------------------------------------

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
                () => DialogueSet3D.Text(wasNight ? "fade.sleep.morning" : "fade.sleep.night", dayNight.Day)));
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
            // Строки затемнения — через перевод строки; третья (про узелок) — только если сумка не была пуста (03 §5)
            bool carried = GameSession3D.Instance.Bag.Total > 0;
            System.Func<string> message = () =>
            {
                var lines = DialogueSet3D.Text("fade.morok_takes", dayNight != null ? dayNight.Day : 1).Split('\n');
                return string.Join("\n", lines, 0, carried ? lines.Length : Mathf.Min(lines.Length, 2));
            };
            // Узелок (К13): несённое ложится на ближайшее проходимое место там, где забрал морок; старый пропадает
            var at = PlayerPosition;
            if (UnityEngine.AI.NavMesh.SamplePosition(at, out var hit, SliceProfile3D.Default.bundleSnapRadius, UnityEngine.AI.NavMesh.AllAreas)) at = hit.position;
            GameSession3D.Instance.DropBundle(gameObject.scene.name, at, GameSession3D.Instance.Bag.ToCounts(Resources3D.Count));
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
                        dayNight?.SetMorning(DayNight3D.Source.Lost);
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
                    dayNight?.SetMorning(DayNight3D.Source.Lost);
                    Mana3D.Current?.RestoreFull(); // Утро дома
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

        /// <summary>
        /// Перенести героиню в точку в затемнении (кружение Лешего): темнеет → перенос, поворот как у точки, камера на месте →
        /// пауза → светлеет → atLight. Часы и свет суток не трогаем
        /// </summary>
        public void FadeMove(Transform point, float fadeSeconds, float holdSeconds, System.Action atLight)
        {
            if (Busy || point == null) return;
            StartCoroutine(FadeMoveRoutine(point, fadeSeconds, holdSeconds, atLight));
        }

        private System.Collections.IEnumerator FadeMoveRoutine(Transform point, float fadeSeconds, float holdSeconds, System.Action atLight)
        {
            Busy = true;
            player?.SetInputEnabled(false);
            for (float t = 0f; t < fadeSeconds; t += Time.unscaledDeltaTime)
            {
                fade = t / fadeSeconds;
                yield return null;
            }
            fade = 1f;
            MovePlayer(point);
            if (player != null) player.transform.rotation = Quaternion.Euler(0f, point.eulerAngles.y, 0f);
            yield return null; // Тело встало на новое место — камера следом
            FindFirstObjectByType<Core.CameraSystem3D>()?.SnapToTarget();
            for (float t = 0f; t < holdSeconds; t += Time.unscaledDeltaTime) yield return null;
            for (float t = 0f; t < fadeSeconds; t += Time.unscaledDeltaTime)
            {
                fade = 1f - t / fadeSeconds;
                yield return null;
            }
            fade = 0f;
            player?.SetInputEnabled(true);
            Busy = false;
            atLight?.Invoke();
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
