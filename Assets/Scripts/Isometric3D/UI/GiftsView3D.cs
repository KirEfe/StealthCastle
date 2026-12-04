using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Дары (02 §16 п. 4, UI_Gifts): медальоны Gift_0, Gift_1 — полученные дары по порядку колеса (GiftsProfile3D.gifts).
    /// Icon — яркий значок или серый (_Off), если маны не хватает (вместо строки «Не хватает маны»); Glow — активный дар;
    /// Cost/Dot_i — точки цены (HudProfile3D.costDotThresholds). Лишние медальоны скрыты. Виден вне дома, когда есть дар
    /// </summary>
    public class GiftsView3D : HudView3D
    {
        private class Medal
        {
            public Transform root;
            public Image icon;
            public CanvasGroup glow;
            public List<Transform> dots;
        }

        private readonly List<Medal> medals = new List<Medal>();

        private void Awake()
        {
            foreach (var t in Numbered(transform, "Gift_"))
                medals.Add(new Medal
                {
                    root = t,
                    icon = Part<Image>(t, "Icon"),
                    glow = GroupOf(Part(t, "Glow")),
                    dots = Numbered(Part(t, "Cost"), "Dot_"),
                });
            if (medals.Count == 0) Debug.LogWarning($"[HUD] {name}: нет Gift_0… (07 §12)");
        }

        private void LateUpdate()
        {
            var s = S;
            var gifts = Gifts3D.Current;
            if (s == null || gifts == null || FullScreenCard) { Show(false, true); return; }
            var list = Gifts3D.WheelGifts(s, GiftsProfile3D.Default);
            for (int i = 0; i < medals.Count; i++)
            {
                var m = medals[i];
                bool any = i < list.Count;
                SetActive(m.root, any);
                if (!any) continue;
                Fill(list[i], s.ActiveGift == list[i], m.icon, m.glow, m.dots, gifts);
            }
            Show(list.Count > 0 && !HeroineSafe);
        }

        /// <summary>Значок, свечение и точки цены одного дара (общая часть медальона и гнезда колеса)</summary>
        public static void Fill(string id, bool lit, Image icon, CanvasGroup glow, List<Transform> dots, Gifts3D gifts)
        {
            var p = P;
            var set = p.IconOf(id);
            bool can = gifts.Affordable(id);
            SetSprite(icon, set == null ? null : can || set.off == null ? set.on : set.off);
            if (set == null) WarnIcon(id);
            if (glow != null) glow.alpha = lit ? 1f : 0f;
            int n = p.CostDots(gifts.CostOf(id));
            for (int d = 0; d < dots.Count; d++) SetActive(dots[d], d < n);
        }

        private static readonly HashSet<string> warned = new HashSet<string>();

        private static void WarnIcon(string id)
        {
            if (warned.Add(id ?? "")) Debug.LogWarning($"[HUD] Нет значка дара «{id}» (HudProfile3D.giftIcons)");
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => warned.Clear();
    }
}
