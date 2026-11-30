using StealthCastle.Isometric3D.Core;
using UnityEngine;
using UnityEngine.InputSystem;

namespace StealthCastle.Isometric3D.Testing
{
    /// <summary>
    /// Отладочная панель для плейтестов (редактор и development-сборки). F1 — показать/скрыть.
    /// Горячие клавиши работают и при скрытой панели: F2 — режим бога, F3 — пропустить уровень,
    /// F4 — перезапустить уровень, F5 — +100 добычи, F6 — сетка проходимости уровня, F7 — домой без смерти,
    /// F8 — окно баланса (ползунки профиля, живое применение, сохранение в ассет).
    /// </summary>
    public class DebugPanel3D : MonoBehaviour
    {
        private const int LootStep = 100;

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
            if (keyboard.f2Key.wasPressedThisFrame) ToggleGodMode();
            if (!InWorld)
            {
                // Старый забег по замку (полигоны Hub/Game): уровни, добыча, сетка кусков
                if (keyboard.f3Key.wasPressedThisFrame) SkipLevel();
                if (keyboard.f4Key.wasPressedThisFrame) RestartLevel();
                if (keyboard.f5Key.wasPressedThisFrame) AddLoot();
                if (keyboard.f6Key.wasPressedThisFrame) ToggleWalkability();
            }
            if (keyboard.f7Key.wasPressedThisFrame)
            {
                if (InWorld) GoHomeWorld();
                else GoHome();
            }
            if (keyboard.f8Key.wasPressedThisFrame) balanceVisible = !balanceVisible;
            if (keyboard.f9Key.wasPressedThisFrame) ToggleDayNight();
            if (keyboard.f10Key.wasPressedThisFrame) CycleClockSpeed();
            FlushBalanceChange();
            DrawWalkability();
        }

        /// <summary>Текущая игра: дом и зоны леса (World3D). Иначе — старые сцены замка, полигоны</summary>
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

        /// <summary>Отладка M1a: дух леса спасён — общая сила тумана слабеет (сбросить — «Сбросить сохранение мира»)</summary>
        public void SaveSpirit()
        {
            var session = World.GameSession3D.Instance;
            session.SaveSpirit();
            Report($"Духов спасено: {session.SpiritsSaved}, туман ×{World.Fog3D.Global:0.00}");
        }

        /// <summary>Строка тумана: общая × ночь × место = сила у героини, расход маны</summary>
        private static string FogText()
        {
            var player = FindFirstObjectByType<Player.PlayerController3D>();
            if (player == null) return "";
            var at = player.transform.position;
            var session = World.GameSession3D.Instance;
            return $"Туман: {World.Fog3D.Global:0.00} × {World.Fog3D.PhaseFactor:0.#} × {World.Fog3D.LocalFactor(at):0.00} " +
                   $"= {World.Fog3D.StrengthAt(at):0.00}\n−{World.Fog3D.ManaDrainAt(at):0.00} маны/с, духов спасено {session.SpiritsSaved}";
        }

