using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Доска заданий в доме (W6). Два задания «принеси N»: дневное и ночное. Награда — монеты;
    /// ночное платит вдвое больше за единицу ценности — ночь можно проспать, поэтому она должна манить.
    /// E — сложить несённое в сундук и сдать всё, на что хватает. Выполненное место заполняется следующим утром
    /// </summary>
    public class QuestBoard3D : WorldInteractable3D
    {
        public class Quest
        {
            public ResourceKind3D kind;
            public int amount;
            public int reward;
            public bool done;
            public bool Night => Resources3D.IsNight(kind);
        }

        [Tooltip("Монет за единицу ценности ресурса; ночное задание — с множителем")]
        [SerializeField] private int coinsPerValue = 1;
        [SerializeField] private float nightMultiplier = 2f;

        public static QuestBoard3D Current { get; private set; }
        // Задания — в сессии (S1): переживают смену сцен и сохраняются
        public Quest DayQuest { get => GameSession3D.Instance.DayQuest; private set => GameSession3D.Instance.DayQuest = value; }
        public Quest NightQuest { get => GameSession3D.Instance.NightQuest; private set => GameSession3D.Instance.NightQuest = value; }

        private System.Random rng;

        private void Awake()
        {
            Current = this;
            rng = new System.Random(System.Environment.TickCount);
        }

        private void OnEnable() => DayNight3D.OnPhaseChanged += HandlePhase;
        private void OnDisable() => DayNight3D.OnPhaseChanged -= HandlePhase;
        private void OnDestroy() { if (Current == this) Current = null; }

        protected override void Start()
        {
            base.Start();
            // Только пустые места: выполненное днём ждёт утра, даже если сцену перезагрузили
            if (DayQuest == null) DayQuest = Make(false);
            if (NightQuest == null) NightQuest = Make(true);
        }

        private void HandlePhase(bool night)
        {
            if (!night) Refill(); // Новые задания — с утра
        }

        private void Refill()
        {
            if (DayQuest == null || DayQuest.done) DayQuest = Make(false);
            if (NightQuest == null || NightQuest.done) NightQuest = Make(true);
        }

        private Quest Make(bool night)
        {
            var kind = night
                ? (rng.Next(2) == 0 ? ResourceKind3D.Moonflower : ResourceKind3D.Firefly)
                : (rng.Next(2) == 0 ? ResourceKind3D.Herb : ResourceKind3D.Mushroom);
            int amount = night ? rng.Next(2, 5) : rng.Next(3, 6);
            float reward = amount * Resources3D.Value(kind) * coinsPerValue * (night ? nightMultiplier : 1f);
            var quest = new Quest { kind = kind, amount = amount, reward = Mathf.RoundToInt(reward) };
            Core.Telemetry3D.Event("quest_new").Str("kind", kind.ToString()).Int("amount", amount).Int("reward", quest.reward).Send();
            return quest;
        }

        /// <summary>Сколько есть для задания: несённое + в сундуке (у доски несённое сразу уходит в сундук)</summary>
        public int Have(Quest quest)
        {
            var inv = Inventory3D.Current;
            return inv == null ? 0 : inv.Carried(quest.kind) + inv.Stashed(quest.kind);
        }

        public bool CanComplete(Quest quest) => quest != null && !quest.done && Have(quest) >= quest.amount;

        protected override string Prompt
        {
            get
            {
                var sb = new System.Text.StringBuilder("Доска заданий");
                Line(sb, "День", DayQuest);
                Line(sb, "Ночь", NightQuest);
                bool ready = CanComplete(DayQuest) || CanComplete(NightQuest);
                sb.Append(ready ? "\n[E]  Сдать" : "\nНовые задания — утром");
                return sb.ToString();
            }
        }

        private void Line(System.Text.StringBuilder sb, string label, Quest q)
        {
            if (q == null) return;
            sb.Append('\n').Append(label).Append(": ");
            if (q.done) { sb.Append("выполнено"); return; }
            sb.Append(Resources3D.Name(q.kind)).Append(' ').Append(Mathf.Min(Have(q), q.amount)).Append('/').Append(q.amount)
              .Append("  →  ").Append(q.reward).Append(" мон.");
        }

        protected override void Interact()
        {
            var inv = Inventory3D.Current;
            if (inv == null) return;
            inv.DepositAll();
            TryComplete(DayQuest, inv);
            TryComplete(NightQuest, inv);
        }

        private void TryComplete(Quest q, Inventory3D inv)
        {
            if (!CanComplete(q) || !inv.TakeFromStash(q.kind, q.amount)) return;
            q.done = true;
            inv.AddCoins(q.reward);
            var dayNight = DayNight3D.Current;
            Core.Telemetry3D.Event("quest_done")
                .Str("kind", q.kind.ToString())
                .Int("amount", q.amount)
                .Int("reward", q.reward)
                .Int("day", dayNight != null ? dayNight.Day : 0)
                .Str("phase", dayNight != null && dayNight.IsNight ? "night" : "day")
                .Send();
        }

        /// <summary>Короткая строка для HUD: что ещё нужно</summary>
        public string HudText()
        {
            var sb = new System.Text.StringBuilder();
            Short(sb, "день", DayQuest);
            Short(sb, "ночь", NightQuest);
            return sb.ToString();
        }

        private void Short(System.Text.StringBuilder sb, string label, Quest q)
        {
            if (q == null || q.done) return;
            if (sb.Length > 0) sb.Append("   ");
            sb.Append(label).Append(": ").Append(Resources3D.Name(q.kind)).Append(' ')
              .Append(Mathf.Min(Have(q), q.amount)).Append('/').Append(q.amount);
        }
    }
}
