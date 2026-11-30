using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Связь логики с анимацией манекена: каждый кадр переводит режим героини или состояние стража
    /// в целое State аниматора. Анимация здесь — информация для игрока: ступень шума героини
    /// и намерение стража (идёт по маршруту, проверяет, гонится, осматривается) видны по позе.
    /// Контроллеры собирает StealthCastle/3D/Characters/Apply Mannequins.
    /// </summary>
    public class CharacterAnimDriver3D : MonoBehaviour
    {
        public enum Kind { Heroine, Guard }

        // Номера состояний — общие с CharacterModels3D (редактор)
        public const int Idle = 0, Sneak = 1, Walk = 2, Run = 3, PatrolWalk = 4, Search = 5;
        /// <summary>Героиня держит «крадучись», но стоит — сидит на корточках (низкий силуэт виден и духу, T2)</summary>
        public const int CrouchIdle = 6;

        [SerializeField] private Kind kind;
        // Родная скорость клипа каждого состояния, м/с (индекс — номер состояния; 0 — не подгонять).
        // Клипы «на месте»: аниматор ускоряется на «скорость тела / родная», чтобы опорная нога не скользила.
        // Значения меряет Testing/LocomotionLab3D, задаёт CharacterModels3D
        [SerializeField] private float[] nativeSpeeds = new float[6];
        [SerializeField] private float minAnimSpeed = 0.5f;
        [SerializeField] private float maxAnimSpeed = 4f;

        private static readonly int StateId = Animator.StringToHash("State");
        // Скорость по полу для смешивания клипов по скорости (шаг героини: ходьба ↔ бег); есть не у всех контроллеров
        private static readonly int SpeedId = Animator.StringToHash("Speed");
        private bool hasSpeedParameter;
        private Animator animator;
        private PlayerController3D player;
        private Enemies.EnemyAI3D guard;
        private Rigidbody body;
        // Реальная скорость по полу (по смещению, сглаженная): Rigidbody может «хотеть» ехать, упёршись в стену,
        // тогда по скорости тела персонаж бежал бы на месте
        private Vector3 lastPosition;
        private float groundSpeed;
        private bool hasLast;

        /// <summary>Реальная скорость по полу, м/с (для тестов)</summary>
        public float GroundSpeed => groundSpeed;

        /// <summary>Тесты (LocomotionLab3D): принудительное состояние; −1 — как обычно</summary>
        public int TestState { get; set; } = -1;

        public void Configure(Kind characterKind, float[] speeds = null)
        {
            kind = characterKind;
            if (speeds != null) nativeSpeeds = (float[])speeds.Clone();
        }

        private void Awake()
        {
            animator = GetComponentInChildren<Animator>();
            if (animator != null)
                foreach (var parameter in animator.parameters)
                    if (parameter.nameHash == SpeedId && parameter.type == AnimatorControllerParameterType.Float) hasSpeedParameter = true;
            player = GetComponentInParent<PlayerController3D>();
            guard = GetComponentInParent<Enemies.EnemyAI3D>();
            body = GetComponentInParent<Rigidbody>();
        }

        private void Update()
        {
            if (animator == null) return;
            UpdateGroundSpeed();
            int state = TestState >= 0 ? TestState : kind == Kind.Heroine ? HeroineState() : GuardState();
            animator.SetInteger(StateId, state);
            if (hasSpeedParameter) animator.SetFloat(SpeedId, groundSpeed);
            animator.speed = PlaybackSpeed(state);
        }

        private void UpdateGroundSpeed()
        {
            var source = body != null ? body.transform : transform;
            var p = source.position;
            if (hasLast && Time.deltaTime > 0f)
            {
                var d = p - lastPosition;
                d.y = 0f;
                float instant = d.magnitude / Time.deltaTime;
                if (instant > 30f) instant = groundSpeed; // Телепорт — не скорость
                groundSpeed = Mathf.Lerp(groundSpeed, instant, 1f - Mathf.Exp(-12f * Time.deltaTime));
            }
            lastPosition = p;
            hasLast = true;
        }

        private float PlaybackSpeed(int state)
        {
            if (body == null || nativeSpeeds == null || state < 0 || state >= nativeSpeeds.Length) return 1f;
            float native = nativeSpeeds[state];
            if (native <= 0.05f) return 1f;
            return groundSpeed < 0.1f ? 1f : Mathf.Clamp(groundSpeed / native, minAnimSpeed, maxAnimSpeed);
        }

        private int HeroineState()
        {
            if (player == null) return Idle;
            return player.CurrentMode switch
            {
                PlayerController3D.MoveMode.Slow => Sneak,
                PlayerController3D.MoveMode.Walk => Walk,
                PlayerController3D.MoveMode.Run => Run,
                PlayerController3D.MoveMode.Still when player.IsCrouching => CrouchIdle,
                _ => Idle, // Стоит; в форме модель героини скрыта
            };
        }

        private int GuardState()
        {
            if (guard == null) return Idle;
            bool moving = groundSpeed > 0.22f;
            return guard.CurrentState switch
            {
                Enemies.EnemyAI3D.EnemyState.Chase => Run,
                Enemies.EnemyAI3D.EnemyState.Search => Search,
                Enemies.EnemyAI3D.EnemyState.Investigate => moving ? Walk : Search,
                _ => moving ? PatrolWalk : Idle,
            };
        }
    }
}
