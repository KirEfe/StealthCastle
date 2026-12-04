using StealthCastle.Isometric3D.Core;
using UnityEngine;
using UnityEngine.InputSystem;

namespace StealthCastle.Isometric3D.Testing
{
    /// <summary>
    /// Отладочная панель для плейтестов (редактор и development-сборки). F1 — показать/скрыть.
    /// Горячие клавиши работают и при скрытой панели: F7 — домой без потерь, F8 — окно баланса (ползунки профиля,
    /// живое применение, сохранение в ассет), F9 — день/ночь, F10 — скорость часов.
    /// 2026-11-30: режим бога (F2) и роглайт (F3–F6: уровни, добыча, сетка кусков) удалены вместе со стражем и забегом.
    /// </summary>
    public class DebugPanel3D : MonoBehaviour
    {
        private bool visible;
        private string lastAction = "";
        private float lastActionTime;
        private GUIStyle boxStyle;
        private GUIStyle labelStyle;

        private GameManager3D Manager => GameManager3D.Instance;

        private void Update()
        {
            var keyboard = Keyboard.current;
            if (keyboard == null) return;
            if (keyboard.f1Key.wasPressedThisFrame) visible = !visible;
            if (keyboard.f7Key.wasPressedThisFrame) GoHomeWorld();
            if (keyboard.f8Key.wasPressedThisFrame) balanceVisible = !balanceVisible;
            if (keyboard.f9Key.wasPressedThisFrame) ToggleDayNight();
            if (keyboard.f10Key.wasPressedThisFrame) CycleClockSpeed();
            FlushBalanceChange();
        }

        /// <summary>Сцена мира: дом или зона леса (World3D)</summary>
        private static bool InWorld => World.World3D.Current != null;

        // --- Действия (публичные — их же дёргают автотесты) --------------------------------

        /// <summary>Тест боя: стая анчутков в 9 м перед героиней (вверх по экрану)</summary>
        public void SpawnAnchutki()
        {
            var player = FindFirstObjectByType<Player.PlayerController3D>();
            var cam = Camera.main;
            if (player == null || cam == null) return;
            var forward = cam.transform.forward;
            forward.y = 0f;
            forward = forward.sqrMagnitude > 0.001f ? forward.normalized : Vector3.forward;
            var nest = new GameObject("AnchutkaFlock (F1)");
            nest.transform.position = player.transform.position + forward * 9f;
            nest.AddComponent<World.AnchutkaFlock3D>();
            Report("Анчутки рядом — ЛКМ искрой");
        }

        public void DispelMoroki()
        {
            foreach (var flock in new System.Collections.Generic.List<World.AnchutkaFlock3D>(World.AnchutkaFlock3D.All)) flock.DispelAll("debug");
            Report("Мороки развеяны");
        }

        /// <summary>Выполнить текущий шаг первого начатого задания (или начать первое): проверка заданий без предметов в сцене</summary>
        public void AdvanceQuest()
        {
            var session = World.GameSession3D.Instance;
            foreach (var quest in World.QuestDef3D.All)
            {
                if (!quest.Started(session)) { session.SetFlag(quest.startFlag); Report($"Начато задание: {quest.name}"); return; }
                var step = quest.CurrentStep(session);
                if (step == null) continue;
                if (!string.IsNullOrEmpty(step.doneFlag)) session.SetFlag(step.doneFlag);
                else session.AddCounter(step.counter);
                Report("Задание: " + (World.QuestDef3D.CurrentLine(session) ?? "все выполнены"));
                return;
            }
            Report("Заданий нет или все выполнены");
        }

        /// <summary>К27: пропустить пролог — флаги шагов, дар Огонь, свечи Рябины, мана полная; калитка открыта</summary>
        public void SkipPrologue()
        {
            Report(World.Prologue3D.Skip() ? "Пролог пропущен: Огонь, свечи Рябины, калитка открыта" : "Пролог уже пройден");
        }

        /// <summary>Отладка M1a: Хранитель спасён — общая сила тумана слабеет (сбросить — «Сбросить сохранение мира»)</summary>
        public void SaveKeeper()
        {
            var session = World.GameSession3D.Instance;
            session.SaveKeeper();
            Report($"Хранителей спасено: {session.KeepersSaved}, туман ×{World.Fog3D.Global:0.00}");
        }