        /// <summary>F7 в лесу: домой к кровати без потерь (несённое, время и мана не меняются)</summary>
        public void GoHomeWorld()
        {
            var world = World.World3D.Current;
            var session = World.GameSession3D.Instance;
            if (world == null) return;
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

        public void ToggleGodMode()
        {
            DebugFlags3D.GodMode = !DebugFlags3D.GodMode;
            Report(DebugFlags3D.GodMode ? "Режим бога ВКЛ" : "Режим бога ВЫКЛ");
        }

        public void SkipLevel()
        {
            var manager = Manager;
            if (manager == null || manager.CurrentState != GameManager3D.GameState.Playing)
            {
                Report("Пропуск: только во время уровня");
                return;
            }
            manager.CompleteLevel();
            Report($"Уровень {manager.CurrentLevel} пропущен");
        }

        public void RestartLevel()
        {
            var manager = Manager;
            bool inLevel = manager != null && FindFirstObjectByType<World.LevelGenerator3D>() != null &&
                           manager.CurrentState != GameManager3D.GameState.Hub && manager.CurrentState != GameManager3D.GameState.Loading;
            if (!inLevel)
            {
                Report("Перезапуск: только в забеге");
                return;
            }
            manager.RestartLevel();
            Report($"Уровень {manager.CurrentLevel} перезапущен (новая раскладка)");
        }

        /// <summary>Конец забега без поимки: вся добыча в тайник, отчёт в хабе помечен как отладочный</summary>
        public void GoHome()
        {
            var manager = Manager;
            if (manager == null || manager.Run == null || !manager.CanReturnToHub)
            {
                Report("Домой: только в забеге из логова");
                return;
            }
            Report($"Домой с уровня {manager.CurrentLevel}");
            manager.EndRun(escaped: true);
        }

        public void AddLoot()
        {
            var manager = Manager;
            if (manager == null) return;
            manager.AddDebugLoot(LootStep);
            var hub = FindFirstObjectByType<Hub.HubController3D>();
            if (hub != null) hub.RefreshStatus();
            Report(manager.Run != null ? $"+{LootStep} добычи при себе" : $"+{LootStep} добычи в тайник");
        }

        // --- Сетка проходимости ------------------------------------------------------------

        private World.WalkabilityCheck3D.Report walkability;
        private Mesh walkabilityMesh;
        private int walkabilityLevel;

        public World.WalkabilityCheck3D.Report Walkability => walkability;

        public void ToggleWalkability()
        {
            if (walkability != null)
            {
                walkability = null;
                Report("Сетка проходимости скрыта");
                return;
            }
            RebuildWalkability();
        }

        private void RebuildWalkability()
        {
            var player = FindFirstObjectByType<Player.PlayerController3D>();
            var pieces = new System.Collections.Generic.List<World.LevelPiece3D>();
            foreach (var piece in FindObjectsByType<World.LevelPiece3D>(FindObjectsSortMode.None))
                if (piece.gameObject.activeInHierarchy) pieces.Add(piece);
            if (player == null || pieces.Count == 0)
            {
                Report("Проходимость: здесь нет уровня");
                return;
            }
            var exits = new System.Collections.Generic.List<Vector3>();
            foreach (var exit in FindObjectsByType<World.LevelExit3D>(FindObjectsSortMode.None))
                exits.Add(exit.transform.position);

            walkability = World.WalkabilityCheck3D.AnalyzeLevel(player.transform.position, pieces, exits,
                World.WalkabilityGrid3D.Settings.Default);
            walkabilityLevel = Manager != null ? Manager.CurrentLevel : 0;
            if (walkability.grid == null)
            {
                Report("Проходимость: " + string.Join("; ", walkability.issues));
                walkability = null;
                return;
            }
            walkabilityMesh = walkability.grid.BuildOverlayMesh(walkability.Paths, walkabilityMesh);
            Report("Проходимость: " + WalkabilitySummary());
        }

        private string WalkabilitySummary()
        {
            if (walkability.links.Count == 0) return "выходы не найдены";
            var parts = new System.Collections.Generic.List<string>();
            foreach (var link in walkability.links)
            {
                string status = link.status switch
                {
                    World.WalkabilityCheck3D.Status.Ok => "OK",
                    World.WalkabilityCheck3D.Status.Narrow => "УЗКО",
                    World.WalkabilityCheck3D.Status.NoPath => "НЕТ ПУТИ",
                    _ => "ЗАВАЛЕНО",
                };
                parts.Add($"{link.from}->{link.to} {status}");
            }
            return string.Join(", ", parts);
        }

        private void DrawWalkability()
        {
            if (walkability == null || walkabilityMesh == null) return;
            // Новый уровень — сетка устарела
            if (Manager != null && Manager.CurrentLevel != walkabilityLevel)
            {
                RebuildWalkability();
                if (walkability == null) return;
            }
            var material = World.WalkabilityGrid3D.OverlayMaterial;
            material.SetInt("_ZTest", (int)UnityEngine.Rendering.CompareFunction.LessEqual);
            Graphics.DrawMesh(walkabilityMesh, Matrix4x4.identity, material, 0);
        }

        private void OnDestroy()
        {
            if (walkabilityMesh != null) Destroy(walkabilityMesh);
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
                string hint = DebugFlags3D.GodMode ? "F1: отладка   |   РЕЖИМ БОГА" : "F1: отладка";
                if (World.TestRun3D.Active) hint += "   |   ТЕСТОВЫЙ ЗАБЕГ";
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
                string run = manager.Run != null ? $"добыча {manager.Run.CarriedLoot}" : "не в забеге";
                GUILayout.Label($"Состояние: {manager.CurrentState}\nУровень: {manager.CurrentLevel}   ({run})\n" +
                                $"Тайник: {Meta.MetaProgress3D.Current.loot}", labelStyle);
            }
            GUILayout.Space(6f);

            bool god = GUILayout.Toggle(DebugFlags3D.GodMode, "  Режим бога  [F2]");
            if (god != DebugFlags3D.GodMode) ToggleGodMode();
            if (inWorld)
            {
                if (GUILayout.Button("Домой без потерь  [F7]")) GoHomeWorld();
                if (GUILayout.Button("Спасти духа (+1, туман слабее)")) SaveSpirit();
                using (new GUILayout.HorizontalScope())
                {
                    if (GUILayout.Button("Анчутки рядом")) SpawnAnchutki();
                    if (GUILayout.Button("Развеять мороков")) DispelMoroki();
                }
            }
            else
            {
                if (GUILayout.Button("Пропустить уровень  [F3]")) SkipLevel();
                if (GUILayout.Button("Перезапустить уровень  [F4]")) RestartLevel();
                if (GUILayout.Button($"+{LootStep} добычи  [F5]")) AddLoot();
                if (GUILayout.Button("Домой без смерти  [F7]")) GoHome();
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
            if (!inWorld)
            {
                bool grid = GUILayout.Toggle(walkability != null, "  Сетка проходимости  [F6]");
                if (grid != (walkability != null)) ToggleWalkability();
                if (walkability != null) GUILayout.Label(WalkabilitySummary(), labelStyle);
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

            GUILayout.Label("<b>Стражи</b>", labelStyle);
            bool overrideGuards = GUILayout.Toggle(b.overrideGuards, "  Профиль заменяет Guard.prefab");
            if (overrideGuards != b.overrideGuards) { b.overrideGuards = overrideGuards; changed = true; }
            changed |= Slider("Дальность зрения, м", ref b.visionRange, 2f, 20f);
            changed |= Slider("Угол обзора, °", ref b.fovDegrees, 10f, 120f, "0");
            changed |= Slider("Скорость патруля", ref b.patrolSpeed, 0.5f, 5f);
            changed |= Slider("Скорость погони", ref b.chaseSpeed, 1f, 10f);
            changed |= Slider("Скорость поворота, °/с", ref b.turnSpeed, 60f, 600f, "0");
            changed |= Slider("Ожидание на точке, с", ref b.waitAtWaypoint, 0f, 6f);
            changed |= Slider("Взгляд назад, с", ref b.lookBackDuration, 0f, 3f);
            changed |= Slider("Теряет из виду через, с", ref b.loseSightTime, 0.5f, 6f);
            changed |= Slider("Поиск, с", ref b.searchDuration, 0f, 10f);
            changed |= Slider("Видит движущийся предмет с, м", ref b.crawlDetectDistance, 0f, 5f);

            GUILayout.Space(4f);
            GUILayout.Label("<b>Зрение по высоте</b> (глаза духа → грудь и голова героини)", labelStyle);
            changed |= Slider("Глаза духа, м", ref b.spiritEyeHeight, 1f, 3f);
            changed |= Slider("Глаза стража, м", ref b.guardEyeHeight, 1f, 2.5f);
            changed |= Slider("Видит выше/ниже до, м", ref b.visionVerticalRange, 0.5f, 6f);
            changed |= Slider("Стоя: грудь, доля роста", ref b.silhouetteChest, 0.2f, 1f);
            changed |= Slider("Стоя: голова, доля роста", ref b.silhouetteHead, 0.2f, 1f);
            changed |= Slider("Крадучись: низ, доля", ref b.crouchLow, 0.1f, 1f);
            changed |= Slider("Крадучись: верх, доля", ref b.crouchHigh, 0.1f, 1f);
            changed |= Slider("Форма: низ, доля", ref b.formLow, 0.1f, 1f);
            changed |= Slider("Форма: верх, доля", ref b.formHigh, 0.1f, 1f);

            GUILayout.Space(4f);
            GUILayout.Label("<b>Подозрение</b> (шкала 0–1: порог — проверка, 1 — погоня)", labelStyle);
            changed |= Slider("До полной вблизи, с", ref b.suspicionNear, 0.1f, 3f);
            changed |= Slider("До полной на краю дальности, с", ref b.suspicionFar, 0.3f, 8f);
            changed |= Slider("Край конуса, доля скорости", ref b.suspicionEdge, 0.1f, 1f);
            changed |= Slider("До полной от ползущей формы, с", ref b.suspicionForm, 0.2f, 5f);
            changed |= Slider("Порог проверки", ref b.suspicionCheck, 0.05f, 0.9f);
            changed |= Slider("Реакция перед проверкой, с", ref b.suspicionReaction, 0f, 2f);
            changed |= Slider("Насторожённый: быстрее, ×", ref b.suspicionAlerted, 1f, 3f);
            changed |= Slider("Держится без героини, с", ref b.suspicionDecayDelay, 0f, 5f);
            changed |= Slider("Спад в секунду", ref b.suspicionDecay, 0.02f, 1f);

            GUILayout.Space(4f);
            GUILayout.Label("<b>Темп</b> (скорости и шум разом)", labelStyle);
            using (new GUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Стелс")) { b.ApplyTempo(true); changed = true; }
                if (!InWorld && GUILayout.Button("Аркада (старый)")) { b.ApplyTempo(false); changed = true; }
            }

            GUILayout.Space(4f);
            GUILayout.Label("<b>Игрок</b> (база, снаряжение — сверху)", labelStyle);
            changed |= Slider("Скорость шага", ref b.walkSpeed, 1f, 10f);
            changed |= Slider("Скорость бега", ref b.runSpeed, 2f, 14f);
            changed |= Slider("Медленный шаг (Ctrl)", ref b.slowSpeed, 0.5f, 5f);
            changed |= Slider("Скорость в форме", ref b.crawlSpeed, 0.3f, 4f);
            changed |= Slider("Время формы, с", ref b.breath, 1f, 20f);
            changed |= Slider("Радиус выбора предмета, м", ref b.scanRadius, 0.5f, 5f);
            changed |= Slider("Откат: база, с", ref b.formCooldownBase, 0f, 10f);
            changed |= Slider("Откат: + за секунду формы", ref b.formCooldownPerSecond, 0f, 3f);
            changed |= Slider("Откат: штраф за таймер, с", ref b.forcedRevealPenalty, 0f, 6f);
            changed |= Slider("Дрожь до конца формы, с", ref b.shakeWarning, 0f, 4f);

            GUILayout.Space(4f);
            GUILayout.Label("<b>Шум</b> (кольцо задело стража — он слышит)", labelStyle);
            changed |= Slider("Медленный шаг, м", ref b.noiseSlow, 0f, 3f);
            changed |= Slider("Шаг, м", ref b.noiseWalk, 0f, 6f);
            changed |= Slider("Бег (тревога), м", ref b.noiseRun, 0f, 12f);
            changed |= Slider("Осмотр точки от, с", ref b.noiseCheckMin, 0f, 10f);
            changed |= Slider("Осмотр точки до, с", ref b.noiseCheckMax, 0f, 12f);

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
            GUILayout.Label("<b>Мана и светлячок</b>", labelStyle);
            changed |= Slider("Запас маны", ref b.manaMax, 10f, 300f, "0");
            // Светлячок больше не тратит ману (2026-11-26) — ползунок fireflyDrain убран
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

        /// <summary>Правки баланса посреди забега — в телеметрию одним снимком, через секунду после последнего движения ползунка</summary>
        private void FlushBalanceChange()
        {
            if (balanceChangedAt < 0f || Time.unscaledTime - balanceChangedAt < 1f) return;
            balanceChangedAt = -1f;
            Telemetry3D.Event("balance_change").Raw("balance", BalanceProfile3D.Active.ToJson()).Send();
        }

        private static string TelemetryText()
        {
            if (!Telemetry3D.InRun) return "<b>Телеметрия</b>: не в забеге";
            var s = Telemetry3D.Current;
            string level = Telemetry3D.InLevel
                ? $"тихо {s.slow:0} с  шаг {s.walk:0} с  бег {s.run:0} с  стоит {s.idle:0} с\nв форме {s.formStill:0}+{s.formMove:0} с  форм {s.forms}  проверок {s.checks}  погонь {s.chases}  услышали {s.noiseHeard}"
                : InWorld ? "" : "между уровнями";
            return $"<b>Телеметрия</b>: событий {Telemetry3D.EventCount}\n{level}";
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
