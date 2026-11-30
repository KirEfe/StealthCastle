using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;

namespace StealthCastle.Isometric3D.Enemies
{
    /// <summary>
    /// ИИ врага для 3D изометрической версии.
    /// Поддерживает патрулирование, обнаружение, погоню и поиск.
    /// </summary>
    [RequireComponent(typeof(Rigidbody))]
    public class EnemyAI3D : MonoBehaviour
    {
        public enum EnemyState { Patrol, Investigate, Chase, Search }

        [Header("Patrol Settings")]
        [Tooltip("Маршрут патруля: отдельный объект с точками-детьми, точки ставятся руками в сцене")]
        [SerializeField] private World.PatrolRoute3D route;
        [SerializeField] private List<Vector3> waypoints = new List<Vector3>(); // Запасной вариант без маршрута (тестовые сцены)
        [SerializeField] private bool waypointsInParentSpace = false; // Точки в координатах родителя (куска уровня) — для префабов кусков
        [SerializeField] private float patrolSpeed = 2f;
        // Множитель шага (патруль и проверка) поверх профиля баланса — для существ медленнее человека (дух леса бредёт)
        [SerializeField] private float patrolSpeedScale = 1f;
        [SerializeField] private float waypointReachDistance = 0.3f;
        [SerializeField] private float waitAtWaypoint = 2f;

        [Header("Detection Settings")]
        [SerializeField] private float visionRange = 5f; // Радиус обнаружения
        [SerializeField, Range(10f, 120f)] private float fovDegrees = 45f; // Угол обзора
        [SerializeField] private float chaseSpeed = 4f;
        [SerializeField] private float crawlDetectDistance = 2f; // Дистанция обнаружения ползущего
        [SerializeField] private float loseSightTime = 2f; // Время потери из виду

        [Header("Search Settings")]
        [SerializeField] private float searchDuration = 4f;
        [SerializeField] private float noiseCheckMin = 5f; // Сколько осматривает точку шума (ГДД 4.6)
        [SerializeField] private float noiseCheckMax = 8f;

        [SerializeField] private float lookBackDuration = 1f; // Сколько смотрит назад после разворота на точке

        [Header("Suspicion (B3)")]
        // Одна шкала 0..1: растёт, пока героиня в конусе; порог — проверка, 1 — погоня. Значения — из профиля баланса
        [SerializeField] private float suspicionNear = 0.5f;      // До полной шкалы вблизи, в центре конуса, с
        [SerializeField] private float suspicionFar = 2.5f;       // То же на краю дальности, с
        [SerializeField] private float suspicionEdge = 0.5f;      // Скорость на краю конуса, доля от центра
        [SerializeField] private float suspicionForm = 1.5f;      // До полной от ползущей формы, с
        [SerializeField, Range(0.05f, 0.95f)] private float suspicionCheck = 0.25f;
        [SerializeField] private float suspicionReaction = 0.6f;  // Замирает и смотрит перед проверкой, с
        [SerializeField] private float suspicionAlerted = 1.5f;   // Насторожённый заполняет быстрее, ×
        [SerializeField] private float suspicionDecayDelay = 1.5f;
        [SerializeField] private float suspicionDecay = 0.15f;    // В секунду

        [Header("Turning")]
        [SerializeField] private float turnSpeed = 200f; // Поворот взгляда, град/с: разворот, осмотр, смена направления
        [SerializeField] private float chaseTurnSpeed = 400f; // В погоне резче, но без скачков

        [Header("Physics Settings")]
        [SerializeField] private LayerMask wallMask; // Слой стен
        [SerializeField] private LayerMask obstacleMask; // Слой препятствий

        [Header("Vision by height (T2)")]
        [Tooltip("Дух (глаза выше) или страж руин. Высоты глаз и силуэт героини — в профиле баланса (F8 → «Зрение по высоте»)")]
        [SerializeField] private bool isSpirit;

        [Header("References")]
        [SerializeField] private Transform playerTransform; // Трансформация игрока
        [SerializeField] private Transform visualTransform; // Визуальная модель врага

        private EnemyState state = EnemyState.Patrol;
        private Rigidbody rb;
        private int currentWaypoint = 0;
        private int routeDirection = 1; // Направление обхода для маршрута «туда-обратно»
        private bool patrolStarted;
        private float waitTimer;
        private float searchTimer;
        private float noSightTimer;
        private float lookBackTimer;
        private float searchSpinTimer;

        // Взгляд стража (угол по Y). Один на всё: проверка видимости, конус на полу и модель —
        // поворачивается плавно, поэтому игрок всегда видит, куда страж посмотрит дальше
        private float facingYaw;
        private float desiredYaw;

        private Vector3 investigatePoint;
        private Vector3 lastKnownPlayerPos;
        private Vector3 lastMoveDirection;
        private Vector2 lookDirection;

        private float chaseStartTime;

        private static readonly List<EnemyAI3D> Active = new List<EnemyAI3D>();

        /// <summary>Хоть один страж сейчас в погоне — превращение доступно только в кладовой</summary>
        public static bool AnyChasing
        {
            get
            {
                foreach (var enemy in Active) if (enemy.state == EnemyState.Chase) return true;
                return false;
            }
        }

        private void OnEnable() => Active.Add(this);
        private void OnDisable() => Active.Remove(this);

