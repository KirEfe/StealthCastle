using UnityEngine;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Медальон рода (02 §16 п. 10, UI_Medallion): появляется с призыва Рябины (К24) — ветвь Рябины (Bloom) зацветает;
    /// у оврага (MedallionZone3D, К14) медальон теплеет (Warm, с пульсом). Без пролога ветвь цветёт сразу.
    /// В конце среза (К28, В15) медальон горит сильнее, чем у оврага: Burn (альфа 0 → 1 с пульсом), пока Burning.
    /// Загрузка с флагом — без анимации. Числа — HudProfile3D
    /// </summary>
    public class Medallion3D : MonoBehaviour
    {
        [Tooltip("Цветущая ветвь Рябины (альфа 0 → 1)")]
        [SerializeField] private CanvasGroup bloom;
        [Tooltip("Тёплое свечение (альфа 0 → 1)")]
        [SerializeField] private CanvasGroup warm;
        [Tooltip("Горение в конце среза (альфа 0 → 1 с пульсом). Пусто — ребёнок Burn")]
        [SerializeField] private CanvasGroup burn;
        [Tooltip("Что прятать, пока медальона нет (до призыва). Пусто — дочерние объекты")]
        [SerializeField] private CanvasGroup body;

        /// <summary>Конец среза: медальон горит (ставит World.SliceEnd3D)</summary>
        public static bool Burning { get; set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => Burning = false;

        private float bloomAlpha, warmAlpha, burnAlpha;

        private void Awake()
        {
            if (burn != null) return;
            var t = transform.Find("Burn");
            if (t == null) { Debug.LogWarning("[HUD] UI_Medallion: нет ребёнка Burn (07 §12) — в конце среза медальон не загорится"); return; }
            burn = t.GetComponent<CanvasGroup>();
            if (burn == null) burn = t.gameObject.AddComponent<CanvasGroup>();
        }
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
            burnAlpha = Mathf.MoveTowards(burnAlpha, Burning ? 1f : 0f, dt / p.burnFadeSeconds);
            float pulse = 1f - p.warmPulseDepth * (0.5f - 0.5f * Mathf.Cos(Time.unscaledTime * Mathf.PI * 2f / p.warmPulseSeconds));
            float burnPulse = 1f - p.burnPulseDepth * (0.5f - 0.5f * Mathf.Cos(Time.unscaledTime * Mathf.PI * 2f / p.burnPulseSeconds));
            SetAlpha(bloom, bloomAlpha);
            SetAlpha(warm, warmAlpha * pulse);
            SetAlpha(burn, burnAlpha * burnPulse);
            SetVisible(bloomed || hot || warmAlpha > 0f || burnAlpha > 0f);
        }

        private static void SetAlpha(CanvasGroup g, float a) { if (g != null) g.alpha = a; }

        private void SetVisible(bool on)
        {
            if (body != null) { body.alpha = on ? 1f : 0f; return; }
            foreach (Transform child in transform) if (child.gameObject.activeSelf != on) child.gameObject.SetActive(on);
        }
    }
}
