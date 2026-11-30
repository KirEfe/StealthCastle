using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace StealthCastle.Isometric3D.Mechanics
{
    /// <summary>
    /// Унифицированная система маскировки для 3D изометрической версии.
    /// Объединяет лучшее из DisguiseSystem (2D) и IsoDisguiseSystem (изометрия).
    /// </summary>
    public class DisguiseSystem3D : MonoBehaviour
    {
        public enum DisguisePhase
        {
            Idle,
            Scanning,
            Disguised
        }

        [Header("Timing Settings")]
        [SerializeField] private float disguiseDuration = 6f; // Время маскировки

        [Header("Cooldown (GDD 4.1)")]
        [SerializeField] private float cooldownBase = 2f;          // Откат после любой формы
        [SerializeField] private float cooldownPerSecond = 1f;     // + за каждую секунду в форме: ранний выход — короткий откат
        [SerializeField] private float forcedRevealPenalty = 2f;   // + если форму сорвал таймер
        [SerializeField] private float shakeWarning = 1.5f;        // Форма дрожит последние N секунд
        [SerializeField] private bool allowCrawling = true; // GDD: медленное движение в маскировке разрешено
        [SerializeField] private float scanRadius = 2f; // Радиус сканирования предметов

        [Header("Selection Settings")]
        [SerializeField] private float selectionDuration = 5f; // Время выбора предмета
        [SerializeField] private float scanInterval = 0.5f; // Интервал сканирования

        [Header("Layer Settings")]
        [SerializeField] private string disguisedLayerName = "DisguisedPlayer";

        [Header("Debug")]
        [SerializeField] private bool drawScanRadius = true;

        private DisguisePhase phase = DisguisePhase.Idle;
        private float phaseTimer;
        private int originalPlayerLayer;
        private int disguisedPlayerLayer;
        private bool layerSwitched;

        private Player.PlayerController3D playerController;
        private Player.PlayerDisguiseVisual3D disguiseVisual;
        private Core.InputSystem3D inputSystem;

        private readonly List<DisguisableProp3D> candidates = new List<DisguisableProp3D>();
        private int selectedIndex = -1;
        private DisguisableProp3D activeProp;

        private float scanTimer;
        private float formStartTime;
        private float cooldownTimer;
        private float cooldownTotal;
        private string denial = "";
        private float denialTime = -10f;
        private bool formInClosetChase; // Форма взята в кладовой во время погони — откат её не касался

        /// <summary>Замаскирован ли игрок</summary>
        public bool IsDisguised => phase == DisguisePhase.Disguised;

        /// <summary>Движется ли игрок (для обнаружения ползущего врагом)</summary>
        public bool IsMoving => playerController != null && playerController.IsMoving;

        /// <summary>Может ли быть обнаружен</summary>
        public bool CanBeDetected() => !IsDisguised;

        /// <summary>Оставшееся время маскировки</summary>
        public float RemainingTime => Mathf.Max(0f, phaseTimer);

        /// <summary>Полное время маскировки</summary>
        public float TotalTime => disguiseDuration;

        /// <summary>Радиус поиска предметов для маскировки</summary>
        public float ScanRadius => scanRadius;

        /// <summary>Сколько секунд ещё нельзя превратиться (0 — можно)</summary>
        public float CooldownRemaining => Mathf.Max(0f, cooldownTimer);
        public float CooldownTotal => cooldownTotal;
        /// <summary>Последний отказ в превращении (для HUD): текст и время</summary>
        public string Denial => denial;
        public bool DenialVisible => Time.time - denialTime < 1.5f;

        public void SetCooldown(float baseSeconds, float perSecond, float timeoutPenalty, float shakeSeconds)
        {
            cooldownBase = baseSeconds;
            cooldownPerSecond = perSecond;
            forcedRevealPenalty = timeoutPenalty;
            shakeWarning = shakeSeconds;
        }

        private void Awake()
        {
            playerController = GetComponent<Player.PlayerController3D>();
            disguiseVisual = GetComponent<Player.PlayerDisguiseVisual3D>();
            inputSystem = FindObjectOfType<Core.InputSystem3D>();

            // Кэшируем слои
            originalPlayerLayer = gameObject.layer;
            disguisedPlayerLayer = LayerMask.NameToLayer(disguisedLayerName);

            if (disguisedPlayerLayer == -1)
            {
                Debug.LogError($"[DisguiseSystem3D] Layer '{disguisedLayerName}' not found! Create it in Project Settings -> Tags & Layers.");
            }
        }

        private void OnEnable()
        {
            if (inputSystem != null)
            {
                inputSystem.SetInputEnabled(true);
            }
        }

        private void OnDisable()
        {
            if (inputSystem != null)
            {
                inputSystem.SetInputEnabled(false);
            }
        }

        private void Update()
        {
            if (cooldownTimer > 0f) cooldownTimer -= Time.deltaTime;
            switch (phase)
            {
                case DisguisePhase.Idle:
                    TryBeginScanning();
                    break;

                case DisguisePhase.Scanning:
                    UpdateScanning();
                    break;

                case DisguisePhase.Disguised:
                    UpdateDisguised();
                    break;
            }
        }

        /// <summary>
        /// Попытка начать сканирование
        /// </summary>
        private void TryBeginScanning()
        {
            if (inputSystem == null || !inputSystem.InteractPressed) return;
            // E у кровати, сундука, доски — это их действие, не маскировка (баг плейтеста W7)
            if (World.WorldInteractable3D.AnyNear) return;

            // Одна кнопка: нажал и отпустил — превращение в ближайший предмет (кандидаты отсортированы по дистанции).
            // Держишь — можно выбрать другой стрелками, превращение при отпускании
            if (!CanTransform(out string reason))
            {
                Deny(reason);
                return;
            }
            scanTimer = 0f;
            RefreshCandidates();
            if (candidates.Count > 0) BeginSelection();
            else Deny("nothing_near");
        }

        private void TryConfirmSelected()
        {
            if (selectedIndex < 0 || selectedIndex >= candidates.Count)
            {
                CancelToIdle();
                return;
            }
            if (CanTransform(out string reason)) ConfirmDisguise(candidates[selectedIndex]);
            else
            {
                CancelToIdle();
                Deny(reason);
            }
        }

        /// <summary>Кандидат под курсором: сначала луч по коллайдерам, при промахе — ближайший к курсору на экране (до 60 px при 720p)</summary>
        private int CandidateUnderMouse(Vector2 screenPoint)
        {
            var cam = Camera.main;
            if (cam == null) return -1;

            var hits = Physics.RaycastAll(cam.ScreenPointToRay(screenPoint), 200f, ~0, QueryTriggerInteraction.Ignore);
            System.Array.Sort(hits, (a, b) => a.distance.CompareTo(b.distance));
            foreach (var hit in hits)
            {
                var prop = hit.collider.GetComponentInParent<DisguisableProp3D>();
                int index = prop != null ? candidates.IndexOf(prop) : -1;
                if (index >= 0) return index;
            }

            float limit = 60f * Screen.height / 720f;
            float bestSqr = limit * limit;
            int best = -1;
            for (int i = 0; i < candidates.Count; i++)
            {
                if (candidates[i] == null) continue;
                var screen = cam.WorldToScreenPoint(candidates[i].transform.position + Vector3.up * 0.5f);
                if (screen.z < 0f) continue;
                float sqr = ((Vector2)screen - screenPoint).sqrMagnitude;
                if (sqr < bestSqr)
                {
                    bestSqr = sqr;
                    best = i;
                }
            }
            return best;
        }

        /// <summary>Идёт выбор предмета (E зажата)</summary>
        public bool IsSelecting => phase == DisguisePhase.Scanning;

        /// <summary>
        /// Правила ГДД: в погоне превратиться можно только в кладовой, и откат там не действует;
        /// вне погони — только когда прошёл откат
        /// </summary>
        public bool CanTransform(out string reason)
        {
            bool chasing = Enemies.EnemyAI3D.AnyChasing;
            bool inCloset = InCloset();
            reason = "";
            if (chasing && !inCloset) { reason = "chase"; return false; }
            if (chasing) return true;
            if (cooldownTimer > 0f) { reason = "cooldown"; return false; }
            return true;
        }

        private bool InCloset()
        {
            foreach (var closet in FindObjectsByType<World.Closet3D>(FindObjectsSortMode.None))
                if (closet.Contains(transform.position)) return true;
            return false;
        }

        private void Deny(string reason)
        {
            denial = reason switch
            {
                "chase" => "Погоня: форма только в кладовой",
                "cooldown" => $"Откат: ещё {CooldownRemaining:0.0} с",
                _ => "Рядом нет предметов",
            };
            denialTime = Time.time;
            Core.Telemetry3D.Event("form_denied").Str("reason", reason).Num("cooldown", CooldownRemaining).At(transform.position).Send();
        }

        /// <summary>
        /// Начало выбора предмета
        /// </summary>
        private void BeginSelection()
        {
            if (candidates.Count == 0) return;

            phase = DisguisePhase.Scanning;
            phaseTimer = selectionDuration;
            selectedIndex = 0;
            UpdateHighlights();

            Debug.Log($"[DisguiseSystem3D] Scanning: {candidates.Count} props found. Release Interact to disguise.");
        }

        /// <summary>
        /// Обновление фазы сканирования
        /// </summary>
        private void UpdateScanning()
        {
            // Мышь (как в 2D-версии): курсор над подсвеченным предметом выбирает его, левый клик — превращение.
            // Выбор меняется только когда мышь двигается — Q / Tab продолжают работать
            var mouse = Mouse.current;
            if (mouse != null)
            {
                if (mouse.delta.ReadValue().sqrMagnitude > 0.01f)
                {
                    int hovered = CandidateUnderMouse(mouse.position.ReadValue());
                    if (hovered >= 0 && hovered != selectedIndex)
                    {
                        selectedIndex = hovered;
                        UpdateHighlights();
                    }
                }
                if (mouse.leftButton.wasPressedThisFrame)
                {
                    TryConfirmSelected();
                    return;
                }
            }

            // Отпускание Interact - маскировка в выбранный предмет
            if (inputSystem != null && inputSystem.InteractReleased)
            {
                TryConfirmSelected();
                return;
            }

            // Обновляем кандидатов
            scanTimer += Time.deltaTime;
            if (scanTimer >= scanInterval)
            {
                scanTimer = 0f;
                RefreshCandidates();

                if (candidates.Count == 0)
                {
                    CancelToIdle();
                    return;
                }
            }

            // Навигация по кандидатам
            if (inputSystem != null)
            {
                if (inputSystem.PreviousPressed)
                {
                    selectedIndex = (selectedIndex - 1 + candidates.Count) % candidates.Count;
                    UpdateHighlights();
                }
                else if (inputSystem.NextPressed)
                {
                    selectedIndex = (selectedIndex + 1) % candidates.Count;
                    UpdateHighlights();
                }
            }

            // Таймаут выбора
            phaseTimer -= Time.deltaTime;
            if (phaseTimer <= 0f)
            {
                CancelToIdle();
            }
        }

        /// <summary>
        /// Обновление фазы маскировки
        /// </summary>
        private void UpdateDisguised()
        {
            phaseTimer -= Time.deltaTime;
            if (phaseTimer <= 0f)
            {
                RemoveDisguise("Disguise time expired.", "timeout");
                return;
            }

            // Последние секунды форма дрожит — предупреждение до принудительного раскрытия
            if (disguiseVisual != null)
                disguiseVisual.SetShake(shakeWarning > 0f ? Mathf.Clamp01(1f - phaseTimer / shakeWarning) : 0f);

            // Снятие маскировки по нажатию
            if (inputSystem != null && inputSystem.InteractPressed)
            {
                RemoveDisguise("Disguise removed manually.", "manual");
            }

            // Снятие маскировки при движении — только если ползание выключено
            if (!allowCrawling && IsMoving)
            {
                RemoveDisguise("Disguise broken by movement.", "moved");
            }
        }

        /// <summary>
        /// Подтверждение маскировки
        /// </summary>
        private void ConfirmDisguise(DisguisableProp3D prop)
        {
            if (prop == null) return;

            activeProp = prop;

            // Сначала снимаем подсветку: иначе визуал скопирует материал подсветки вместо материала пропа
            ClearHighlights();

            // Применяем визуал маскировки
            if (disguiseVisual != null)
            {
                disguiseVisual.ApplyDisguise(prop);
            }

            // Занятие пропа
            prop.SetOccupied(true);

            candidates.Clear();
            selectedIndex = -1;

            phase = DisguisePhase.Disguised;
            phaseTimer = disguiseDuration;
            formStartTime = Time.time;
            formInClosetChase = Enemies.EnemyAI3D.AnyChasing && InCloset();
            Core.Telemetry3D.CountForm();
            Core.Telemetry3D.Event("form_start").Str("prop", FormName(prop)).Bool("chase", formInClosetChase)
                .At(transform.position).Send();

            // Переключаем физический слой
            if (disguisedPlayerLayer != -1)
            {
                gameObject.layer = disguisedPlayerLayer;
                layerSwitched = true;
            }

            Debug.Log($"[DisguiseSystem3D] Disguised as: {prop.name}. Enemies won't detect (if stationary).");
        }

        /// <summary>
        /// Снятие маскировки
        /// </summary>
        /// <summary>Имя формы для телеметрии: проп часто висит на дочернем «Mesh», а смысл несёт родитель (Crate, Barrel)</summary>
        private static string FormName(DisguisableProp3D prop)
        {
            var t = prop.transform;
            while (t.parent != null && (t.name == "Mesh" || t.name == "Model")) t = t.parent;
            return t.name.Replace("(Clone)", "");
        }

        /// <param name="end">Код причины для телеметрии: timeout, manual, moved, forced, input_off</param>
        public void RemoveDisguise(string reason, string end = "other")
        {
            Debug.Log($"[DisguiseSystem3D] {reason}");
            bool wasDisguised = phase == DisguisePhase.Disguised;
            if (wasDisguised)
            {
                // Откат: база + время в форме (ранний выход — короткий откат) + штраф, если сорвал таймер
                float used = Time.time - formStartTime;
                cooldownTotal = cooldownBase + cooldownPerSecond * used + (end == "timeout" ? forcedRevealPenalty : 0f);
                cooldownTimer = cooldownTotal;
                Core.Telemetry3D.Event("form_end")
                    .Str("end", end)
                    .Str("prop", activeProp != null ? FormName(activeProp) : "")
                    .Num("duration", used)
                    .Num("cooldown", cooldownTotal)
                    .Bool("chase", formInClosetChase)
                    .At(transform.position)
                    .Send();
            }

            // Возвращаем физический слой
            if (layerSwitched && originalPlayerLayer != -1)
            {
                gameObject.layer = originalPlayerLayer;
            }
            layerSwitched = false;

            // Очищаем визуал; сорванная таймером форма лопается — комичное раскрытие (ГДД 4.1)
            if (disguiseVisual != null)
            {
                disguiseVisual.SetShake(0f);
                disguiseVisual.ClearDisguise();
                if (wasDisguised && end == "timeout") disguiseVisual.PlayRevealPop();
            }

            // Освобождаем проп
            if (activeProp != null)
            {
                activeProp.SetOccupied(false);
                activeProp = null;
            }

            phase = DisguisePhase.Idle;
            phaseTimer = 0f;
        }

        /// <summary>
        /// Обновление подсветки кандидатов
        /// </summary>
        private void UpdateHighlights()
        {
            foreach (var prop in candidates)
            {
                if (prop != null)
                {
                    bool isSelected = candidates.IndexOf(prop) == selectedIndex;
                    prop.SetHighlighted(true, isSelected);
                }
            }
        }

        /// <summary>
        /// Очистка подсветки
        /// </summary>
        private void ClearHighlights()
        {
            foreach (var prop in candidates)
            {
                if (prop != null)
                {
                    prop.SetHighlighted(false, false);
                }
            }
        }

        /// <summary>
        /// Отмена и возвращение в состояние покоя
        /// </summary>
        private void CancelToIdle()
        {
            ClearHighlights();
            candidates.Clear();
            selectedIndex = -1;
            phase = DisguisePhase.Idle;
            phaseTimer = 0f;
            scanTimer = 0f;
        }

        /// <summary>
        /// Обновление списка кандидатов
        /// </summary>
        private void RefreshCandidates()
        {
            candidates.Clear();

            var origin = transform.position;
            var props = FindObjectsByType<DisguisableProp3D>(FindObjectsSortMode.None);

            foreach (var prop in props)
            {
                if (prop.gameObject == gameObject) continue;
                if (prop.IsOccupied()) continue;

                var collider = prop.GetComponent<Collider>();
                float distance;
                if (collider != null)
                {
                    var closestPoint = collider.ClosestPoint(origin);
                    distance = Vector3.Distance(origin, closestPoint);
                }
                else
                {
                    distance = Vector3.Distance(origin, prop.transform.position);
                }

                if (distance <= scanRadius)
                {
                    candidates.Add(prop);
                }
            }

            // Сортировка по расстоянию
            candidates.Sort((a, b) =>
            {
                float distA = Vector3.Distance(origin, a.transform.position);
                float distB = Vector3.Distance(origin, b.transform.position);
                return distA.CompareTo(distB);
            });

            // Обновляем выбранный индекс
            if (selectedIndex >= candidates.Count)
            {
                selectedIndex = candidates.Count - 1;
            }
        }

        /// <summary>
        /// Установка времени маскировки
        /// </summary>
        public void SetDisguiseDuration(float duration)
        {
            disguiseDuration = duration;
        }

        /// <summary>
        /// Установка радиуса сканирования
        /// </summary>
        public void SetScanRadius(float radius)
        {
            scanRadius = radius;
        }

        /// <summary>
        /// Принудительное снятие маскировки
        /// </summary>
        public void ForceRemoveDisguise()
        {
            if (IsDisguised)
            {
                RemoveDisguise("Forced disguise removal.", "forced");
            }
        }

        /// <summary>
        /// Отладочная визуализация
        /// </summary>
        private void OnDrawGizmosSelected()
        {
            if (!drawScanRadius) return;

            // Радиус сканирования
            Gizmos.color = new Color(1f, 0.92f, 0.016f, 0.35f);
            Gizmos.DrawWireSphere(transform.position, scanRadius);

            // Текущий выбранный предмет
            if (selectedIndex >= 0 && selectedIndex < candidates.Count && candidates[selectedIndex] != null)
            {
                Gizmos.color = Color.green;
                Gizmos.DrawWireSphere(candidates[selectedIndex].transform.position, 0.5f);
            }
        }
    }
}