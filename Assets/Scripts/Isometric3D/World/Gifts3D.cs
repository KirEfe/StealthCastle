using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Активный дар и его выбор (К11): ЛКМ применяет активный; зажатая Q — колесо даров (навёл мышью, отпустил — выбран),
    /// пока колесо открыто, время замедлено (GiftsProfile3D.wheelTimeScale); короткая Q — предыдущий дар; при одном даре Q молчит.
    /// Какие дары есть — GameSession3D (сохраняются). Колесо и строка активного дара здесь — ВРЕМЕННЫЙ OnGUI до нового HUD.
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
        private GUIStyle label, slot, slotOff, slotHover;
        private Texture2D dim;

        public bool WheelOpen => wheelOpen;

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
            SliceHud3D.Say(null, DialogueSet3D.Text(p.switchHintKey, "Q"));
        }

        // --- Колесо: дары по кругу (порядок — GiftsProfile3D), есть только полученные ----------

        private List<string> WheelGifts(GameSession3D s, GiftsProfile3D p)
        {
            var list = new List<string>();
            foreach (var g in p.gifts) if (s.HasGift(g.id)) list.Add(g.id);
            foreach (var id in s.Gifts) if (!list.Contains(id)) list.Add(id);
            return list;
        }

        private static float Scale => Screen.height / 720f;

        private string Hovered(GameSession3D s, GiftsProfile3D p)
        {
            var list = WheelGifts(s, p);
            if (list.Count == 0 || Mouse.current == null) return null;
            var m = Mouse.current.position.ReadValue();
            var d = new Vector2(m.x - Screen.width * 0.5f, m.y - Screen.height * 0.5f) / Scale;
            if (d.magnitude < p.wheelDeadZone) return null;
            float a = Mathf.Repeat(Mathf.Atan2(d.x, d.y) * Mathf.Rad2Deg, 360f); // 0 — вверх, по часовой
            int i = Mathf.RoundToInt(a / (360f / list.Count)) % list.Count;
            return list[i];
        }

        private void OnGUI()
        {
            var s = GameSession3D.Existing;
            if (s == null || UI.PageCard3D.IsOpen) return;
            var p = GiftsProfile3D.Default;
            float k = Scale;
            GUI.matrix = Matrix4x4.Scale(new Vector3(k, k, 1f));
            float w = Screen.width / k;
            if (label == null)
            {
                label = new GUIStyle(GUI.skin.label) { fontSize = 16, richText = true };
                slot = new GUIStyle(GUI.skin.box) { fontSize = 16, alignment = TextAnchor.MiddleCenter, wordWrap = true };
                slot.normal.textColor = Color.white;
                slotOff = new GUIStyle(slot); slotOff.normal.textColor = new Color(1f, 1f, 1f, 0.4f);
                slotHover = new GUIStyle(slot) { fontStyle = FontStyle.Bold }; slotHover.normal.textColor = new Color(1f, 0.85f, 0.4f);
                dim = new Texture2D(1, 1); dim.SetPixel(0, 0, new Color(0f, 0f, 0f, 0.45f)); dim.Apply();
            }
            var mana = Mana3D.Current;
            var world = World3D.Current;
            bool home = world != null && player != null && world.IsSafe(player.transform.position);
            // Активный дар и цена; серый — маны не хватает (02 §16, п. 4). Дома не показываем
            if (!home && s.ActiveGift != null && casters.TryGetValue(s.ActiveGift, out var active))
            {
                bool can = mana == null || mana.Value >= active.GiftCost;
                string color = can ? "#FFE2A0" : "#888888";
                GUI.Label(new Rect(18f, 720f - 64f, 420f, 28f), $"<color={color}>ЛКМ — {p.NameOf(s.ActiveGift)} ({active.GiftCost:0} маны)</color>", label);
            }
            if (wheelOpen)
            {
                GUI.DrawTexture(new Rect(0f, 0f, w, 720f), dim); // Мир замедлен — экран приглушён
                var list = WheelGifts(s, p);
                float r = 120f;
                for (int i = 0; i < list.Count; i++)
                {
                    float a = i * 2f * Mathf.PI / list.Count;
                    var c = new Vector2(w * 0.5f + Mathf.Sin(a) * r, 360f - Mathf.Cos(a) * r);
                    float cost = casters.TryGetValue(list[i], out var g) ? g.GiftCost : 0f;
                    bool can = mana == null || mana.Value >= cost;
                    var style = list[i] == hovered ? slotHover : can ? slot : slotOff;
                    GUI.Box(new Rect(c.x - 70f, c.y - 30f, 140f, 60f), $"{p.NameOf(list[i])}\n{cost:0} маны", style);
                }
            }
            GUI.matrix = Matrix4x4.identity;
        }
    }
}