        private float suspicion;
        private float suspicionHold;   // Сколько ещё шкала держится без героини в конусе
        private float reactionTimer;   // Замер перед проверкой: игрок успевает понять, что его заметили
        private bool checkRaised;      // Событие порога проверки уже отправлено — сброс, когда шкала упала ниже половины порога

        /// <summary>Шкала подозрения 0..1</summary>
        public float Suspicion => suspicion;

        /// <summary>Порог проверки шкалы</summary>
        public float SuspicionCheck => suspicionCheck;

        /// <summary>Отчего шкала росла в последний раз — значок над стражем</summary>
        public Core.DetectionCause3D SuspicionCause { get; private set; } = Core.DetectionCause3D.SeenUndisguised;

        /// <summary>Почему страж поднял тревогу в последний раз — для экрана смерти и телеметрии</summary>
        public Core.DetectionCause3D LastDetectionCause { get; private set; } = Core.DetectionCause3D.Alert;

        private Mechanics.DisguiseSystem3D playerDisguise;
        private Player.PlayerController3D playerController;

        public System.Action OnPlayerCaught; // Событие поимки игрока

        /// <summary>Текущее состояние врага</summary>
        public EnemyState CurrentState => state;
        public World.PatrolRoute3D Route => route;

        /// <summary>
        /// Безопасная зона мира (участок у дома, W3): героиню там не видят, не слышат и не ловят, погоня бросается.
        /// Задаёт World3D; null — зоны нет (забег, лаборатория)
        /// </summary>
        public static System.Func<Vector3, bool> SafeZone;

        /// <summary>Поимку обрабатывает мир (W4: утро дома) вместо экрана «поймали»; null — как в забеге</summary>
        public static System.Action<EnemyAI3D> CatchHandler;

        private bool PlayerSafe => SafeZone != null && playerTransform != null && SafeZone(playerTransform.position);

        /// <summary>Целевой трансформ игрока</summary>
        public Transform PlayerTransform
        {
            get => playerTransform;
            set
            {
                playerTransform = value;
                if (playerTransform != null)
                {
                    playerDisguise = playerTransform.GetComponent<Mechanics.DisguiseSystem3D>();
                    playerController = playerTransform.GetComponent<Player.PlayerController3D>();
                }
            }
        }

        /// <summary>Направление взгляда</summary>
        public Vector2 LookDirection => lookDirection;

        /// <summary>Дальность зрения</summary>
        public float VisionRange => visionRange;

        /// <summary>Угол обзора</summary>
        public float FovDegrees => fovDegrees;

        /// <summary>Слой, перекрывающий обзор</summary>
        public LayerMask ObstacleMask => obstacleMask;

        // --- Зрение по высоте (T2): из глаз духа в точки тела героини, земля закрывает обзор --------

        private static int groundMask = -1;
        private static int GroundMask
        {
            get
            {
                if (groundMask == -1) groundMask = LayerMask.GetMask("Ground");
                return groundMask;
            }
        }

        /// <summary>Что закрывает обзор: стены (obstacleMask) и земля (Terrain, слой Ground) — холм прячет героиню</summary>
        public int VisionMask => obstacleMask | GroundMask;
        // Т5: высоты глаз и силуэт героини — из профиля баланса (правятся в F8 вживую)
        private static Core.BalanceProfile3D Vision => Core.BalanceProfile3D.Active;
        public bool IsSpirit => isSpirit;
        public float EyeHeight => isSpirit ? Vision.spiritEyeHeight : Vision.guardEyeHeight;
        public float VerticalRange => Vision.visionVerticalRange;
        /// <summary>Высота груди стоящей героини над ногами (для конуса): рост героини × доля груди</summary>
        public float StandingChestHeight => (playerCollider != null ? playerCollider.bounds.size.y : 1.8f) * Vision.silhouetteChest;

        private Collider bodyColliderCached;
        private Collider playerCollider;

        /// <summary>Земля под ногами духа</summary>
        public float FeetY
        {
            get
            {
                if (bodyColliderCached == null) bodyColliderCached = GetComponent<Collider>();
                return bodyColliderCached != null ? bodyColliderCached.bounds.min.y : transform.position.y - 0.9f;
            }
        }

        public Vector3 EyePosition
        {
            get
            {
                var p = transform.position;
                return new Vector3(p.x, FeetY + EyeHeight, p.z);
            }
        }

        /// <summary>
        /// Видна ли точка «стоящей героини» на земле в точке ground (для конуса): та же проверка, что CanSeePlayer,
        /// по высоте груди стоящей героини (1,8 м)
        /// </summary>
        public bool CanSeeStandingAt(Vector3 ground)
        {
            if (Mathf.Abs(ground.y - FeetY) > VerticalRange) return false;
            var chest = new Vector3(ground.x, ground.y + StandingChestHeight, ground.z);
            return !Physics.Linecast(EyePosition, chest, VisionMask, QueryTriggerInteraction.Ignore);
        }

        /// <summary>Высота земли под точкой (луч вниз по слою Ground); нет земли — уровень ног духа</summary>
        public float GroundYAt(Vector3 point)
        {
            float top = Mathf.Max(point.y, FeetY) + VerticalRange + 2f;
            var from = new Vector3(point.x, top, point.z);
            return Physics.Raycast(from, Vector3.down, out var hit, top - (FeetY - VerticalRange - 2f), GroundMask, QueryTriggerInteraction.Ignore)
                ? hit.point.y
                : FeetY;
        }

