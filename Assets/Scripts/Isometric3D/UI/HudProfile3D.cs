using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// HUD на префабах (02 §16, 06 §7.1): ссылки на UI-префабы (Prefabs/Isometric3D/UI) и числа показа.
    /// Вид (спрайты, шрифты, размеры, раскладка) — в самих префабах; здесь — когда и где их показывать.
    /// Новый элемент HUD: поле префаба здесь + компонент на префабе + строка в Hud3D.Build.
    /// Активный профиль: Resources/HudProfile3D
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/HUD Profile", fileName = "HudProfile3D")]
    public class HudProfile3D : ScriptableObject
    {
        [Header("Холст")]
        [Tooltip("Разрешение, под которое нарисованы префабы HUD (CanvasScaler)")]
        public Vector2 referenceResolution = new Vector2(1920f, 1080f);
        [Tooltip("0 — подгонять по ширине, 1 — по высоте")]
        [Range(0f, 1f)] public float matchWidthOrHeight = 1f;
        [Tooltip("Порядок холста HUD среди других холстов")]
        public int sortingOrder = 50;

        [Header("Подсказка действия (§16 п. 8) — плашка над предметом")]
        [Tooltip("UI_PromptPlate: корень — PromptPlate3D (клавиша Key + слово Plate/Text)")]
        public GameObject promptPlate;
        [Tooltip("Насколько выше верха предмета точка плашки, м")]
        public float plateLift = 0.25f;
        [Tooltip("Сдвиг плашки на экране от этой точки, px холста")]
        public Vector2 plateScreenOffset = new Vector2(0f, 8f);
        [Tooltip("Промежуток между плашками, когда действий несколько (камин: свечи и искра), px холста")]
        public float plateSpacing = 6f;
        [Tooltip("Клавиша, которая рисуется значком Key. Строка подсказки «E — открыть» → значок + «открыть»; другие клавиши («ЛКМ — …») — текстом целиком")]
        public string iconKey = "E";
        [Tooltip("Разделитель клавиши и слова в тексте подсказки (DialogueSet3D)")]
        public string keySeparator = " — ";

        [Header("Подсветка «можно действовать» (FxLibrary3D.interactGlint)")]
        [Tooltip("Масштаб корня = наибольший размер предмета по земле × это число")]
        [Min(0f)] public float glintSizeFactor = 1f;
        [Min(0f)] public float glintMinSize = 0.4f;
        [Min(0f)] public float glintMaxSize = 3f;
        [Tooltip("Размер, когда у предмета нет ни модели, ни коллайдера (круг камней), м")]
        [Min(0f)] public float glintFallbackSize = 1.5f;

        [Header("Медальон рода (§16 п. 10)")]
        [Tooltip("UI_Medallion: корень — Medallion3D (Dormant, Bloom, Warm)")]
        public GameObject medallion;
        [Tooltip("За сколько секунд зацветает ветвь Рябины после призыва (К24)")]
        [Min(0.01f)] public float bloomFadeSeconds = 2f;
        [Tooltip("За сколько секунд медальон теплеет у оврага и остывает (К14)")]
        [Min(0.01f)] public float warmFadeSeconds = 0.6f;
        [Tooltip("Тепло пульсирует: насколько гаснет в провале (0 — ровно)")]
        [Range(0f, 1f)] public float warmPulseDepth = 0.3f;
        [Tooltip("Период пульса тепла, с")]
        [Min(0.05f)] public float warmPulseSeconds = 1.6f;

        [Header("Карточка страницы (§16 п. 11)")]
        [Tooltip("Карточка по дару страницы (giftId из SliceKeys3D: fire, earth). Нет своей — первая в списке (предупреждение)")]
        public List<PageCardEntry> pageCards = new List<PageCardEntry>();
        [Tooltip("Порядок карточки среди холстов: выше остального HUD (часы — 100)")]
        public int cardSortingOrder = 200;
        [Tooltip("Подпись под текстом: {0} — кто пишет")]
        public string whoFormat = "— {0}";

        [System.Serializable]
        public class PageCardEntry
        {
            public string giftId;
            [Tooltip("UI_PageCard_*: корень — PageCard3D (Title, Body, Who, Gift)")]
            public GameObject prefab;
        }

        public GameObject PageCardFor(string giftId)
        {
            foreach (var e in pageCards) if (e != null && e.prefab != null && e.giftId == giftId) return e.prefab;
            foreach (var e in pageCards)
                if (e != null && e.prefab != null)
                {
                    if (warnedCards.Add(giftId ?? "")) Debug.LogWarning($"[HUD] Нет карточки страницы для дара «{giftId}» — показываю {e.prefab.name} (HudProfile3D.pageCards)");
                    return e.prefab;
                }
            return null;
        }

        private static HudProfile3D active;
        private static readonly HashSet<string> warnedCards = new HashSet<string>();

        public static HudProfile3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<HudProfile3D>("HudProfile3D");
                if (active == null)
                {
                    Debug.LogWarning("[HUD] Resources/HudProfile3D не найден — HUD на префабах не появится");
                    active = CreateInstance<HudProfile3D>();
                }
                return active;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() { active = null; warnedCards.Clear(); }
    }
}
