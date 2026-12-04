using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Активный дар и его выбор (К11): ЛКМ применяет активный; зажатая Q — колесо даров (навёл мышью, отпустил — выбран),
    /// пока колесо открыто, время замедлено (GiftsProfile3D.wheelTimeScale); короткая Q — предыдущий дар; при одном даре Q молчит.
    /// Какие дары есть — GameSession3D (сохраняются). Вид — HUD на префабах (UI.GiftsView3D, UI.GiftWheelView3D).
    /// Вешает World3D вместе с самими дарами (FireSpell3D, EarthGift3D)
    /// </summary>
    public class Gifts3D : MonoBehaviour
    {
        private readonly Dictionary<string, IGift3D> casters = new Dictionary<string, IGift3D>();
        private Core.InputSystem3D input;
        private Player.PlayerController3D player;
        private float qDownAt = -1f;
        private bool wheelOpen;
        private string hovered;
        private float savedTimeScale = 1f;

        public static Gifts3D Current { get; private set; }
        public bool WheelOpen => wheelOpen;
        /// <summary>Дар под курсором на открытом колесе (null — ничего)</summary>
        public string Hover => hovered;

        /// <summary>Цена дара в мане (0 — дара нет в сцене)</summary>
        public float CostOf(string id) => id != null && casters.TryGetValue(id, out var g) ? g.GiftCost : 0f;
        /// <summary>Маны хватает на дар</summary>
        public bool Affordable(string id) { var m = Mana3D.Current; return m == null || m.Value >= CostOf(id); }

        private void Awake() => Current = this;
        private void OnDestroy() { if (Current == this) Current = null; }

        private void Start()
        {
            input = FindFirstObjectByType<Core.InputSystem3D>();
            player = FindFirstObjectByType<Player.PlayerController3D>();
            foreach (var c in GetComponents<IGift3D>()) casters[c.GiftId] = c;
        }

        private void OnEnable()
        {
            var s = GameSession3D.Instance;
            if (s != null) s.ProgressChanged += OnProgress;
        }

        private void OnDisable()
        {
            var s = GameSession3D.Existing;
            if (s != null) s.ProgressChanged -= OnProgress;
            CloseWheel(); // Сцена выгружается с открытым колесом — время не должно остаться медленным
        }

        private void Update()
        {
            var s = GameSession3D.Instance;
            var world = World3D.Current;
            bool blocked = (world != null && world.Busy) || UI.PageCard3D.BlocksInput || InventoryWindow3D.IsOpen;
            bool many = s.Gifts.Count > 1;
            var p = GiftsProfile3D.Default;

            bool qDown = input != null ? input.SwitchGiftPressed : Keyboard.current != null && Keyboard.current.qKey.wasPressedThisFrame;
            bool qHeld = input != null ? input.SwitchGiftHeld : Keyboard.current != null && Keyboard.current.qKey.isPressed;
            bool qUp = input != null ? input.SwitchGiftReleased : Keyboard.current != null && Keyboard.current.qKey.wasReleasedThisFrame;

            if (qDown && many && !blocked) qDownAt = Time.unscaledTime;
            if (qDownAt >= 0f && qHeld && !wheelOpen && Time.unscaledTime - qDownAt >= p.wheelHoldSeconds) OpenWheel();
            if (wheelOpen) hovered = Hovered(s, p);
            if (qDownAt >= 0f && (qUp || !qHeld))
            {
                if (wheelOpen)
                {
                    if (!string.IsNullOrEmpty(hovered)) s.SetActiveGift(hovered);
                    CloseWheel();
                }
                else if (!string.IsNullOrEmpty(s.PreviousGift)) s.SetActiveGift(s.PreviousGift); // Тап — предыдущий дар
                qDownAt = -1f;
            }
            if (blocked && wheelOpen) { CloseWheel(); qDownAt = -1f; }

            bool attack = input != null ? input.AttackPressed : Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame;
            if (attack && !blocked && !wheelOpen && s.ActiveGift != null && casters.TryGetValue(s.ActiveGift, out var gift)) gift.Cast();
        }

        private void OpenWheel()
        {
            wheelOpen = true;
            savedTimeScale = Time.timeScale;
            Time.timeScale = savedTimeScale * GiftsProfile3D.Default.wheelTimeScale;
            Core.Telemetry3D.Event("gift_wheel").Send();
        }

        private void CloseWheel()
        {
            if (!wheelOpen) return;
            wheelOpen = false;
            Time.timeScale = savedTimeScale;
            hovered = null;
        }

        /// <summary>Подсказка про Q — один раз, когда даров стало больше одного</summary>
        private void OnProgress()
        {
            var s = GameSession3D.Existing;
            var p = GiftsProfile3D.Default;
            if (s == null || s.Gifts.Count < 2 || s.HasFlag(p.switchHintFlag)) return;
            s.SetFlag(p.switchHintFlag);
            UI.SpeechView3D.Say(null, DialogueSet3D.Text(p.switchHintKey, "Q"));
        }

        // --- Колесо: дары по кругу (порядок — GiftsProfile3D), есть только полученные ----------

        public static List<string> WheelGifts(GameSession3D s, GiftsProfile3D p)
        {
            var list = new List<string>();
            foreach (var g in p.gifts) if (s.HasGift(g.id)) list.Add(g.id);
            foreach (var id in s.Gifts) if (!list.Contains(id)) list.Add(id);
            return list;
        }

        private static float Scale => Screen.height / 720f;

        private string Hovered(GameSession3D s, GiftsProfile3D p)
        {
            var view = UI.GiftWheelView3D.Current;
            if (view != null) return view.Pick();
            var list = WheelGifts(s, p);
            if (list.Count == 0 || Mouse.current == null) return null;
            var m = Mouse.current.position.ReadValue();
            var d = new Vector2(m.x - Screen.width * 0.5f, m.y - Screen.height * 0.5f) / Scale;
            if (d.magnitude < p.wheelDeadZone) return null;
            float a = Mathf.Repeat(Mathf.Atan2(d.x, d.y) * Mathf.Rad2Deg, 360f); // 0 — вверх, по часовой
            int i = Mathf.RoundToInt(a / (360f / list.Count)) % list.Count;
            return list[i];
        }
    }
}