        /// <summary>
        /// Направление взгляда в мире. Одно и то же для проверки видимости и для конуса зрения,
        /// чтобы игрок видел ровно ту зону, в которой его замечают
        /// </summary>
        public Vector3 ViewForward => Quaternion.Euler(0f, facingYaw, 0f) * Vector3.forward;

        /// <summary>Угол направления в плане (по Y), градусы</summary>
        private static float YawOf(Vector3 direction) => Mathf.Atan2(direction.x, direction.z) * Mathf.Rad2Deg;

        private void Awake()
        {
            rb = GetComponent<Rigidbody>();

            // Настройка физики
            rb.useGravity = false;
            rb.constraints = RigidbodyConstraints.FreezeRotation; // Высоту задаёт земля (GroundFollow3D, L10)
            rb.linearDamping = 5f;
            // Плавное движение модели и конуса между шагами физики (50 Гц)
            rb.interpolation = RigidbodyInterpolation.Interpolate;

            // Начальное направление взгляда — куда повёрнута модель в куске уровня
            Vector3 initialForward = visualTransform != null ? visualTransform.forward : transform.forward;
            facingYaw = desiredYaw = YawOf(initialForward);
            lookDirection = new Vector2(ViewForward.x, ViewForward.z);

            // Поиск игрока
            if (playerTransform == null)
            {
                var playerObj = GameObject.FindGameObjectWithTag("Player");
                if (playerObj != null)
                {
                    PlayerTransform = playerObj.transform;
                }
            }
            else
            {
                // Назначен в инспекторе: сеттер не вызывался, кешируем маскировку и контроллер игрока.
                // Без этого страж игнорирует маскировку
                PlayerTransform = playerTransform;
            }

            if (GetComponent<SuspicionIndicator3D>() == null) gameObject.AddComponent<SuspicionIndicator3D>();
        }

        private void Update()
        {
            // Вне игры (сборка уровня, экран победы или поимки) страж не смотрит и не реагирует
            if (playerTransform == null || !IsRunActive()) return;

            // Декремент таймеров
            // Взгляд назад и шаги осмотра отсчитываются, когда страж уже довернулся, а не с начала поворота
            bool turned = Mathf.Abs(Mathf.DeltaAngle(facingYaw, desiredYaw)) < 2f;
            if (lookBackTimer > 0 && turned) lookBackTimer -= Time.deltaTime;
            if (searchSpinTimer > 0 && turned) searchSpinTimer -= Time.deltaTime;

            // Обнаружение — через шкалу подозрения; в погоне шкала полная, во вступлении уровня стража не смотрит
            if (state == EnemyState.Chase)
            {
                suspicion = 1f;
                suspicionHold = suspicionDecayDelay;
            }
            else if (IsDetectionActive())
            {
                UpdateSuspicion();
            }

            // Обновление визуала
            UpdateVisual();
        }

        private void FixedUpdate()
        {
            // Кинематика — кусок уровня ещё поднимается из-под пола, движение ждёт
            if (playerTransform == null || rb.isKinematic || !IsRunActive()) return;

            switch (state)
            {
                case EnemyState.Patrol:
                    UpdatePatrol();
                    break;
                case EnemyState.Investigate:
                    UpdateInvestigate();
                    break;
                case EnemyState.Chase:
                    UpdateChase();
                    break;
                case EnemyState.Search:
                    UpdateSearch();
                    break;
            }

            // Ходьба по рельефу: тело ставится на землю там, куда сдвинется
            if (float.IsNaN(groundCenterY))
            {
                groundCenterY = rb.position.y;
                groundCenterOffset = rb.position.y - FeetY;
            }
            rb.linearVelocity = Core.GroundFollow3D.Follow(rb, rb.linearVelocity, groundCenterOffset, ref groundCenterY,
                bodyColliderCached != null ? bodyColliderCached.bounds.extents.x : 0.3f);
        }

        private float groundCenterY = float.NaN;
        private float groundCenterOffset = 0.9f;

        /// <summary>
        /// Обновление патрулирования
        /// </summary>
        private void UpdatePatrol()
        {
            if (WaypointCount == 0)
            {
                rb.linearVelocity = Vector3.zero;
                return;
            }

            // После точки страж стоит и смотрит назад, иначе MoveTowards сразу сбросит обзор
            if (lookBackTimer > 0f)
            {
                rb.linearVelocity = Vector3.zero;
                return;
            }

            // Страж стоит на первой точке с самого начала — сразу идёт к следующей, а не ждёт:
            // во вступлении уровня игрок должен видеть маршруты в движении
            if (!patrolStarted)
            {
                patrolStarted = true;
                if (WaypointCount > 1 && FlatDistance(transform.position, GetWaypoint(currentWaypoint)) < waypointReachDistance)
                {
                    currentWaypoint = NextWaypoint(currentWaypoint);
                }
            }

            Vector3 target = GetWaypoint(currentWaypoint);
            float distanceToTarget = FlatDistance(transform.position, target);

            if (distanceToTarget < waypointReachDistance)
            {
                rb.linearVelocity = Vector3.zero;
                waitTimer += Time.fixedDeltaTime;

                if (waitTimer >= waitAtWaypoint)
                {
                    waitTimer = 0f;
                    LookBackAtWaypoint();
                    currentWaypoint = NextWaypoint(currentWaypoint);
                }
                return;
            }

            MoveTowards(target, patrolSpeed * patrolSpeedScale);
        }

