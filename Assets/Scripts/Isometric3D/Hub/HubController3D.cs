using System.Collections.Generic;
using System.Text;
using StealthCastle.Isometric3D.Core;
using StealthCastle.Isometric3D.Meta;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.SceneManagement;

namespace StealthCastle.Isometric3D.Hub
{
    /// <summary>
    /// Логово воров между забегами. Игрок ходит по комнате; у станции — подсказка, E открывает её окно:
    /// стол с картой (в замок), верстак (артефакт на забег), скупщик (улучшения за добычу), полка трофеев (статистика).
    /// После забега первым делом показывается его итог.
    /// </summary>
    public class HubController3D : MonoBehaviour
    {
        [Header("Base player stats (preview of the loadout)")]

        [Header("Fallback")]
        [SerializeField] private string gameScene = "Isometric3D_Game"; // Если в сцене нет GameManager3D

        private const string DefaultFooter = "W/S — выбор     E — подтвердить     Esc — назад";
        private const float MessageTime = 2.5f;

        private Player.PlayerController3D player;
        private HubUI3D ui;
        private HubStation3D[] stations;
        private HubStation3D openStation;
        private RunReport3D openReport;
        private int cursor;
        private float messageTimer;

        private MetaProgress3D Progress => MetaProgress3D.Current;
        private MetaConfig3D Config => MetaConfig3D.Load();
        private bool WindowOpen => openStation != null || openReport != null;

        private void Start()
        {
            player = FindFirstObjectByType<Player.PlayerController3D>();
            stations = FindObjectsByType<HubStation3D>(FindObjectsSortMode.None);
            ui = GetComponent<HubUI3D>();
            if (ui == null) ui = gameObject.AddComponent<HubUI3D>();
            ui.Build();
            RefreshStatus();

            if (Config == null)
            {
                Debug.LogWarning("[HubController3D] MetaConfig3D not found in Resources — run StealthCastle → 3D → Build Hub Scene");
            }

            // Итог только что закончившегося забега
            if (RunReport3D.Pending != null)
            {
                openReport = RunReport3D.Pending;
                RunReport3D.Pending = null;
                OpenWindow();
            }
        }

        private void Update()
        {
            if (messageTimer > 0f)
            {
                messageTimer -= Time.unscaledDeltaTime;
                if (messageTimer <= 0f) ui.SetMessage(null);
            }

            if (WindowOpen)
            {
                HandleWindowInput();
                return;
            }

            var gameManager = GameManager3D.Instance;
            if (gameManager != null && gameManager.CurrentState != GameManager3D.GameState.Hub)
            {
                ui.SetPrompt(null); // Уже уходим в замок
                return;
            }

            var nearby = FindNearbyStation();
            ui.SetPrompt(nearby != null ? $"[E]  {nearby.Prompt}" : null);
            if (nearby != null && ConfirmPressed())
            {
                openStation = nearby;
                cursor = InitialCursor(nearby);
                OpenWindow();
            }
        }

        private HubStation3D FindNearbyStation()
        {
            if (player == null) return null;
            HubStation3D best = null;
            float bestDistance = float.MaxValue;
            foreach (var station in stations)
            {
                if (station == null) continue;
                float distance = station.FlatSqrDistance(player.transform.position);
                if (distance <= station.Radius * station.Radius && distance < bestDistance)
                {
                    best = station;
                    bestDistance = distance;
                }
            }
            return best;
        }

        // --- Окно станции -------------------------------------------------------------

        private void OpenWindow()
        {
            player?.SetInputEnabled(false);
            ui.SetPrompt(null);
            Redraw();
        }

        private void CloseWindow()
        {
            openStation = null;
            openReport = null;
            ui.HideWindow();
            player?.SetInputEnabled(true);
            RefreshStatus();
        }

        private void HandleWindowInput()
        {
            int count = OptionCount();
            if (count > 0 && UpPressed()) { cursor = (cursor + count - 1) % count; Redraw(); }
            if (count > 0 && DownPressed()) { cursor = (cursor + 1) % count; Redraw(); }

            if (BackPressed()) CloseWindow();
            else if (ConfirmPressed()) Confirm();
        }

