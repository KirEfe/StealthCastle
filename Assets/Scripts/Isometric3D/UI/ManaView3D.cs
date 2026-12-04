using UnityEngine;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Мана (02 §16 п. 1, UI_Mana): Liquid.fillAmount = мана / максимум. Видна вне дома и на участке спящего дома;
    /// в пробуждённом доме — HudProfile3D.manaHomeShowSeconds после входа (и после загрузки сцены), потом гаснет
    /// </summary>
    public class ManaView3D : HudView3D
    {
        private Image liquid;
        private float safeSince = -1f;

        private void Awake() => liquid = Part<Image>("Liquid");

        private void LateUpdate()
        {
            var mana = Mana3D.Current;
            if (mana == null || FullScreenCard) { Show(false, true); return; }
            if (liquid != null) liquid.fillAmount = mana.Fraction;
            bool safe = HeroineSafe;
            if (!safe) safeSince = -1f;
            else if (safeSince < 0f) safeSince = Time.unscaledTime;
            Show(!safe || Time.unscaledTime - safeSince < P.manaHomeShowSeconds);
        }
    }
}
