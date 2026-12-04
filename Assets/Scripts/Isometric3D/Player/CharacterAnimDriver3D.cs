using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Связь логики с анимацией: каждый кадр переводит режим героини (или шаг персонажа-NPC) в целое State
    /// аниматора. Анимация здесь — информация для игрока: ступень шума героини видна по позе.
    /// Контроллеры собирает CharacterModels3D (редактор).
    /// 2026-11-30: состояния стража удалены (Р12); Kind.Guard → Kind.Npc (индекс 1 сохранён в префабах)
    /// </summary>
    public class CharacterAnimDriver3D : MonoBehaviour
    {
        /// <summary>Heroine — режим движения героини; Npc — Леший и др.: шаг или стоит, по скорости тела</summary>
        public enum Kind { Heroine, Npc }

        // Номера состояний — общие с CharacterModels3D (редактор)
        public const int Idle = 0, Sneak = 1, Walk = 2, Run = 3, PatrolWalk = 4, Search = 5;
        /// <summary>Героиня держит «крадучись», но стоит — сидит на корточках (низкий силуэт)</summary>
        public const int CrouchIdle = 6;

        [SerializeField] private Kind kind;
        // Родная скорость клипа каждого состояния, м/с (индекс — номер состояния; 0 — не подгонять).
        // Клипы «на месте»: аниматор ускоряется на «скорость тела / родная», чтобы опорная нога не скользила.
        // Значения задаёт CharacterModels3D (замер клипов — стенд LocomotionLab3D, удалён 2026-11-30, есть в истории git)
        [SerializeField] private float[] nativeSpeeds = new float[6];
        [SerializeField] private float minAnimSpeed = 0.5f;
        [SerializeField] private float maxAnimSpeed = 4f;
        [Tooltip("Скорость выше этой за кадр — телепорт, а не бег (не разгоняет анимацию), м/с")]
        [SerializeField] private float teleportSpeed = 30f;
        [Tooltip("Сглаживание скорости по земле: больше — резче")]
        [SerializeField] private float speedSmoothing = 12f;

        private static readonly int StateId = Animator.StringToHash("State");
        // Скорость по полу для смешивания клипов по скорости (шаг героини: ходьба ↔ бег); есть не у всех контроллеров
        private static readonly int SpeedId = Animator.StringToHash("Speed");
        private bool hasSpeedParameter;
        private Animator animator;
        private PlayerController3D player;
        private Rigidbody body;
        // Реальная скорость по полу (по смещению, сглаженная): Rigidbody может «хотеть» ехать, упёршись в стену,
        // тогда по скорости тела персонаж бежал бы на месте
        private Vector3 lastPosition;
        private float groundSpeed;
        private bool hasLast;

        /// <summary>Реальная скорость по полу, м/с (для тестов)</summary>
        public float GroundSpeed => groundSpeed;

        /// <summary>Состояние задаёт хозяин (Keeper3D: «дела» деда, State 10+); −1 — по скорости, как обычно</summary>
        public int ForcedState { get; set; } = -1;

        /// <summary>Подгонять темп шага и без Rigidbody (NPC, которого двигают по transform: дед на поляне)</summary>
        public bool MatchSpeedWithoutBody { get; set; }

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
            body = GetComponentInParent<Rigidbody>();
        }

        private void Update()
        {
            if (animator == null) return;
            UpdateGroundSpeed();
            int state = ForcedState >= 0 ? ForcedState : kind == Kind.Heroine ? HeroineState() : NpcState();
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
                if (instant > teleportSpeed) instant = groundSpeed; // Телепорт — не скорость
                groundSpeed = Mathf.Lerp(groundSpeed, instant, 1f - Mathf.Exp(-speedSmoothing * Time.deltaTime));
            }
            lastPosition = p;
            hasLast = true;
        }

        private float PlaybackSpeed(int state)
        {
            if ((body == null && !MatchSpeedWithoutBody) || nativeSpeeds == null || state < 0 || state >= nativeSpeeds.Length) return 1f;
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
                _ => Idle,
            };
        }

        private int NpcState() => groundSpeed > 0.22f ? PatrolWalk : Idle;
    }
}