        /// <summary>Строка тумана: общая × ночь × место = сила у героини, расход маны</summary>
        private static string FogText()
        {
            var player = FindFirstObjectByType<Player.PlayerController3D>();
            if (player == null) return "";
            var at = player.transform.position;
            var session = World.GameSession3D.Instance;
            return $"Туман: {World.Fog3D.Global:0.00} × {World.Fog3D.PhaseFactor:0.#} × {World.Fog3D.LocalFactor(at):0.00} " +
                   $"= {World.Fog3D.StrengthAt(at):0.00}\n−{World.Fog3D.ManaDrainAt(at):0.00} маны/с, Хранителей спасено {session.KeepersSaved}";
        }

        /// <summary>F7 в лесу: домой к кровати без потерь (несённое, время и мана не меняются)</summary>
        public void GoHomeWorld()
        {
            var world = World.World3D.Current;
            var session = World.GameSession3D.Instance;
            if (world == null) { Report("Домой: здесь нет мира"); return; }
            if (string.IsNullOrEmpty(world.HomeScene) || world.HomeScene == world.gameObject.scene.name)
            {
                Report("Домой: уже дома");
                return;
            }
            if (world.Busy || session.Traveling) return;
            Report("Домой без потерь");
            session.Travel(world.HomeScene, world.HomeWakeSpawn, "debug");
        }


        /// <summary>Вид ночи: Лунная ↔ Тёмная (NightLook3D)</summary>
        public void CycleNightLook()
        {
            World.NightLook3D.CyclePreset();
            Report("Ночь: " + World.NightLook3D.PresetName);
        }

        private void Report(string text)
        {
            lastAction = text;
            lastActionTime = Time.unscaledTime;
            Debug.Log($"[DebugPanel3D] {text}");
        }

        // --- Отрисовка -------------------------------------------------------------------

        private void OnGUI()
        {
            // Масштаб под высоту экрана (вёрстка в пикселях при 720p)
            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            EnsureStyles();

            bool flash = Time.unscaledTime - lastActionTime < 2.5f && lastAction != "";
            if (!visible)
            {
                string hint = "F1: отладка";
                GUI.Label(new Rect(12f, 690f, 400f, 24f), flash ? $"{hint}   |   {lastAction}" : hint, labelStyle);
                if (balanceVisible) DrawBalance(Screen.width / scale); // Окно баланса живёт и без панели F1
                return;
            }

            var manager = Manager;
            bool inWorld = InWorld;
            GUILayout.BeginArea(new Rect(12f, 160f, 280f, 548f), boxStyle);
            GUILayout.Label("<b>ОТЛАДКА</b>  (F1 — скрыть)", labelStyle);
            if (inWorld)
            {
                GUILayout.Label($"Сцена: {World.World3D.Current.gameObject.scene.name}", labelStyle);
                GUILayout.Label(FogText(), labelStyle);
            }
            else if (manager != null)
            {
                GUILayout.Label($"Состояние: {manager.CurrentState} (в сцене нет World3D)", labelStyle);
            }
            GUILayout.Space(6f);

            if (inWorld)
            {
                if (GUILayout.Button("Домой без потерь  [F7]")) GoHomeWorld();
                if (GUILayout.Button("Спасти Хранителя (+1, туман слабее)")) SaveKeeper();
                if (GUILayout.Button("Задание: следующий шаг")) AdvanceQuest();
                var end = FindFirstObjectByType<World.SliceEnd3D>();
                if (end != null && GUILayout.Button("На порог Бора (конец среза, К28)")) ToThreshold(end);
                string done = World.SliceProfile3D.Default.sliceEnd.doneFlag;
                if (World.GameSession3D.Instance.HasFlag(done) && GUILayout.Button("Сбросить «срез пройден»"))
                {
                    World.GameSession3D.Instance.SetFlag(done, false);
                    Report("Конец среза снова покажется на пороге");
                }
                if (World.SliceProfile3D.PrologueRunning(World.GameSession3D.Instance) && GUILayout.Button("Пропустить пролог (Огонь, свечи)")) SkipPrologue();
                using (new GUILayout.HorizontalScope())
                {
                    if (GUILayout.Button("Анчутки рядом")) SpawnAnchutki();
                    if (GUILayout.Button("Развеять мороков")) DispelMoroki();
                }
            }
            if (GUILayout.Button(balanceVisible ? "Скрыть баланс  [F8]" : "Баланс  [F8]")) balanceVisible = !balanceVisible;
            var dayNight = World.DayNight3D.Current;
            if (dayNight != null)
            {
                if (GUILayout.Button(dayNight.IsNight ? "Сделать день  [F9]" : "Сделать ночь  [F9]")) ToggleDayNight();
                if (GUILayout.Button($"Скорость часов ×{dayNight.ClockSpeed:0}  [F10]")) CycleClockSpeed();
                if (GUILayout.Button($"Ночь: {World.NightLook3D.PresetName}  (сменить)")) CycleNightLook();
                bool showsMana = GUILayout.Toggle(World.NightLook3D.FireflyShowsMana, "  Светлячок показывает ману");
                if (showsMana != World.NightLook3D.FireflyShowsMana)
                {
                    World.NightLook3D.SetFireflyShowsMana(showsMana);
                    Report(showsMana ? "Светлячок тускнеет при нехватке маны" : "Светлячок не показывает ману");
                }
                if (GUILayout.Button("Сбросить сохранение мира")) World.GameSession3D.Instance.ResetWorld();
            }

            GUILayout.Space(6f);
            GUILayout.Label(TelemetryText(), labelStyle);

            GUILayout.Space(6f);
            if (flash) GUILayout.Label($"<color=#FFD24A>{lastAction}</color>", labelStyle);
            GUILayout.EndArea();

            DrawCamera();
            if (balanceVisible) DrawBalance(Screen.width / scale);
        }