        /// <summary>
        /// Обновление расследования
        /// </summary>
        private void UpdateInvestigate()
        {
            // Сначала замирает и поворачивается к точке, потом идёт
            if (reactionTimer > 0f)
            {
                rb.linearVelocity = Vector3.zero;
                Vector3 toPoint = investigatePoint - transform.position;
                toPoint.y = 0f;
                if (toPoint.sqrMagnitude > 0.01f) desiredYaw = YawOf(toPoint);
                reactionTimer -= Time.fixedDeltaTime;
                return;
            }

            float distanceToTarget = FlatDistance(transform.position, investigatePoint);

            if (distanceToTarget < waypointReachDistance)
            {
                rb.linearVelocity = Vector3.zero;
                EnterSearch();
                if (investigatingNoise)
                {
                    // Проверка шума ограничена по времени: осмотрелся 5–8 с — обратно на маршрут
                    searchTimer = UnityEngine.Random.Range(noiseCheckMin, noiseCheckMax); // using System — Random неоднозначен
                    investigatingNoise = false;
                }
                return;
            }

            MoveTowards(investigatePoint, patrolSpeed * patrolSpeedScale);
        }

        /// <summary>
        /// Обновление погони
        /// </summary>
        private void UpdateChase()
        {
            if (playerTransform == null) return;

            // Героиня добежала до безопасной зоны — погоня кончена, страж ищет у границы
            if (PlayerSafe)
            {
                EnterSearch();
                return;
            }

            // Проверка маскировки игрока
            if (playerDisguise != null && playerDisguise.IsDisguised && !CanSeePlayer())
            {
                lastKnownPlayerPos = playerTransform.position;
                EnterSearch();
                return;
            }

            if (CanSeePlayer())
            {
                lastKnownPlayerPos = playerTransform.position;
                noSightTimer = 0f; // Видит — погоня продолжается
            }

            MoveTowards(lastKnownPlayerPos, chaseSpeed);

            // Поимка игрока
            if (FlatDistance(transform.position, playerTransform.position) < 0.6f)
            {
                // Проверка на активный забег
                var gameManager = Core.GameManager3D.Instance;
                if (gameManager != null && gameManager.CurrentState == Core.GameManager3D.GameState.Playing && !Core.DebugFlags3D.GodMode)
                {
                    Core.Telemetry3D.Event("death")
                        .Str("cause", LastDetectionCause.ToString())
                        .Str("guard", name)
                        .Num("chase", Time.time - chaseStartTime)
                        .At(playerTransform.position)
                        .Send();
                    OnPlayerCaught?.Invoke();
                    if (CatchHandler != null) CatchHandler(this);
                    else gameManager.GameOver();
                }
                return;
            }

            noSightTimer += Time.fixedDeltaTime;
            if (noSightTimer >= loseSightTime)
            {
                EnterSearch();
            }
        }

        /// <summary>
        /// Обновление поиска
        /// </summary>
        private void UpdateSearch()
        {
            rb.linearVelocity = Vector3.zero;

            // Осмотр на месте: плавный поворот на 90°, пауза, следующий
            if (searchSpinTimer <= 0f)
            {
                searchSpinTimer = 0.5f;
                desiredYaw += 90f;
            }

            searchTimer -= Time.fixedDeltaTime;
            if (searchTimer <= 0f)
            {
                state = EnemyState.Patrol;
                currentWaypoint = FindNearestWaypoint();
            }
        }

        /// <summary>
        /// Шкала подозрения: растёт, пока героиня в конусе (быстрее вблизи и в центре конуса),
        /// держится немного и медленно спадает. Порог — страж идёт проверять, 1 — погоня
        /// </summary>
        private void UpdateSuspicion()
        {
            float rate = SuspicionRate(out var cause);
            if (rate > 0f)
            {
                if (state != EnemyState.Patrol) rate *= suspicionAlerted; // Уже насторожен — присматривается
                suspicion = Mathf.Min(1f, suspicion + rate * Time.deltaTime);
                suspicionHold = suspicionDecayDelay;
                SuspicionCause = cause;

                if (suspicion >= 1f) TriggerAlert(cause);
                else if (suspicion >= suspicionCheck) BeginCheck(playerTransform.position, cause);
                return;
            }

            if (suspicionHold > 0f) suspicionHold -= Time.deltaTime;
            else suspicion = Mathf.Max(0f, suspicion - suspicionDecay * Time.deltaTime);
            if (suspicion < suspicionCheck * 0.5f) checkRaised = false;
        }

        /// <summary>Скорость роста шкалы (в секунду) и её причина; 0 — героиню не видно или она неподвижная форма</summary>
        private float SuspicionRate(out Core.DetectionCause3D cause)
        {
            cause = Core.DetectionCause3D.SeenUndisguised;
            if (!CanSeePlayer(out float distance, out float edge)) return 0f;

            if (playerDisguise != null && playerDisguise.IsDisguised)
            {
                // Неподвижная форма невидима; ползущую замечают только вблизи
                cause = Core.DetectionCause3D.SeenMovingForm;
                if (!playerDisguise.IsMoving || distance > crawlDetectDistance) return 0f;
                return 1f / Mathf.Max(0.05f, suspicionForm);
            }

            float fullTime = Mathf.Lerp(suspicionNear, suspicionFar, distance / Mathf.Max(0.01f, visionRange));
            return Mathf.Lerp(1f, suspicionEdge, edge) / Mathf.Max(0.05f, fullTime);
        }

