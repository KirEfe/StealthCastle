using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Колесо даров (02 §16 п. 4, UI_GiftWheel): видно, пока зажата Q (Gifts3D.WheelOpen). Гнездо Wheel/Socket_i — i-й дар
    /// GiftsProfile3D.gifts; полученный — значок (серый, если маны не хватает) и точки цены, ненайденный — тёмное гнездо
    /// без названия (03 §5). Hover — дар под курсором; Wheel/Label и Wheel/LabelCost — его имя и цена.
    /// Pick — какой дар под курсором: ближайшее по углу полученное гнездо, мёртвая зона — GiftsProfile3D.wheelDeadZone
    /// </summary>
    public class GiftWheelView3D : HudView3D
    {
        public static GiftWheelView3D Current { get; private set; }

        private class Socket
        {
            public RectTransform root;
            public Image icon;
            public CanvasGroup hover;
            public Transform cost;
            public List<Transform> dots;
        }

        private readonly List<Socket> sockets = new List<Socket>();
        private RectTransform wheel;
        private TMPro.TMP_Text label;
        private List<Transform> labelDots;

        private void Awake()
        {
            Current = this;
            wheel = Part<RectTransform>("Wheel");
            foreach (var t in Numbered(wheel, "Socket_"))
            {
                var cost = Part(t, "Cost");
                sockets.Add(new Socket
                {
                    root = (RectTransform)t,
                    icon = Part<Image>(t, "Icon"),
                    hover = GroupOf(Part(t, "Hover")),
                    cost = cost,
                    dots = Numbered(cost, "Dot_"),
                });
            }
            label = Part<TMPro.TMP_Text>("Wheel/Label");
            labelDots = Numbered(Part("Wheel/LabelCost"), "Dot_");
        }

        private void OnDestroy() { if (Current == this) Current = null; }

        private void LateUpdate()
        {
            var s = S;
            var gifts = Gifts3D.Current;
            bool open = s != null && gifts != null && gifts.WheelOpen && !FullScreenCard;
            Show(open, true);
            if (!open) return;
            var all = GiftsProfile3D.Default.gifts;
            string hover = gifts.Hover;
            for (int i = 0; i < sockets.Count; i++)
            {
                var k = sockets[i];
                string id = i < all.Count ? all[i].id : null;
                bool have = id != null && s.HasGift(id);
                SetActive(k.cost, have);
                if (have) GiftsView3D.Fill(id, false, k.icon, null, k.dots, gifts);
                else SetSprite(k.icon, null);
                if (k.hover != null) k.hover.alpha = have && id == hover ? 1f : 0f;
            }
            bool named = !string.IsNullOrEmpty(hover);
            SetText(label, named ? GiftsProfile3D.Default.NameOf(hover) : "");
            int n = named ? P.CostDots(gifts.CostOf(hover)) : 0;
            for (int d = 0; d < labelDots.Count; d++) SetActive(labelDots[d], d < n);
        }

        /// <summary>Полученный дар, на который смотрит курсор от центра колеса; null — курсор в мёртвой зоне</summary>
        public string Pick()
        {
            var s = S;
            var mouse = UnityEngine.InputSystem.Mouse.current;
            if (s == null || mouse == null || wheel == null) return null;
            var cam = (Camera)null; // Overlay-холст
            Vector2 center = RectTransformUtility.WorldToScreenPoint(cam, wheel.position);
            Vector2 d = mouse.position.ReadValue() - center;
            if (d.magnitude * 720f / Screen.height < GiftsProfile3D.Default.wheelDeadZone) return null;
            var all = GiftsProfile3D.Default.gifts;
            string best = null;
            float bestAngle = float.MaxValue;
            for (int i = 0; i < sockets.Count && i < all.Count; i++)
            {
                if (!s.HasGift(all[i].id)) continue;
                Vector2 dir = RectTransformUtility.WorldToScreenPoint(cam, sockets[i].root.position) - center;
                float a = Vector2.Angle(d, dir);
                if (a < bestAngle) { bestAngle = a; best = all[i].id; }
            }
            return best;
        }
    }
}