        private int OptionCount()
        {
            if (openReport != null || openStation == null || Config == null) return 0;
            return openStation.StationKind switch
            {
                HubStation3D.Kind.StartRun => 2,
                HubStation3D.Kind.Artifacts => Config.Artifacts.Count + 1, // + «без артефакта»
                HubStation3D.Kind.Upgrades => Config.Upgrades.Count,
                _ => 0,
            };
        }

        private int InitialCursor(HubStation3D station)
        {
            if (station.StationKind != HubStation3D.Kind.Artifacts || Config == null) return 0;
            var selected = Config.FindArtifact(Progress.selectedArtifact);
            for (int i = 0; i < Config.Artifacts.Count; i++)
            {
                if (Config.Artifacts[i] == selected) return i + 1;
            }
            return 0;
        }

        private void Redraw()
        {
            if (openReport != null)
            {
                ui.ShowWindow(openReport.Escaped ? "Дома (отладка)" : "Поймали!", null, -1, ReportText(openReport), "E — дальше");
                return;
            }

            switch (openStation.StationKind)
            {
                case HubStation3D.Kind.StartRun:
                    ui.ShowWindow(openStation.Title, new[] { "В замок", "Не сейчас" }, cursor, LoadoutText(), DefaultFooter);
                    break;
                case HubStation3D.Kind.Artifacts:
                    ui.ShowWindow(openStation.Title, ArtifactLines(), cursor, ArtifactDetails(), DefaultFooter);
                    break;
                case HubStation3D.Kind.Upgrades:
                    ui.ShowWindow(openStation.Title, UpgradeLines(), cursor, UpgradeDetails(), DefaultFooter);
                    break;
                default:
                    ui.ShowWindow(openStation.Title, null, -1, RecordsText(), "E / Esc — закрыть");
                    break;
            }
        }

        private void Confirm()
        {
            if (openReport != null || openStation == null || Config == null)
            {
                CloseWindow();
                return;
            }

            switch (openStation.StationKind)
            {
                case HubStation3D.Kind.StartRun:
                    if (cursor == 0) StartRun();
                    else CloseWindow();
                    return;
                case HubStation3D.Kind.Artifacts:
                    ConfirmArtifact(cursor == 0 ? null : Config.Artifacts[cursor - 1]);
                    break;
                case HubStation3D.Kind.Upgrades:
                    ConfirmUpgrade(Config.Upgrades[cursor]);
                    break;
                default:
                    CloseWindow();
                    return;
            }
            RefreshStatus();
            Redraw();
        }

        private void StartRun()
        {
            ui.HideWindow();
            openStation = null;
            var gameManager = GameManager3D.Instance;
            if (gameManager != null) gameManager.StartRunFromHub();
            else SceneManager.LoadScene(gameScene);
        }

        private void ConfirmArtifact(ArtifactData3D artifact)
        {
            if (artifact == null)
            {
                Progress.selectedArtifact = "";
                ShowMessage("Идём налегке: без артефакта");
            }
            else if (Progress.IsUnlocked(artifact))
            {
                Progress.selectedArtifact = artifact.name;
                ShowMessage($"{artifact.DisplayName}: выбран");
            }
            else if (Progress.loot >= artifact.UnlockCost)
            {
                Progress.loot -= artifact.UnlockCost;
                Progress.unlockedArtifacts.Add(artifact.name);
                Progress.selectedArtifact = artifact.name;
                ShowMessage($"{artifact.DisplayName}: открыт и выбран!");
            }
            else
            {
                ShowMessage($"Не хватает добычи: нужно {artifact.UnlockCost}");
                return;
            }
            MetaProgress3D.Save();
        }

