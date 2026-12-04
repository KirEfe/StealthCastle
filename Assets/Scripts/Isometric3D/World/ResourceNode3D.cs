using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Точка сбора (К17, 02 §13): E — порция вида в сумку (ResourcesProfile3D.portion), точка пустеет и вырастает со сменой суток.
    /// Сумка полна — точка не трогается. Убранный вид (лунник) не виден и не собирается.
    /// Собранность — в сессии (ключ «сцена/имя»), отрастание — GameSession3D при смене фазы.
    /// Вид (В11, 07 §2.1): дочерние Full (полная + блик) и Empty (собранная) — собрано: Full прячется, Empty видна.
    /// Без них (улей, крапива на метках пролога) — по-старому: прячутся все рендереры. Пульса нет (решение автора 2026-12-04)
    /// </summary>
    public class ResourceNode3D : WorldInteractable3D
    {
        [SerializeField] private ResourceKind3D kind;
        [Tooltip("Не используется с 2026-11-30: дальность E — ResourcesProfile3D.gatherRadius")]
        [SerializeField] private float pickRadius = 1.1f;
        [Tooltip("Улей во дворе (К23): порция — ResourcesProfile3D.hivePortion (меньше, чем дикие соты)")]
        [SerializeField] private bool hive;
        [Tooltip("Устарело (2026-12-02): порции — в ResourcesProfile3D (улей — флажок hive). Больше 0 — своя порция этой точки, мимо профиля")]
        [Min(0)] [SerializeField] private int portionOverride;
        [Tooltip("Прятать вид, когда собрано. Выключить для точек-предметов (улей): модель остаётся, пропадает только «E — собрать»")]
        [SerializeField] private bool hideWhenEmpty = true;

        private Renderer[] renderers;
        private GameObject full, empty; // Вид двух состояний (префабы ResourcePoint_<Kind>)
        private bool collected;
        private bool inPhase;

        public ResourceKind3D Kind => kind;
        private string Key => gameObject.scene.name + "/" + name;
        public bool Available => inPhase && !collected;
        public void SetKind(ResourceKind3D value) => kind = value;

        /// <summary>Пролог: точку на метке левелдизайна настраивает код (улей, крапива), если в сцене её не настроили</summary>
        public void Configure(ResourceKind3D value, bool isHive, bool hideEmpty)
        {
            kind = value;
            hive = isHive;
            hideWhenEmpty = hideEmpty;
        }

        public void MarkHive() => hive = true;
        public bool IsHive => hive;

        private int Portion
        {
            get
            {
                var p = ResourcesProfile3D.Default;
                if (hive) return p.hivePortion;
                return portionOverride > 0 ? portionOverride : p.PortionOf(kind);
            }
        }
        /// <summary>Собрана (хранится в сессии, ключ «сцена/имя»)</summary>
        public bool Collected => collected;

        private void Awake()
        {
            renderers = GetComponentsInChildren<Renderer>(true);
            var f = transform.Find("Full");
            var e = transform.Find("Empty");
            if (f != null && e != null) { full = f.gameObject; empty = e.gameObject; }
            foreach (var c in GetComponentsInChildren<Collider>(true)) c.enabled = false; // Не мешают ходить
        }

        private void OnEnable() => DayNight3D.OnPhaseChanged += HandlePhase;
        private void OnDisable() => DayNight3D.OnPhaseChanged -= HandlePhase;

        protected override void Start()
        {
            base.Start();
            radius = ResourcesProfile3D.Default.gatherRadius;
            HandlePhase(DayNight3D.Current != null && DayNight3D.Current.IsNight);
        }

        private void HandlePhase(bool night)
        {
            // Дневные (сейчас все) — днём и ночью; ночные — только ночью. Лунник убран — не виден
            inPhase = !Resources3D.Removed(kind) && (!Resources3D.IsNight(kind) || night);
            collected = GameSession3D.Instance.IsCollected(Key); // Сессия сама «отращивает» точки со сменой суток
            Refresh();
        }

        private void Refresh()
        {
            if (full != null)
            {
                full.SetActive(Available);
                empty.SetActive(inPhase && !Available); // Убранный вид и не своя фаза — ни того, ни другого
                return;
            }
            bool show = Available || (!hideWhenEmpty && inPhase);
            foreach (var r in renderers) r.enabled = show;
        }

        protected override string Prompt => Available ? DialogueSet3D.Text(ResourcesProfile3D.Default.gatherPromptKey) : null;

        protected override void Interact()
        {
            if (!Available) return;
            var inventory = Inventory3D.Current;
            if (inventory == null) return;
            if (inventory.Gather(kind, Portion, transform.position) <= 0) return; // Сумка полна
            collected = true;
            GameSession3D.Instance.MarkCollected(Key, Resources3D.IsNight(kind));
            Refresh();
        }
    }
}
