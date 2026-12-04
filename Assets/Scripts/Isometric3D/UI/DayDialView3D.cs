using UnityEngine;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Сутки (02 §16 п. 5, UI_DayDial): диск Disc поворачивается под стрелкой рамки. Положение в сутках: 0 — рассвет,
    /// ¼ — полдень, ½ — закат, ¾ — полночь; полдень — угол HudProfile3D.dayDialNoonAngle (на спрайте солнце слева, луна справа,
    /// поэтому при 0° под стрелкой граница дня и ночи, а полдень — −90°), направление — dayDialDirection. Виден всегда
    /// </summary>
    public class DayDialView3D : HudView3D
    {
        private RectTransform disc;

        private void Awake() => disc = Part<RectTransform>("Disc");

        private void LateUpdate()
        {
            var s = S;
            if (s == null || FullScreenCard) { Show(false, true); return; }
            float t = s.PhaseLength > 0f ? Mathf.Clamp01(s.Elapsed / s.PhaseLength) : 0f;
            float cycle = (s.IsNight ? 0.5f : 0f) + 0.5f * t; // 0 рассвет … 0,5 закат … 1 рассвет
            float angle = P.dayDialNoonAngle + P.dayDialDirection * 360f * (cycle - 0.25f);
            if (disc != null) disc.localEulerAngles = new Vector3(0f, 0f, Mathf.Repeat(angle + 180f, 360f) - 180f);
            Show(true);
        }
    }
}