        // --- Камера ------------------------------------------------------------------------

        /// <summary>
        /// Текущий вид камеры и подстройка для отладки. Не запоминается: камера фиксирована, вид — из сцены (Т1)
        /// </summary>
        private void DrawCamera()
        {
            var cam = Camera.main != null ? Camera.main.GetComponent<CameraSystem3D>() : null;
            if (cam == null) return;
            GUILayout.BeginArea(new Rect(300f, 160f, 250f, 206f), boxStyle);
            GUILayout.Label("<b>КАМЕРА</b>", labelStyle);
            GUILayout.Label($"Наклон {cam.Pitch:0}°   Дистанция {cam.Zoom:0.0} м", labelStyle);
            GUILayout.Label("<color=#9AA>только для отладки, не запоминается</color>", labelStyle);
            using (new GUILayout.HorizontalScope())
            {
                GUILayout.Label("Наклон", labelStyle, GUILayout.Width(70f));
                if (GUILayout.Button("−2°")) cam.SetPitch(cam.Pitch - 2f);
                if (GUILayout.Button("+2°")) cam.SetPitch(cam.Pitch + 2f);
            }
            using (new GUILayout.HorizontalScope())
            {
                GUILayout.Label("Дистанция", labelStyle, GUILayout.Width(70f));
                if (GUILayout.Button("−1 м")) cam.SetZoom(cam.Zoom - 1f);
                if (GUILayout.Button("+1 м")) cam.SetZoom(cam.Zoom + 1f);
            }
            if (GUILayout.Button($"Вернуть вид сцены ({cam.ScenePitch:0}°, {cam.SceneZoom:0} м)"))
            {
                cam.ResetCamera();
                Report("Камера: вид сцены");
            }
            GUILayout.EndArea();
        }

        // --- Баланс ----------------------------------------------------------------------

        private bool balanceVisible;
        private Vector2 balanceScroll;
        private float balanceChangedAt = -1f; // Время последней правки — событие в телеметрию уходит, когда ползунки отпустили