        private void ConfirmUpgrade(MetaConfig3D.Upgrade upgrade)
        {
            int level = Progress.GetUpgradeLevel(upgrade.id);
            if (level >= upgrade.MaxLevel)
            {
                ShowMessage($"{upgrade.displayName}: уже максимум");
                return;
            }
            int cost = upgrade.costs[level];
            if (Progress.loot < cost)
            {
                ShowMessage($"Не хватает добычи: нужно {cost}");
                return;
            }
            Progress.loot -= cost;
            Progress.SetUpgradeLevel(upgrade.id, level + 1);
            MetaProgress3D.Save();
            ShowMessage($"{upgrade.displayName} {level + 1}/{upgrade.MaxLevel}: куплено");
        }

        private void ShowMessage(string text)
        {
            ui.SetMessage(text);
            messageTimer = MessageTime;
        }

        public void RefreshStatus()
        {
            var artifact = Config != null ? Config.FindArtifact(Progress.selectedArtifact) : null;
            ui.SetStatus(Progress.loot, artifact != null ? artifact.DisplayName : null);
        }

        // --- Тексты -------------------------------------------------------------------

        private List<string> ArtifactLines()
        {
            var lines = new List<string> { Progress.selectedArtifact == "" ? "Без артефакта  <color=#8FD18F>(выбран)</color>" : "Без артефакта" };
            foreach (var artifact in Config.Artifacts)
            {
                string state = artifact.name == Progress.selectedArtifact ? "  <color=#8FD18F>(выбран)</color>"
                    : Progress.IsUnlocked(artifact) ? ""
                    : $"  <color=#9A948C>[{artifact.UnlockCost} добычи]</color>";
                lines.Add(artifact.DisplayName + state);
            }
            return lines;
        }

        private string ArtifactDetails()
        {
            if (cursor == 0) return "Налегке: без бонусов и без платы.";
            var artifact = Config.Artifacts[cursor - 1];
            var text = new StringBuilder();
            text.AppendLine($"<b>{artifact.DisplayName}</b>");
            text.AppendLine(artifact.Description);
            text.AppendLine();
            text.Append(EffectsText(artifact));
            if (!Progress.IsUnlocked(artifact))
            {
                text.AppendLine();
                text.AppendLine($"Открыть: {artifact.UnlockCost} добычи (у тебя {Progress.loot})");
            }
            return text.ToString();
        }

        private static string EffectsText(ArtifactData3D artifact)
        {
            var text = new StringBuilder();
            if (artifact.DisguiseDurationBonus != 0f) text.AppendLine($"Время формы {artifact.DisguiseDurationBonus:+0.#;-0.#} с");
            if (artifact.ScanRadiusBonus != 0f) text.AppendLine($"Радиус выбора предмета {artifact.ScanRadiusBonus:+0.#;-0.#} м");
            if (artifact.MovementSpeedBonus != 0f) text.AppendLine($"Скорость шага {artifact.MovementSpeedBonus:+0.#;-0.#} м/с");
            if (artifact.GuardVisionBonus != 0f) text.AppendLine($"Зрение стражей {artifact.GuardVisionBonus * 100f:+0;-0}%");
            if (!Mathf.Approximately(artifact.WeightMultiplier, 1f)) text.AppendLine($"{TagName(artifact.AffectedTag)}: в {artifact.WeightMultiplier:0.#} раза чаще");
            return text.ToString();
        }

        private List<string> UpgradeLines()
        {
            var lines = new List<string>();
            foreach (var upgrade in Config.Upgrades)
            {
                int level = Progress.GetUpgradeLevel(upgrade.id);
                string price = level >= upgrade.MaxLevel ? "<color=#8FD18F>МАКС</color>" : $"<color=#9A948C>{upgrade.costs[level]} добычи</color>";
                lines.Add($"{upgrade.displayName}  {level}/{upgrade.MaxLevel}   {price}");
            }
            return lines;
        }

        private string UpgradeDetails()
        {
            if (Config.Upgrades.Count == 0) return "";
            var upgrade = Config.Upgrades[cursor];
            int level = Progress.GetUpgradeLevel(upgrade.id);
            return $"<b>{upgrade.displayName}</b>\n{upgrade.description}\n\nУровень {level}/{upgrade.MaxLevel}\n\n{LoadoutText()}";
        }

