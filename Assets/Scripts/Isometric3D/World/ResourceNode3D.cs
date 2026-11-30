using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Точка сбора (W5). Видна и собирается только в свою фазу: дневные — днём, ночные (светятся) — ночью.
    /// Подбирается касанием — без кнопки, чтобы E оставалась за маскировкой у пропов.
    /// Отрастает, когда снова наступает её фаза
    /// </summary>
    public class ResourceNode3D : MonoBehaviour
    {
        [SerializeField] private ResourceKind3D kind;
        [SerializeField] private float pickRadius = 1.1f;
        [Tooltip("Пульсация размера: отличает ресурс от неподвижного декора")]
        [SerializeField] private float pulse = 0.15f;
        [Tooltip("Частота пульса, рад/с")] [SerializeField] private float pulseSpeed = 4f;

        private Renderer[] renderers;
        private Transform playerTransform;
        private bool collected;
        private bool inPhase;
        private Vector3 baseScale;
        private float phaseOffset;

        public ResourceKind3D Kind => kind;
        private string Key => gameObject.scene.name + "/" + name;
        public bool Available => inPhase && !collected;

        public void SetKind(ResourceKind3D value) => kind = value;

        /// <summary>Собрана в текущей фазе (хранится в сессии, ключ «сцена/имя»)</summary>
        public bool Collected => collected;

        private void Awake()
        {
            renderers = GetComponentsInChildren<Renderer>(true);
            baseScale = transform.localScale;
            phaseOffset = Random.value * 6.28f;
            foreach (var c in GetComponentsInChildren<Collider>(true)) c.enabled = false; // Не мешают ходить
        }

        private void OnEnable() => DayNight3D.OnPhaseChanged += HandlePhase;
        private void OnDisable() => DayNight3D.OnPhaseChanged -= HandlePhase;

        private void Start()
        {
            var player = FindFirstObjectByType<Player.PlayerController3D>();
            playerTransform = player != null ? player.transform : null;
            HandlePhase(DayNight3D.Current != null && DayNight3D.Current.IsNight);
        }

        private void HandlePhase(bool night)
        {
            inPhase = Resources3D.IsNight(kind) == night;
            // Сессия сама «отращивает» точки при смене фазы — даже если сцена была выгружена
            collected = GameSession3D.Instance.IsCollected(Key);
            Refresh();
        }

        private void Refresh()
        {
            bool show = Available;
            foreach (var r in renderers) r.enabled = show;
        }

        private void Update()
        {
            if (!Available || playerTransform == null) return;
            transform.localScale = baseScale * (1f + pulse * Mathf.Sin(Time.time * pulseSpeed + phaseOffset));
            var world = World3D.Current;
            if (world != null && world.Busy) return;
            var d = playerTransform.position - transform.position;
            if (new Vector2(d.x, d.z).sqrMagnitude > pickRadius * pickRadius) return;

            var inventory = Inventory3D.Current;
            if (inventory == null) return;
            collected = true;
            GameSession3D.Instance.MarkCollected(Key, Resources3D.IsNight(kind));
            Refresh();
            inventory.Add(kind, 1, transform.position);
        }
    }
}