        /// <summary>Порог проверки: идёт к точке, где видел героиню (пока видит — точка обновляется)</summary>
        private void BeginCheck(Vector3 point, Core.DetectionCause3D cause)
        {
            bool fresh = state == EnemyState.Patrol;
            investigatePoint = point;
            investigatingNoise = false;
            if (state != EnemyState.Investigate)
            {
                state = EnemyState.Investigate;
                reactionTimer = fresh ? suspicionReaction : 0f; // Насторожённый не медлит
            }

            if (checkRaised) return;
            checkRaised = true;
            Core.Telemetry3D.CountCheck();
            Core.Telemetry3D.Event("suspicion")
                .Str("cause", cause.ToString())
                .Str("guard", name)
                .Str("from", fresh ? "patrol" : "alert")
                .Num("dist", FlatDistance(transform.position, point))
                .At(point)
                .Send();
        }

        private bool CanSeePlayer() => CanSeePlayer(out _, out _);

        /// <summary>
        /// Видит ли страж героиню. Всё в горизонтальной плоскости и на высоте стража, как лучи конуса
        /// (VisionCone3D): игрок видит ровно ту зону, где его замечают. edge — 0 в центре конуса, 1 на краю
        /// </summary>
        private bool CanSeePlayer(out float distance, out float edge)
        {
            distance = 0f;
            edge = 0f;
            if (playerTransform == null || PlayerSafe) return false;

            Vector3 toPlayer = playerTransform.position - transform.position;
            toPlayer.y = 0f;
            distance = toPlayer.magnitude;
            if (distance > visionRange) return false;

            float halfFov = fovDegrees * 0.5f;
            float angle = distance > 0.01f ? Vector3.Angle(ViewForward, toPlayer) : 0f;
            if (angle > halfFov) return false;
            edge = angle / Mathf.Max(1f, halfFov);

            // T2: по высоте. Слишком высоко или низко (обрыв) — не видит
            if (playerCollider == null) playerCollider = playerTransform.GetComponent<Collider>();
            float playerFeet = playerCollider != null ? playerCollider.bounds.min.y : playerTransform.position.y - 0.9f;
            float playerHeight = playerCollider != null ? playerCollider.bounds.size.y : 1.8f;
            if (Mathf.Abs(playerFeet - FeetY) > VerticalRange) return false;

            // Лучи из глаз в грудь и голову (форма-предмет — ниже): видна, если открыта хоть одна точка.
            // Луч до самой героини, а не на всю дальность: стена за ней не мешает
            bool form = playerDisguise != null && playerDisguise.IsDisguised;
            bool crouch = !form && playerController != null && playerController.IsCrouching;
            var v = Vision;
            float low = form ? v.formLow : crouch ? v.crouchLow : v.silhouetteChest;
            float high = form ? v.formHigh : crouch ? v.crouchHigh : v.silhouetteHead;
            Vector3 eye = EyePosition;
            Vector3 p = playerTransform.position;
            int mask = VisionMask;
            if (!Physics.Linecast(eye, new Vector3(p.x, playerFeet + playerHeight * high, p.z), mask, QueryTriggerInteraction.Ignore)) return true;
            return !Physics.Linecast(eye, new Vector3(p.x, playerFeet + playerHeight * low, p.z), mask, QueryTriggerInteraction.Ignore);
        }

        /// <summary>
        /// Движение к цели
        /// </summary>
        private void MoveTowards(Vector3 target, float speed)
        {
            // По NavMesh — к следующему углу маршрута, иначе (сетки нет) — прямо, с обходом стен
            Vector3 steer = SteerPoint(target);
            Vector3 direction = steer - transform.position;
            direction.y = 0f; // Двигаемся только по полу
            if (direction.sqrMagnitude < 0.0001f) return;

            direction.Normalize();

            // Обход стен
            RaycastHit hit;
            if (!navValid && Physics.Raycast(
                transform.position,
                direction,
                out hit,
                0.8f,
                wallMask
            ))
            {
                // Скользим вдоль стены
                Vector3 perp = Vector3.Cross(Vector3.up, direction);
                direction = Vector3.Dot(perp, (target - transform.position)) >= 0 ? perp : -perp;
            }

            Vector3 velocity = direction * speed;
            velocity.y = 0f; // Только по полу
            // Т3: сопротивление тела (linearDamping, гасит скорость при остановке) срезало ~10 % каждого шага —
            // реальная скорость была ниже профиля (погоня 4,5 → 4,1). Компенсируем: скорость в профиле = реальная
            velocity *= 1f + Time.fixedDeltaTime * rb.linearDamping;
            rb.linearVelocity = velocity;

            lastMoveDirection = direction;
            lookBackTimer = 0f;
            desiredYaw = YawOf(direction); // Взгляд доворачивается к направлению движения плавно
        }

        /// <summary>
        /// Установка направления взгляда
        /// </summary>
        // --- Маршрут по NavMesh ---------------------------------------------------------------
        // Физика движения своя (Rigidbody), NavMesh даёт только цепочку углов в обход стен:
        // NavMeshAgent конфликтовал бы с подъёмом кусков из-под пола при показе уровня

        private const float RepathDistance = 0.5f;  // Цель сместилась дальше — маршрут пересчитывается
        private const float RepathInterval = 0.3f;  // И не реже этого: в погоне игрок двигается
        private const float CornerReach = 0.35f;    // Угол достигнут — к следующему

