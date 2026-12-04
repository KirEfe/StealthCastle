using UnityEngine;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Мало маны (02 §16 п. 2, UI_LowManaFog): края экрана заволакивает, когда мана ниже FogProfile3D.lowManaFraction;
    /// густота растёт к пустой мане, до HudProfile3D.lowManaFogMax. Дома тумана нет
    /// </summary>
    public class LowManaFogView3D : HudView3D
    {
        private CanvasGroup group;
        private float alpha;

        private void Awake()
        {
            group = GroupOf(transform);
            group.blocksRaycasts = false;
            group.interactable = false;
            group.alpha = 0f;
        }

        private void LateUpdate()
        {
            var mana = Mana3D.Current;
            float low = FogProfile3D.Default.lowManaFraction;
            float target = 0f;
            if (mana != null && low > 0f && mana.Fraction < low && !HeroineSafe && !FullScreenCard)
                target = P.lowManaFogMax * (1f - mana.Fraction / low);
            alpha = Mathf.MoveTowards(alpha, target, Time.unscaledDeltaTime / P.lowManaFogFadeSeconds);
            group.alpha = alpha;
        }
    }
}