        /// <summary>Итоговое снаряжение на забег: базовые параметры + улучшения + артефакт</summary>
        private string LoadoutText()
        {
            var artifact = Config != null ? Config.FindArtifact(Progress.selectedArtifact) : null;
            var balance = Core.BalanceProfile3D.Active; // Те же базовые значения, что получит игрок в забеге
            var stats = Loadout3D.Compute(balance.breath, balance.scanRadius, balance.walkSpeed, artifact, Progress, Config);
            var text = new StringBuilder();
            text.AppendLine("<b>Снаряжение на вылазку</b>");
            text.AppendLine($"Артефакт: {(artifact != null ? artifact.DisplayName : "нет")}");
            text.AppendLine($"Время в форме: {stats.Breath:0.#} с");
            text.AppendLine($"Радиус выбора предмета: {stats.ScanRadius:0.#} м");
            text.AppendLine($"Скорость шага: {stats.WalkSpeed:0.#} м/с");
            if (artifact != null)
            {
                if (artifact.GuardVisionBonus != 0f) text.AppendLine($"Зрение стражей: {artifact.GuardVisionBonus * 100f:+0;-0}%");
                if (!Mathf.Approximately(artifact.WeightMultiplier, 1f)) text.AppendLine($"{TagName(artifact.AffectedTag)}: в {artifact.WeightMultiplier:0.#} раза чаще");
            }
            return text.ToString();
        }

        private static string TagName(World.PieceData3D.Tag tag) => tag switch
        {
            World.PieceData3D.Tag.Treasure => "Комнаты с сокровищами",
            World.PieceData3D.Tag.Combat => "Охраняемые залы",
            World.PieceData3D.Tag.Empty => "Пустые комнаты",
            _ => tag.ToString(),
        };

        private string RecordsText()
        {
            var p = Progress;
            return $"Вылазок: {p.runs}\n" +
                   $"Самый глубокий уровень: {p.deepestLevel}\n" +
                   $"Уровней пройдено: {p.levelsCleared}\n" +
                   $"Сундуков открыто: {p.chestsOpened}\n" +
                   $"Добычи принесено: {p.totalLootBanked}\n\n" +
                   $"Сейчас в тайнике: {p.loot}";
        }

        private string ReportText(RunReport3D report)
        {
            string how = report.Escaped
                ? $"Вылазка прервана на уровне {report.Level} (отладка)."
                : $"Стража поймала тебя на уровне {report.Level}.";
            return $"{how}\n" +
                   $"Уровней пройдено: {report.LevelsCleared}\n\n" +
                   $"Добычи принесено: {report.Kept}\n" +
                   $"Сундуков открыто: {report.Chests}\n\n" +
                   $"В тайнике: {Progress.loot}";
        }

        // --- Ввод ---------------------------------------------------------------------

        private static bool ConfirmPressed()
        {
            var k = Keyboard.current;
            var g = Gamepad.current;
            return (k != null && (k.eKey.wasPressedThisFrame || k.enterKey.wasPressedThisFrame || k.spaceKey.wasPressedThisFrame))
                || (g != null && g.buttonSouth.wasPressedThisFrame);
        }

        private static bool BackPressed()
        {
            var k = Keyboard.current;
            var g = Gamepad.current;
            return (k != null && (k.escapeKey.wasPressedThisFrame || k.qKey.wasPressedThisFrame || k.backspaceKey.wasPressedThisFrame))
                || (g != null && g.buttonEast.wasPressedThisFrame);
        }

        private static bool UpPressed()
        {
            var k = Keyboard.current;
            var g = Gamepad.current;
            return (k != null && (k.wKey.wasPressedThisFrame || k.upArrowKey.wasPressedThisFrame))
                || (g != null && g.dpad.up.wasPressedThisFrame);
        }

        private static bool DownPressed()
        {
            var k = Keyboard.current;
            var g = Gamepad.current;
            return (k != null && (k.sKey.wasPressedThisFrame || k.downArrowKey.wasPressedThisFrame))
                || (g != null && g.dpad.down.wasPressedThisFrame);
        }
    }
}