        private NavMeshPath navPath;
        private readonly Vector3[] navCorners = new Vector3[32];
        private int navCornerCount;
        private int navCorner;
        private bool navValid;
        private Vector3 navGoal = new Vector3(float.MaxValue, 0f, float.MaxValue);
        private float navRepathTimer;

        /// <summary>Есть ли у стража маршрут по NavMesh (для отладки и тестов)</summary>
        public bool HasNavPath => navValid;

        private Vector3 SteerPoint(Vector3 target)
        {
            navRepathTimer -= Time.deltaTime;
            if (navRepathTimer <= 0f || FlatDistance(target, navGoal) > RepathDistance) Repath(target);
            if (!navValid) return target;

            while (navCorner < navCornerCount - 1 && FlatDistance(transform.position, navCorners[navCorner]) < CornerReach)
                navCorner++;
            var point = navCorners[navCorner];
            point.y = transform.position.y;
            return point;
        }

        private void Repath(Vector3 target)
        {
            navGoal = target;
            navRepathTimer = RepathInterval;
            navValid = false;
            if (navPath == null) navPath = new NavMeshPath();
            if (!NavMesh.SamplePosition(transform.position, out var from, 1.5f, NavMesh.AllAreas)) return;
            if (!NavMesh.SamplePosition(target, out var to, 2f, NavMesh.AllAreas)) return;
            if (!NavMesh.CalculatePath(from.position, to.position, NavMesh.AllAreas, navPath)) return;
            if (navPath.status == NavMeshPathStatus.PathInvalid) return;
            navCornerCount = navPath.GetCornersNonAlloc(navCorners);
            if (navCornerCount < 2) return;
            navCorner = 1; // [0] — откуда идём
            navValid = true;
        }

        private void SetLookDirection(Vector3 direction)
        {
            if (direction.sqrMagnitude < 0.0001f) return;

            lookDirection = new Vector2(direction.x, direction.z);
        }

        /// <summary>
        /// Обзор назад на точке патрулирования
        /// </summary>
        private void LookBackAtWaypoint()
        {
            // Плавный разворот на 180°; смотреть назад начинает, когда довернётся
            lookBackTimer = lookBackDuration;
            desiredYaw = facingYaw + 180f;
        }

        /// <summary>
        /// Реакция на услышанный шум: идём проверять точку, если не в погоне
        /// </summary>
        public void HearNoise(Vector3 noisePosition, bool alarm = false)
        {
            // Во вступлении уровня стража ещё не слушает; шум из безопасной зоны не слышен
            if (!IsDetectionActive()) return;
            if (SafeZone != null && SafeZone(noisePosition)) return;

            if (alarm)
            {
                // Бег (M1): услышал — сразу погоня. В погоне топот ведёт стража за героиней:
                // чтобы оторваться, надо перестать бежать
                if (state == EnemyState.Chase)
                {
                    lastKnownPlayerPos = noisePosition;
                    noSightTimer = 0f;
                    return;
                }
                Core.Telemetry3D.CountNoiseHeard();
                Core.Telemetry3D.Event("noise_heard")
                    .Str("guard", name)
                    .Num("dist", FlatDistance(transform.position, noisePosition))
                    .Bool("alarm", true)
                    .At(noisePosition)
                    .Send();
                SuspicionCause = Core.DetectionCause3D.Noise;
                TriggerAlert(Core.DetectionCause3D.Noise);
                lastKnownPlayerPos = noisePosition;
                return;
            }

            // Обычный шум в погоне не учитывается (ГДД 4.6)
            if (state == EnemyState.Chase) return;

            if (state != EnemyState.Investigate)
            {
                Core.Telemetry3D.CountNoiseHeard();
                Core.Telemetry3D.Event("noise_heard")
                    .Str("guard", name)
                    .Num("dist", FlatDistance(transform.position, noisePosition))
                    .At(noisePosition)
                    .Send();
            }
            // Шум поднимает шкалу до порога проверки: над стражем виден значок «услышал»
            if (suspicion < suspicionCheck) suspicion = suspicionCheck;
            suspicionHold = suspicionDecayDelay;
            SuspicionCause = Core.DetectionCause3D.Noise;

            if (state == EnemyState.Patrol) reactionTimer = suspicionReaction;
            investigatePoint = noisePosition; // Идёт к точке шума, а не к героине
            investigatingNoise = true;
            state = EnemyState.Investigate;
        }

        private bool investigatingNoise;

        /// <summary>
        /// Назначение слоя стен (для врагов, созданных генератором)
        /// </summary>
        public void SetWallMask(LayerMask mask) => wallMask = mask;

        /// <summary>
        /// Дальность зрения × множитель (артефакты забега). Стражи создаются заново с каждым уровнем — эффект не копится
        /// </summary>
        public void ScaleVision(float multiplier) => visionRange *= multiplier;