        private void DrawBalance(float screenWidth)
        {
            var b = BalanceProfile3D.Active;
            GUILayout.BeginArea(new Rect(screenWidth - 292f, 12f, 280f, 696f), boxStyle);
            GUILayout.Label("<b>БАЛАНС</b>  (вживую, F8 — скрыть)", labelStyle);
            balanceScroll = GUILayout.BeginScrollView(balanceScroll);
            bool changed = false;

            GUILayout.Label("<b>Игрок</b>", labelStyle);
            changed |= Slider("Скорость шага", ref b.walkSpeed, 1f, 10f);
            changed |= Slider("Скорость бега", ref b.runSpeed, 2f, 14f);
            changed |= Slider("Крадучись (Ctrl)", ref b.slowSpeed, 0.5f, 5f);

            GUILayout.Space(4f);
            GUILayout.Label("<b>Шум</b> (радиус кольца шума)", labelStyle);
            changed |= Slider("Крадучись, м", ref b.noiseSlow, 0f, 3f);
            changed |= Slider("Шаг, м", ref b.noiseWalk, 0f, 6f);
            changed |= Slider("Бег, м", ref b.noiseRun, 0f, 12f);

            GUILayout.Space(4f);
            GUILayout.Label("<b>Сутки</b> (смена с начала фазы — F9)", labelStyle);
            changed |= Slider("День, с", ref b.dayLength, 30f, 900f, "0");
            changed |= Slider("Ночь, с", ref b.nightLength, 30f, 900f, "0");
            changed |= Slider("Смена света, с", ref b.duskTransition, 0.5f, 30f);
            changed |= Slider("Предупреждение, с", ref b.duskWarning, 0f, 120f, "0");

            GUILayout.Space(4f);
            GUILayout.Label("<b>Переходы</b>", labelStyle);
            changed |= Slider("Незаметна после входа, с", ref b.arrivalGrace, 0f, 10f);
            GUILayout.Space(4f);
            GUILayout.Label("<b>Мана</b>", labelStyle);
            changed |= Slider("Запас маны", ref b.manaMax, 10f, 300f, "0");
            changed |= Slider("Дома, +маны/с", ref b.manaRegenHome, 0f, 100f, "0");
            changed |= Slider("Днём вне дома, +маны/с", ref b.manaRegenDay, 0f, 10f);
            changed |= Slider("Лунник, +маны", ref b.moonflowerMana, 0f, 60f, "0");
            GUILayout.EndScrollView();

            if (changed)
            {
                Manager?.ReapplyBalance();
                balanceChangedAt = Time.unscaledTime;
            }

            GUILayout.Space(4f);
            using (new GUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Сброс")) ResetBalance();
#if UNITY_EDITOR
                if (GUILayout.Button("Сохранить в профиль")) SaveBalance();
#endif
            }
            GUILayout.EndArea();
        }

        private bool Slider(string label, ref float value, float min, float max, string format = "0.0#")
        {
            GUILayout.Label($"{label}: <b>{value.ToString(format)}</b>", labelStyle);
            float next = GUILayout.HorizontalSlider(value, min, max);
            // Шаг 0.05 — значения читаемые, а лишние события от дрожания мыши не плодятся
            next = Mathf.Round(next * 20f) / 20f;
            if (Mathf.Approximately(next, value)) return false;
            value = next;
            return true;
        }

        public void ToggleDayNight()
        {
            var dayNight = World.DayNight3D.Current;
            if (dayNight == null) { Report("День/ночь: в этой сцене нет смены суток"); return; }
            dayNight.Toggle(World.DayNight3D.Source.Debug);
            Report(dayNight.IsNight ? $"Ночь {dayNight.Day}" : $"День {dayNight.Day}");
        }

        /// <summary>Героиню — на порог Бора: сценка конца среза запускается сама (мост не нужен)</summary>
        public void ToThreshold(World.SliceEnd3D end)
        {
            var player = FindFirstObjectByType<Player.PlayerController3D>();
            if (player == null || end == null) return;
            player.TeleportTo(end.transform.position + Vector3.up);
            Report("Героиня на пороге Бора");
        }

        public void CycleClockSpeed()
        {
            var dayNight = World.DayNight3D.Current;
            if (dayNight == null) return;
            Report($"Часы идут ×{dayNight.CycleClockSpeed():0}");
        }

        public void ResetBalance()
        {
            BalanceProfile3D.ResetActive();
            Manager?.ReapplyBalance();
            balanceChangedAt = Time.unscaledTime;
            Report("Баланс сброшен к ассету профиля");
        }

#if UNITY_EDITOR
        public void SaveBalance() => Report(BalanceProfile3D.SaveActiveToAsset());
#endif

        /// <summary>Правки баланса посреди игры — в телеметрию одним снимком, через секунду после последнего движения ползунка</summary>
        private void FlushBalanceChange()
        {
            if (balanceChangedAt < 0f || Time.unscaledTime - balanceChangedAt < 1f) return;
            balanceChangedAt = -1f;
            Telemetry3D.Event("balance_change").Raw("balance", BalanceProfile3D.Active.ToJson()).Send();
        }

        private static string TelemetryText()
        {
            if (!Telemetry3D.InSession) return "<b>Телеметрия</b>: сессия не начата";
            return $"<b>Телеметрия</b>: событий {Telemetry3D.EventCount}";
        }

        private void EnsureStyles()
        {
            if (boxStyle != null) return;
            var background = new Texture2D(1, 1);
            background.SetPixel(0, 0, new Color(0f, 0f, 0f, 0.8f));
            background.Apply();
            boxStyle = new GUIStyle(GUI.skin.box) { padding = new RectOffset(10, 10, 8, 8) };
            boxStyle.normal.background = background;
            labelStyle = new GUIStyle(GUI.skin.label) { richText = true, fontSize = 13 };
            labelStyle.normal.textColor = Color.white;
        }
    }
}
