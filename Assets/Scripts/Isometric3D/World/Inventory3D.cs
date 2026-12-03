using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Сумка героини в сцене (К18): сбор в сумку, строка «Сумка: …» во временном HUD, окно сумки по действию Bag.
    /// Ячейки и стопки — GameSession3D.Bag / Chest (SlotStore3D, логика без отрисовки); окна — InventoryWindow3D.
    /// «Морок забирает» → содержимое уже ушло в узелок (World3D.MorokTakes), здесь сумка очищается
    /// </summary>
    public class Inventory3D : MonoBehaviour
    {
        public static Inventory3D Current { get; private set; }

        private static GameSession3D S => GameSession3D.Instance;
        private static ResourcesProfile3D P => ResourcesProfile3D.Default;
        private GUIStyle style;
        private string lastGain;
        private float lastGainTime = -10f;
        private Core.InputSystem3D input;

        public int Carried(ResourceKind3D kind) => S.Bag.Count((int)kind);
        public int CarriedTotal => S.Bag.Total;

        private void Awake()
        {
            Current = this;
            if (GetComponent<InventoryWindow3D>() == null) gameObject.AddComponent<InventoryWindow3D>(); // Окно сумки/сундука (временный OnGUI)
        }

        private void Start()
        {
            input = FindFirstObjectByType<Core.InputSystem3D>();
            S.FitStores();
        }

        private void OnEnable() => World3D.OnCarriedLost += LoseCarried;
        private void OnDisable() => World3D.OnCarriedLost -= LoseCarried;
        private void OnDestroy() { if (Current == this) Current = null; }

        private void Update()
        {
            var world = World3D.Current;
            bool bagKey = input != null ? input.BagPressed : UnityEngine.InputSystem.Keyboard.current != null && UnityEngine.InputSystem.Keyboard.current.tabKey.wasPressedThisFrame;
            if (!bagKey || (world != null && world.Busy) || UI.PageCard3D.BlocksInput) return;
            if (InventoryWindow3D.IsOpen) InventoryWindow3D.Close();
            else InventoryWindow3D.Open(false);
        }

        /// <summary>Собрать в сумку. Возвращает, сколько легло; 0 — «Сумка полна»</summary>
        public int Gather(ResourceKind3D kind, int amount, Vector3 position)
        {
            int put = S.Bag.Add((int)kind, amount);
            var dayNight = DayNight3D.Current;
            Core.Telemetry3D.Event(put > 0 ? "pickup" : "pickup_full")
                .Str("kind", kind.ToString()).Int("count", put)
                .Str("phase", dayNight != null && dayNight.IsNight ? "night" : "day")
                .At(position).Send();
            lastGain = put > 0 ? $"+{put} {Resources3D.Name(kind)}" : DialogueSet3D.Text(P.bagFullKey);
            lastGainTime = Time.unscaledTime;
            return put;
        }

        /// <summary>Всё из сумки — в сундук: к таким же стопкам, потом в свободные ячейки (К19)</summary>
        public int DepositAll()
        {
            int moved = SlotStore3D.MoveAll(S.Bag, S.Chest);
            if (moved > 0) Core.Telemetry3D.Event("deposit").Int("count", moved).Send();
            return moved;
        }

        private void LoseCarried()
        {
            Core.Telemetry3D.Event("carried_lost").Int("count", CarriedTotal).Send();
            S.Bag.Clear();
        }

        /// <summary>«Травы 3 · Воск 2» по ячейкам</summary>
        public static string Describe(SlotStore3D store, string empty)
        {
            var sb = new System.Text.StringBuilder();
            for (int i = 0; i < store.SlotCount; i++)
            {
                var s = store[i];
                if (s.Empty) continue;
                if (sb.Length > 0) sb.Append("  ·  ");
                sb.Append(Resources3D.Name((ResourceKind3D)s.kind)).Append(' ').Append(s.count);
            }
            return sb.Length > 0 ? sb.ToString() : empty;
        }

        // ВРЕМЕННАЯ строка сумки (до нового HUD): что несу и сколько ячеек занято
        private void OnGUI()
        {
            if (InventoryWindow3D.IsOpen || UI.PageCard3D.IsOpen) return;
            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            if (style == null)
            {
                style = new GUIStyle(GUI.skin.box) { fontSize = 15, alignment = TextAnchor.MiddleLeft, richText = true, padding = new RectOffset(10, 10, 4, 4) };
                style.normal.textColor = Color.white;
            }
            var bag = S.Bag;
            int used = 0;
            for (int i = 0; i < bag.SlotCount; i++) if (!bag[i].Empty) used++;
            string text = $"{DialogueSet3D.Text(P.bagTitleKey)} ({used}/{bag.SlotCount}):  " + Describe(bag, "—");
            if (Time.unscaledTime - lastGainTime < 1.5f) text += $"   <color=#FFD24A>{lastGain}</color>";
            GUI.Box(new Rect(14f, 64f, 520f, 28f), text, style);
            GUI.matrix = Matrix4x4.identity;
        }
    }
}