        /// <summary>
        /// Параметры из профиля баланса (если он их переопределяет). Множители артефактов применяются после
        /// </summary>
        public void ApplyBalance(Core.BalanceProfile3D profile)
        {
            if (profile == null || !profile.overrideGuards) return;
            visionRange = profile.visionRange;
            fovDegrees = Mathf.Clamp(profile.fovDegrees, 10f, 120f);
            patrolSpeed = profile.patrolSpeed;
            chaseSpeed = profile.chaseSpeed;
            waitAtWaypoint = profile.waitAtWaypoint;
            lookBackDuration = profile.lookBackDuration;
            turnSpeed = profile.turnSpeed;
            loseSightTime = profile.loseSightTime;
            searchDuration = profile.searchDuration;
            crawlDetectDistance = profile.crawlDetectDistance;
            noiseCheckMin = profile.noiseCheckMin;
            noiseCheckMax = Mathf.Max(profile.noiseCheckMin, profile.noiseCheckMax);
            suspicionNear = profile.suspicionNear;
            suspicionFar = Mathf.Max(profile.suspicionNear, profile.suspicionFar);
            suspicionEdge = Mathf.Clamp01(profile.suspicionEdge);
            suspicionForm = profile.suspicionForm;
            suspicionCheck = Mathf.Clamp(profile.suspicionCheck, 0.05f, 0.95f);
            suspicionReaction = profile.suspicionReaction;
            suspicionAlerted = Mathf.Max(1f, profile.suspicionAlerted);
            suspicionDecayDelay = profile.suspicionDecayDelay;
            suspicionDecay = profile.suspicionDecay;
        }

        /// <summary>
        /// Настройка параметров для врагов, созданных из кода
        /// </summary>
        public void Configure(float visionRange, float fovDegrees, float patrolSpeed)
        {
            this.visionRange = visionRange;
            this.fovDegrees = Mathf.Clamp(fovDegrees, 10f, 120f);
            this.patrolSpeed = patrolSpeed;
        }

        /// <summary>
        /// Триггер тревоги
        /// </summary>
        public void TriggerAlert(Core.DetectionCause3D cause = Core.DetectionCause3D.Alert)
        {
            if (state != EnemyState.Chase)
            {
                state = EnemyState.Chase;
                suspicion = 1f;
                suspicionHold = suspicionDecayDelay;
                noSightTimer = 0f;
                lastKnownPlayerPos = playerTransform != null ? playerTransform.position : transform.position;
                LastDetectionCause = cause;
                chaseStartTime = Time.time;
                Core.Telemetry3D.CountChase();
                Core.Telemetry3D.Event("chase_start")
                    .Str("cause", cause.ToString())
                    .Str("guard", name)
                    .Num("dist", playerTransform != null ? FlatDistance(transform.position, playerTransform.position) : -1f)
                    .At(lastKnownPlayerPos)
                    .Send();
            }
        }

        /// <summary>
        /// Появление заново (монстры по времени суток, W3): в точку, спокойным патрулём от ближайшей точки маршрута
        /// </summary>
        public void ResetForSpawn(Vector3 position)
        {
            transform.position = position;
            if (rb != null)
            {
                rb.position = position;
                rb.linearVelocity = Vector3.zero;
            }
            groundCenterY = float.NaN; // Высоту держать от новой точки
            state = EnemyState.Patrol;
            suspicion = 0f;
            suspicionHold = 0f;
            waitTimer = searchTimer = noSightTimer = lookBackTimer = searchSpinTimer = 0f;
            navValid = false;
            navGoal = new Vector3(float.MaxValue, 0f, float.MaxValue);
            currentWaypoint = WaypointCount > 0 ? FindNearestWaypoint() : 0;
        }

        /// <summary>Бросить погоню (героиня в безопасном месте): обычный поиск на месте, потом патруль</summary>
        public void GiveUpChase()
        {
            if (state == EnemyState.Chase) EnterSearch();
        }

        /// <summary>
        /// Вход в состояние поиска
        /// </summary>
        private void EnterSearch()
        {
            if (state == EnemyState.Chase)
            {
                Core.Telemetry3D.Event("chase_end")
                    .Str("outcome", "lost")
                    .Str("guard", name)
                    .Num("duration", Time.time - chaseStartTime)
                    .At(transform.position)
                    .Send();
            }
            state = EnemyState.Search;
            searchTimer = searchDuration;
            searchSpinTimer = 0.5f;
        }

        /// <summary>
        /// Поиск ближайшей точки патрулирования
        /// </summary>
        private int FindNearestWaypoint()
        {
            if (WaypointCount == 0) return 0;

            int bestIndex = 0;
            float bestDistance = float.MaxValue;

            for (int i = 0; i < WaypointCount; i++)
            {
                float distance = FlatDistance(transform.position, GetWaypoint(i));
                if (distance < bestDistance)
                {
                    bestDistance = distance;
                    bestIndex = i;
                }
            }

            return bestIndex;
        }

        /// <summary>
        /// Обновление визуала врага
        /// </summary>
        private void UpdateVisual()
        {
            // Плавный поворот взгляда с ограниченной скоростью; модель смотрит ровно туда же, куда конус
            float speed = state == EnemyState.Chase ? chaseTurnSpeed : turnSpeed;
            facingYaw = Mathf.MoveTowardsAngle(facingYaw, desiredYaw, speed * Time.deltaTime);
            SetLookDirection(ViewForward);

            if (visualTransform != null)
            {
                visualTransform.rotation = Quaternion.Euler(0f, facingYaw, 0f);
            }
        }

        /// <summary>
        /// Идёт ли игра. Без менеджера (отдельные тестовые сцены) страж работает всегда
        /// </summary>
        private static bool IsRunActive()
        {
            var gameManager = Core.GameManager3D.Instance;
            return gameManager == null
                || gameManager.CurrentState == Core.GameManager3D.GameState.Playing
                || gameManager.CurrentState == Core.GameManager3D.GameState.Intro;
        }

