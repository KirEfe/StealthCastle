using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Шум шагов (ГДД 4.6): медленный шаг почти беззвучен, обычный слышно рядом, бег — тревога.
    /// Каждый шаг — событие NoiseEmitter3D с радиусом ступени (слушать будут Сова и Лихо: слышат, если кольцо их задело).
    /// Кольцо радиуса шума нарисовано на полу вокруг героини и вспыхивает на каждом шаге —
    /// игрок видит, кого он сейчас может потревожить. Вид кольца — префаб FX_NoiseRing (NoiseRing3D; ссылка — FxLibrary3D).
    /// </summary>
    [RequireComponent(typeof(PlayerController3D))]
    public class PlayerNoise3D : MonoBehaviour
    {
        [SerializeField] private float slowRadius = 0.6f;
        [SerializeField] private float walkRadius = 2.5f;
        [SerializeField] private float runRadius = 7f;
        [SerializeField] private float stepInterval = 0.35f; // Частота «шагов»: как часто шум уходит в NoiseEmitter3D
        [Tooltip("Префаб кольца шума; пусто — из FxLibrary3D")]
        [SerializeField] private GameObject ringPrefab;

        private PlayerController3D player;
        private NoiseRing3D look;
        private LineRenderer ring;
        private float stepTimer;
        private float shownRadius;
        private float lastStepTime = -10f;


        /// <summary>Радиус шума в текущем режиме движения (0 — тишина)</summary>
        public float CurrentRadius { get; private set; }

        public void SetRadii(float slow, float walk, float run)
        {
            slowRadius = slow;
            walkRadius = walk;
            runRadius = run;
        }

        private void Awake()
        {
            player = GetComponent<PlayerController3D>();
            CreateRing();
        }

        private float RadiusFor(PlayerController3D.MoveMode mode) => mode switch
        {
            PlayerController3D.MoveMode.Slow => slowRadius,
            PlayerController3D.MoveMode.Walk => walkRadius,
            PlayerController3D.MoveMode.Run => runRadius,
            _ => 0f, // Стоит или в форме — тихо (тяжёлые формы в B6)
        };

        private void Update()
        {
            var mode = player.CurrentMode;
            CurrentRadius = RadiusFor(mode);

            stepTimer -= Time.deltaTime;
            if (CurrentRadius > 0f && stepTimer <= 0f && IsWorldActive())
            {
                stepTimer = stepInterval;
                lastStepTime = Time.time;
                // Шина шума (NoiseEmitter3D): бег помечен как тревога. Слушателей пока нет — будут Сова и Лихо
                Mechanics.NoiseEmitter3D.EmitNoise(transform.position, CurrentRadius, 1f, mode == PlayerController3D.MoveMode.Run);
            }

            UpdateRing(mode);
        }

        /// <summary>Шумит только в игре: не на паузе и не во время загрузки сцены (GameManager3D ставит Playing в каждой сцене)</summary>
        private static bool IsWorldActive()
        {
            var manager = Core.GameManager3D.Instance;
            return manager == null || manager.IsPlaying;
        }

        // --- Кольцо -------------------------------------------------------------------------

        private void CreateRing()
        {
            var go = World.FxLibrary3D.Spawn(World.FxLibrary3D.Pick(ringPrefab, World.FxLibrary3D.Default.noiseRing), "кольцо шума", transform, Vector3.zero, Quaternion.identity);
            look = go != null ? go.GetComponent<NoiseRing3D>() : null;
            ring = look != null ? look.Line : null;
        }

        private void UpdateRing(PlayerController3D.MoveMode mode)
        {
            if (ring == null) return;
            if (!Core.BalanceProfile3D.Active.showNoiseRing) { ring.enabled = false; return; }
            // Радиус плавно догоняет текущий: смена шага видна как рост или сжатие кольца
            shownRadius = Mathf.MoveTowards(shownRadius, CurrentRadius, look.radiusSpeed * Time.deltaTime);
            bool visible = shownRadius > 0.05f;
            ring.enabled = visible;
            if (!visible) return;

            var color = mode == PlayerController3D.MoveMode.Run ? look.runColor
                : mode == PlayerController3D.MoveMode.Slow ? look.slowColor : look.walkColor;
            // Вспышка на каждом шаге и затухание — ритм шагов читается без звука
            float pulse = Mathf.Exp(-(Time.time - lastStepTime) * look.pulseDecay);
            color.a = look.baseAlpha + look.pulseAlpha * pulse;
            ring.startColor = ring.endColor = color;

            var center = transform.position;
            center.y -= player.Collider != null ? player.Collider.height * 0.5f - 0.05f : 0.85f; // На полу
            int segments = ring.positionCount;
            for (int i = 0; i < segments; i++)
            {
                float a = i * Mathf.PI * 2f / segments;
                ring.SetPosition(i, center + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * shownRadius);
            }
        }
    }
}
