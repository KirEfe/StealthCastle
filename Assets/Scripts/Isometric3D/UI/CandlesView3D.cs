using UnityEngine;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Свечи (02 §16 п. 3, UI_Candles): Count — свечей в запасе; Burning — горящая свеча (скрыта, если не горит),
    /// Burning/Body.fillAmount = остаток, якоря Burning/Flame по Y — тот же остаток. Видны вне дома
    /// </summary>
    public class CandlesView3D : HudView3D
    {
        private TMPro.TMP_Text count;
        private Transform burning;
        private Image body;
        private RectTransform flame;
        private float flameMinY, flameMaxY;

        private void Awake()
        {
            count = Part<TMPro.TMP_Text>("Count");
            burning = Part("Burning");
            body = Part<Image>("Burning/Body");
            flame = Part<RectTransform>("Burning/Flame");
            if (flame != null) { flameMinY = flame.anchorMin.y; flameMaxY = flame.anchorMax.y; }
        }

        private void LateUpdate()
        {
            var candle = Candle3D.Current;
            var s = S;
            if (candle == null || s == null || FullScreenCard) { Show(false, true); return; }
            SetText(count, candle.StockTotal.ToString());
            bool lit = candle.Burning;
            SetActive(burning, lit);
            if (lit)
            {
                var tiers = WitchcraftProfile3D.Default.tiers;
                float total = tiers.Length > 0 ? tiers[Mathf.Clamp(s.CandleTier, 0, tiers.Length - 1)].burnSeconds : 1f;
                float left = Mathf.Clamp01(s.CandleLeft / Mathf.Max(0.01f, total));
                if (body != null) body.fillAmount = left;
                if (flame != null)
                {
                    // Пламя опускается вместе с воском: якоря из префаба — «полная свеча», ниже — пропорционально остатку
                    float h = flameMaxY - flameMinY;
                    float y = Mathf.Lerp(0f, flameMinY, left);
                    flame.anchorMin = new Vector2(flame.anchorMin.x, y);
                    flame.anchorMax = new Vector2(flame.anchorMax.x, y + h);
                }
            }
            Show(!HeroineSafe);
        }
    }
}