        /// <summary>
        /// Замечает ли страж игрока. Во вступлении уровня стражи уже ходят (игрок изучает маршруты),
        /// но никого не замечают — иначе ловили бы игрока до того, как ему дали управление
        /// </summary>
        private static bool IsDetectionActive()
        {
            var gameManager = Core.GameManager3D.Instance;
            return gameManager == null || gameManager.CurrentState == Core.GameManager3D.GameState.Playing;
        }

        /// <summary>
        /// Расстояние по полу: высота не должна влиять на патруль, погоню и поимку
        /// </summary>
        private static float FlatDistance(Vector3 a, Vector3 b)
        {
            a.y = 0f;
            b.y = 0f;
            return Vector3.Distance(a, b);
        }

        /// <summary>
        /// Точка патруля в мире. В префабе куска точки хранятся в координатах куска:
        /// кусок ставится генератором в любое место уровня
        /// </summary>
        private int WaypointCount => route != null ? route.Count : waypoints.Count;

        private int NextWaypoint(int index) => route != null ? route.Next(index, ref routeDirection) : (index + 1) % waypoints.Count;

        private Vector3 GetWaypoint(int index)
        {
            if (route != null) return route.GetPoint(index);

            Vector3 point = waypoints[index];
            return waypointsInParentSpace && transform.parent != null ? transform.parent.TransformPoint(point) : point;
        }

        /// <summary>
        /// Добавление точки патрулирования
        /// </summary>
        public void AddWaypoint(Vector3 position)
        {
            waypoints.Add(position);
        }

        /// <summary>
        /// Автоматическое размещение точек патрулирования в комнате
        /// </summary>
        [ContextMenu("Auto Arrange Waypoints")]
        public void AutoArrangeWaypoints()
        {
            // Получение границ комнаты
            var colliders = GetComponentsInChildren<Collider>(true);
            if (colliders.Length == 0)
            {
                Debug.LogWarning("[EnemyAI3D] No colliders found for auto-arrangement.");
                return;
            }

            var minX = float.MaxValue;
            var maxX = float.MinValue;
            var minZ = float.MaxValue;
            var maxZ = float.MinValue;

            foreach (var collider in colliders)
            {
                if (!collider.isTrigger)
                {
                    var bounds = collider.bounds;
                    minX = Mathf.Min(minX, bounds.min.x);
                    maxX = Mathf.Max(maxX, bounds.max.x);
                    minZ = Mathf.Min(minZ, bounds.min.z);
                    maxZ = Mathf.Max(maxZ, bounds.max.z);
                }
            }

            // Отступ от стен
            var inset = 1f;
            var width = maxX - minX;
            var depth = maxZ - minZ;

            if (width < 2f || depth < 2f)
            {
                Debug.LogWarning("[EnemyAI3D] Room is too small for patrol.");
                return;
            }

            var halfW = width * 0.5f - inset;
            var halfD = depth * 0.5f - inset;
            var center = new Vector3((minX + maxX) * 0.5f, transform.position.y, (minZ + maxZ) * 0.5f);

            // Создаем 4 точки по углам комнаты
            waypoints = new List<Vector3>
            {
                new Vector3(center.x - halfW, center.y, center.z - halfD),
                new Vector3(center.x + halfW, center.y, center.z - halfD),
                new Vector3(center.x + halfW, center.y, center.z + halfD),
                new Vector3(center.x - halfW, center.y, center.z + halfD)
            };

            Debug.Log($"[EnemyAI3D] Arranged {waypoints.Count} waypoints.");
        }

        /// <summary>
        /// Тихая ликвидация (из маскировки)
        /// </summary>
        public void SilentKill()
        {
            state = EnemyState.Search;
            rb.linearVelocity = Vector3.zero;
            OnPlayerCaught = null;
            gameObject.SetActive(false);
        }

        /// <summary>
        /// Отладочная визуализация
        /// </summary>
        private void OnDrawGizmosSelected()
        {
            // Точки патрулирования
            // Маршрут рисует себя сам (PatrolRoute3D); здесь — только запасной список точек
            Gizmos.color = Color.yellow;
            for (int i = 0; route == null && i < waypoints.Count; i++)
            {
                Gizmos.DrawSphere(GetWaypoint(i), 0.2f);
            }

            if (route == null && waypoints.Count > 1)
            {
                for (int i = 0; i < waypoints.Count; i++)
                {
                    int next = (i + 1) % waypoints.Count;
                    Gizmos.DrawLine(GetWaypoint(i), GetWaypoint(next));
                }
            }

            // Радиус зрения
            Gizmos.color = Color.cyan;
            Gizmos.DrawWireSphere(transform.position, visionRange);

            // Угол обзора
            if (lastMoveDirection.sqrMagnitude > 0.0001f)
            {
                Vector3 forward = ViewForward;
                Gizmos.color = Color.magenta;

                float halfFov = fovDegrees * 0.5f;
                Quaternion leftRay = Quaternion.AngleAxis(-halfFov, Vector3.up) * Quaternion.LookRotation(forward);
                Quaternion rightRay = Quaternion.AngleAxis(halfFov, Vector3.up) * Quaternion.LookRotation(forward);

                Gizmos.DrawRay(transform.position, leftRay * Vector3.forward * visionRange);
                Gizmos.DrawRay(transform.position, rightRay * Vector3.forward * visionRange);
            }
        }
    }
}