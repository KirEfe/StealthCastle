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

        [Header("Мана (§16 п. 1, 2)")]
        [Tooltip("UI_Mana: Liquid (Filled) = мана / максимум")]
        public GameObject mana;
        [Tooltip("UI_LowManaFog: альфа корня — туман по краям экрана, когда маны меньше FogProfile3D.lowManaFraction")]
        public GameObject lowManaFog;
        [Tooltip("В пробуждённом доме мана видна столько секунд после входа, потом гаснет")]
        [Min(0f)] public float manaHomeShowSeconds = 3f;
        [Tooltip("За сколько секунд элементы HUD появляются и гаснут (мана, свечи, дары, сумка)")]
        [Min(0.01f)] public float elementFadeSeconds = 0.4f;
        [Tooltip("Туман по краям при пустой мане (альфа). Порог — FogProfile3D.lowManaFraction")]
        [Range(0f, 1f)] public float lowManaFogMax = 0.85f;
        [Tooltip("За сколько секунд туман по краям догоняет нужную густоту")]
        [Min(0.01f)] public float lowManaFogFadeSeconds = 1f;

        [Header("Свечи (§16 п. 3)")]
        [Tooltip("UI_Candles: Count — запас, Burning — горящая (Body Filled = остаток, Flame — по остатку)")]
        public GameObject candles;

        [Header("Дары и колесо (§16 п. 4)")]
        [Tooltip("UI_Gifts: Gift_0, Gift_1 — полученные дары по порядку колеса (GiftsProfile3D)")]
        public GameObject gifts;
        [Tooltip("UI_GiftWheel: гнёзда Socket_0..7 по порядку GiftsProfile3D.gifts")]
        public GameObject giftWheel;
        [Tooltip("Значки даров: яркий и серый (маны не хватает)")]
        public List<GiftIcon> giftIcons = new List<GiftIcon>();
        [Tooltip("Точки цены: сколько порогов цена дара достигла (мана). Огонь 1 → одна точка, Земля 15 → две")]
        public float[] costDotThresholds = { 0.01f, 10f };

        [Header("Сутки (§16 п. 5)")]
        [Tooltip("UI_DayDial: Disc поворачивается под стрелкой рамки")]
        public GameObject dayDial;
        [Tooltip("Угол диска в полдень (солнце под стрелкой), °. На спрайте солнце слева — −90")]
        public float dayDialNoonAngle = -90f;
        [Tooltip("Направление поворота диска: −1 — по часовой (солнце уходит вправо к закату), 1 — против")]
        public float dayDialDirection = -1f;

        [Header("Задание (§16 п. 6)")]
        [Tooltip("UI_Quest: Portrait — дающий, Checks/Check_i/Tick — шаги, Step/Text — строка")]
        public GameObject quest;
        [Tooltip("Портреты дающих (QuestDef3D.giver / Step.giver)")]
        public List<Portrait> portraits = new List<Portrait>();

        [Header("Реплики (§16 п. 7)")]
        [Tooltip("UI_Speech: Speaker — имя, Line — реплика")]
        public GameObject speech;

        [Header("Сумка (§16 п. 9) и окна (В12)")]
        [Tooltip("UI_BagHud: Count/Text «занято/всего», Pickup «+N», Flash — отказ, BagFull/FullLabel — полна")]
        public GameObject bagHud;
        [Tooltip("UI_BagWindow: окно сумки (Tab)")]
        public GameObject bagWindow;
        [Tooltip("UI_ChestWindow: сундук и сумка рядом (E у сундука)")]
        public GameObject chestWindow;
        [Tooltip("UI_Slot: ячейка; код добавляет её в окно, если ячеек больше, чем в префабе")]
        public GameObject slot;
        [Tooltip("Значки ресурсов по ResourceKind3D — сумка, сундук, «+1»")]
        public List<ResourceIcon> resourceIcons = new List<ResourceIcon>();
        [Tooltip("«+N» над сумкой: появление, видно, угасание, с")]
        public Vector3 pickupTimes = new Vector3(0.15f, 0.7f, 0.3f);
        [Tooltip("Вспышка «поднять нельзя» (Flash), с")]
        [Min(0.05f)] public float refuseFlashSeconds = 0.5f;
        [Tooltip("Сумка видна вне дома, когда в ней что-то есть; после подбора дома — ещё столько секунд")]
        [Min(0f)] public float bagShowAfterPickupSeconds = 2.5f;
        [Tooltip("Строка «Вид — число» под ячейками окна (Hint): {0} — вид, {1} — число")]
        public string slotHintFormat = "{0} — {1}";
        [Tooltip("Строка счёта на сумке: {0} — занято ячеек, {1} — всего")]
        public string bagCountFormat = "{0}/{1}";

        [Header("Конец среза (К28, В15)")]
        [Tooltip("UI_EndCard: Page/Title, Body, Thanks, Btn_Home, Btn_Menu")]
        public GameObject endCard;
        [Tooltip("Порядок холста карточки конца: поверх затемнения (ScreenFade3D)")]
        public int endCardSortingOrder = 1100;
        [Tooltip("Медальон горит в конце: за сколько секунд разгорается")]
        [Min(0.01f)] public float burnFadeSeconds = 1.2f;
        [Tooltip("Пульс горения: насколько гаснет в провале и период, с")]
        [Range(0f, 1f)] public float burnPulseDepth = 0.25f;
        [Min(0.05f)] public float burnPulseSeconds = 1.1f;

        [Header("Затемнение (сон, «морок забирает», калитка, конец среза)")]
        [Tooltip("Порядок холста затемнения: поверх HUD и паузы")]
        public int fadeSortingOrder = 1000;
        [Tooltip("Размер подписи на чёрном, px холста")]
        public float fadeFontSize = 44f;
        public Color fadeTextColor = new Color(0.9f, 0.88f, 0.8f);
        [Tooltip("Шрифт подписи (пусто — шрифт TMP по умолчанию)")]
        public TMPro.TMP_FontAsset fadeFont;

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

        [System.Serializable]
        public class GiftIcon
        {
            [Tooltip("id дара (SliceKeys3D: fire, earth, …)")]
            public string giftId;
            public Sprite on;
            [Tooltip("Серый: маны не хватает")]
            public Sprite off;
        }

        [System.Serializable]
        public class Portrait
        {
            [Tooltip("Кто дал задание: leshy, rjabina, zemlyanika, medallion")]
            public string giver;
            public Sprite sprite;
        }

        [System.Serializable]
        public class ResourceIcon
        {
            public World.ResourceKind3D kind;
            public Sprite sprite;
        }

        public GiftIcon IconOf(string giftId) => giftIcons.Find(g => g != null && g.giftId == giftId);
        public Sprite PortraitOf(string giver) { var p = portraits.Find(x => x != null && x.giver == giver); return p != null ? p.sprite : null; }
        public Sprite IconOf(World.ResourceKind3D kind) { var r = resourceIcons.Find(x => x != null && x.kind == kind); return r != null ? r.sprite : null; }

        /// <summary>Сколько точек цены у дара с такой ценой</summary>
        public int CostDots(float cost)
        {
            int n = 0;
            foreach (var t in costDotThresholds) if (cost >= t) n++;
            return n;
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
