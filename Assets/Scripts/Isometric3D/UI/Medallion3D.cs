using UnityEngine;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Медальон рода (02 §16 п. 10, UI_Medallion): появляется с призыва Рябины (К24) — ветвь Рябины (Bloom) зацветает;
    /// у оврага (MedallionZone3D, К14) медальон теплеет (Warm, с пульсом). Без пролога ветвь цветёт сразу.
    /// Загрузка с флагом — без анимации. Числа — HudProfile3D
    /// </summary>
    public class Medallion3D : MonoBehaviour
    {
        [Tooltip("Цветущая ветвь Рябины (альфа 0 → 1)")]
        [SerializeField] private CanvasGroup bloom;
        [Tooltip("Тёплое свечение (альфа 0 → 1)")]
        [SerializeField] private CanvasGroup warm;
        [Tooltip("Что прятать, пока медальона нет (до призыва). Пусто — дочерние объекты")]
        [SerializeField] private CanvasGroup body;

        private float bloomAlpha, warmAlpha;
        private bool started;

        private static bool Bloomed
        {
            get
            {
                var s = GameSession3D.Existing;
                return s != null && (s.HasFlag(SliceKeys3D.PrologueRjabina) || !SliceProfile3D.Default.prologue.enabled);
            }
        }

        private void LateUpdate()
        {
            var p = HudProfile3D.Default;
            bool bloomed = Bloomed, hot = MedallionZone3D.Warm;
            float dt = Time.unscaledDeltaTime;
            if (!started) { started = true; bloomAlpha = bloomed ? 1f : 0f; }
            bloomAlpha = Mathf.MoveTowards(bloomAlpha, bloomed ? 1f : 0f, dt / p.bloomFadeSeconds);
            warmAlpha = Mathf.MoveTowards(warmAlpha, hot ? 1f : 0f, dt / p.warmFadeSeconds);
            float pulse = 1f - p.warmPulseDepth * (0.5f - 0.5f * Mathf.Cos(Time.unscaledTime * Mathf.PI * 2f / p.warmPulseSeconds));
            SetAlpha(bloom, bloomAlpha);
            SetAlpha(warm, warmAlpha * pulse);
            SetVisible(bloomed || hot || warmAlpha > 0f);
        }

        private static void SetAlpha(CanvasGroup g, float a) { if (g != null) g.alpha = a; }

        private void SetVisible(bool on)
        {
            if (body != null) { body.alpha = on ? 1f : 0f; return; }
            foreach (Transform child in transform) if (child.gameObject.activeSelf != on) child.gameObject.SetActive(on);
        }
    }
}
