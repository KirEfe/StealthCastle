using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Контроллер героини: движение относительно камеры, шаг / бег / крадучись (Ctrl), ходьба по рельефу (GroundFollow3D).
    /// Модель героини ставит HeroineVisual3D. 2026-11-30: маскировка в предмет (форма, crawlSpeed) удалена (Р13).
    /// </summary>
    [RequireComponent(typeof(Rigidbody))]
    [RequireComponent(typeof(CapsuleCollider))]
    public class PlayerController3D : MonoBehaviour
    {
        [Header("Movement Settings")]
        [SerializeField] private float walkSpeed = 5f;
        [SerializeField] private float runSpeed = 8f;
        [SerializeField] private float slowSpeed = 2f;    // Крадучись (Ctrl): почти беззвучно

        /// <summary>Режим движения — по нему считаются шум (B2) и поза (CharacterAnimDriver3D)</summary>
        public enum MoveMode { Still, Slow, Walk, Run }
        public MoveMode CurrentMode { get; private set; }
        [SerializeField] private float moveThreshold = 0.1f;
        [SerializeField] private float acceleration = 60f; // м/с² — до полной скорости шага за ~0.1 с
        [SerializeField] private float deceleration = 80f; // м/с² — остановка без скольжения

        [Header("Isometric Settings")]
        [SerializeField] private Vector2 isoAxisScale = new Vector2(1f, 0.7071f);

        [Header("Visual Settings")]
        [SerializeField] private Transform visualTransform; // Визуальная модель игрока
        [SerializeField] private float visualRotationSpeed = 10f;

        private Rigidbody rb;
        private CapsuleCollider capsuleCollider;
        private Core.InputSystem3D inputSystem;
        private Core.CameraSystem3D cameraSystem;

        private Vector2 moveInput;
        private bool inputEnabled = true;
        private bool isMoving;
        private float faceUntil = -1f; // До этого времени модель смотрит туда, куда колдует (FaceFor), а не по ходу
        private float currentSpeed;

        /// <summary>Движется ли игрок</summary>
        public bool IsMoving => isMoving;

        /// <summary>Пригнулась (держит «крадучись», идёт или стоит): силуэт ниже — прячут низкие укрытия (T2)</summary>
        public bool IsCrouching => inputSystem != null && inputSystem.CrouchHeld;

        /// <summary>Скорость ходьбы</summary>
        public float WalkSpeed => walkSpeed;

        /// <summary>Скорость бега</summary>
        public float RunSpeed => runSpeed;

        public float SlowSpeed => slowSpeed;
        public void SetSlowSpeed(float speed) => slowSpeed = speed;

        /// <summary>Текущая скорость</summary>
        public float CurrentSpeed => currentSpeed;

        /// <summary>Rigidbody игрока</summary>
        public Rigidbody Rigidbody => rb;

        /// <summary>Collider игрока</summary>
        public CapsuleCollider Collider => capsuleCollider;

        /// <summary>Визуальный transform игрока</summary>
        public Transform VisualTransform => visualTransform;

        /// <summary>Назначение визуальной модели (для игрока, созданного из кода)</summary>
        public void SetVisualTransform(Transform visual) => visualTransform = visual;

        private void Awake()
        {
            rb = GetComponent<Rigidbody>();
            capsuleCollider = GetComponent<CapsuleCollider>();
            inputSystem = FindFirstObjectByType<Core.InputSystem3D>();
            cameraSystem = FindFirstObjectByType<Core.CameraSystem3D>();
            if (GetComponent<PlayerNoise3D>() == null) gameObject.AddComponent<PlayerNoise3D>(); // Шум шагов во всех сценах

            // Настройка физики для изометрии (без гравитации)
            rb.useGravity = false;
            // Высоту задаёт земля (GroundFollow3D, L10): без заморозки по Y можно ходить по склонам, а толчок
            // от угла ящика больше не уносит капсулу вверх — каждый шаг физики тело возвращается на землю
            rb.constraints = RigidbodyConstraints.FreezeRotation;
            rb.linearDamping = 0f; // Скорость задаём сами (ApplyMovement), демпфирование бы с ней спорило
            // Физика идёт на 50 Гц, кадры чаще: без интерполяции модель и камера двигаются рывками
            rb.interpolation = RigidbodyInterpolation.Interpolate;
        }

        // Ходьба по рельефу (GroundFollow3D): высота центра, которую держим, и расстояние от ног до центра
        private float groundCenterY = float.NaN;
        private float groundCenterOffset = 0.9f;

        private void Update()
        {
            if (!inputEnabled) return;

            // Чтение ввода
            ReadInput();

            // Обновление состояния
            UpdateState();

            // Поворот модели — каждый кадр, а не с частотой физики
            UpdateVisual();
        }

        private void FixedUpdate()
        {
            if (!inputEnabled) return;

            ApplyMovement();
        }

        /// <summary>
        /// Чтение ввода от системы ввода
        /// </summary>
        private void ReadInput()
        {
            if (inputSystem == null) return;

            moveInput = inputSystem.MoveInput;
        }

        /// <summary>
        /// Обновление состояния игрока
        /// </summary>
        private void UpdateState()
        {
            // Проверка движения
            isMoving = moveInput.sqrMagnitude > moveThreshold * moveThreshold;
        }

        /// <summary>
        /// Применение движения к игроку
        /// </summary>
        private void ApplyMovement()
        {
            // Определяем текущую скорость
            MoveMode mode;
            if (inputSystem != null && inputSystem.CrouchHeld)
            {
                currentSpeed = slowSpeed; // Медленный шаг: почти без шума
                mode = MoveMode.Slow;
            }
            else if (inputSystem != null && inputSystem.SprintPressed)
            {
                currentSpeed = runSpeed;
                mode = MoveMode.Run;
            }
            else
            {
                currentSpeed = walkSpeed;
                mode = MoveMode.Walk;
            }
            CurrentMode = isMoving ? mode : MoveMode.Still;

            // Плавный, но быстрый выход на целевую скорость: без мгновенных скачков при старте и смене направления
            Vector3 target = isMoving ? GetIsometricMoveDirection() * currentSpeed : Vector3.zero;
            Vector3 current = rb.linearVelocity;
            current.y = 0f;

            float rate = isMoving ? acceleration : deceleration;
            Vector3 velocity = Vector3.MoveTowards(current, target, rate * Time.fixedDeltaTime);
            if (float.IsNaN(groundCenterY))
            {
                groundCenterY = rb.position.y;
                groundCenterOffset = capsuleCollider != null ? rb.position.y - capsuleCollider.bounds.min.y : 0.9f;
            }
            rb.linearVelocity = Core.GroundFollow3D.Follow(rb, velocity, groundCenterOffset, ref groundCenterY,
                capsuleCollider != null ? capsuleCollider.radius * transform.lossyScale.x : 0.3f);
        }

        /// <summary>
        /// Получение направления движения с учетом изометрии
        /// </summary>
        private Vector3 GetIsometricMoveDirection()
        {
            if (cameraSystem != null)
            {
                // Получаем направления камеры
                Vector3 cameraForward = cameraSystem.GetCameraForwardDirection();
                cameraForward.y = 0f;
                cameraForward.Normalize();

                Vector3 cameraRight = Vector3.Cross(Vector3.up, cameraForward);

                // Преобразуем 2D ввод в 3D направление относительно камеры
                return (cameraRight * moveInput.x + cameraForward * moveInput.y).normalized;
            }
            else
            {
                // Фолбэк: стандартная изометрическая коррекция
                return new Vector3(
                    moveInput.x * isoAxisScale.x,
                    0f,
                    moveInput.y * isoAxisScale.y
                ).normalized;
            }
        }

        /// <summary>
        /// Обновление визуальной модели игрока
        /// </summary>
        private void UpdateVisual()
        {
            if (visualTransform == null) return;
            if (Time.time < faceUntil) return; // Колдует — смотрит на цель, даже на ходу

            if (isMoving)
            {
                // Поворот визуала в направлении движения
                Vector3 moveDirection = GetIsometricMoveDirection();
                if (moveDirection.sqrMagnitude > 0.01f)
                {
                    // Вычисляем целевой угол поворота
                    float targetAngle = Mathf.Atan2(moveDirection.x, moveDirection.z) * Mathf.Rad2Deg;

                    // Плавный поворот
                    Quaternion targetRotation = Quaternion.Euler(0f, targetAngle, 0f);
                    visualTransform.rotation = Quaternion.Slerp(
                        visualTransform.rotation,
                        targetRotation,
                        visualRotationSpeed * Time.deltaTime
                    );
                }
            }
        }

        /// <summary>
        /// Включение/отключение ввода
        /// </summary>
        public void SetInputEnabled(bool enabled)
        {
            inputEnabled = enabled;

            if (!enabled)
            {
                moveInput = Vector2.zero;
                rb.linearVelocity = Vector3.zero;
            }
        }

        /// <summary>
        /// Установка скорости движения
        /// </summary>
        public void SetMoveSpeed(float speed)
        {
            walkSpeed = speed;
        }

        /// <summary>
        /// Установка скорости бега
        /// </summary>
        public void SetRunSpeed(float speed)
        {
            runSpeed = speed;
        }

        /// <summary>
        /// Телепорт игрока в указанную позицию
        /// </summary>
        public void TeleportTo(Vector3 position)
        {
            // Через rb.position — мгновенный перенос, интерполяция не рисует пролёт через уровень
            rb.position = position;
            transform.position = position;
            rb.linearVelocity = Vector3.zero;
            groundCenterY = float.NaN; // Высоту держать от новой точки
        }

        /// <summary>
        /// Получение позиции игрока
        /// </summary>
        public Vector3 GetPosition()
        {
            return transform.position;
        }

        /// <summary>
        /// Сразу повернуть модель в сторону dir (по горизонтали) и держать так seconds — каст заклинания,
        /// как в изометрических ARPG: героиня поворачивается к цели мгновенно, движение её не разворачивает
        /// </summary>
        public void FaceFor(Vector3 dir, float seconds)
        {
            dir.y = 0f;
            if (dir.sqrMagnitude < 0.0001f) return;
            if (visualTransform != null) visualTransform.rotation = Quaternion.LookRotation(dir.normalized);
            faceUntil = Time.time + seconds;
        }

        /// <summary>
        /// Получение направления взгляда игрока
        /// </summary>
        public Vector3 GetFacingDirection()
        {
            if (visualTransform != null)
            {
                return visualTransform.forward;
            }
            return transform.forward;
        }

        /// <summary>
        /// Рисование отладочных линий
        /// </summary>
        private void OnDrawGizmosSelected()
        {
            if (!isActiveAndEnabled) return;

            // Направление движения
            Gizmos.color = Color.cyan;
            Vector3 moveDirection = GetIsometricMoveDirection();
            Gizmos.DrawRay(transform.position, moveDirection * 2f);
        }
    }
}