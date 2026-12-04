using UnityEngine;
using UnityEngine.Serialization;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Туман как правило игры (M1a, CONCEPT_WITCH_HOUSE «Туман», LEVEL_DESIGN_RULES «Туман: как работает»).
    /// Сила тумана в точке = общая сила (× спасённые Хранители) × ночь × местные круги (дом, FogClearing3D).
    /// Вне дома туман тянет ману пропорционально силе. Картинка тумана — отдельно (M1b).
    /// Активный профиль: Resources/FogProfile3D (Assets/Prefabs/Isometric3D/Resources/FogProfile3D.asset) —
    /// сам ассет, не копия: правки в инспекторе в Play mode применяются сразу и остаются.
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Fog Profile", fileName = "FogProfile3D")]
    public class FogProfile3D : ScriptableObject
    {
        [Header("Общая сила (одна на весь лес)")]
        [Tooltip("Сила тумана в начале игры. 1 — базовая")]
        [Min(0f)] public float baseStrength = 1f;
        [Tooltip("Ночью туман сильнее во столько раз")]
        [Min(0f)] public float nightMultiplier = 2f;
        [Tooltip("Каждый спасённый Хранитель умножает общую силу на это число: 0,85 — на 15 % слабее за Хранителя " +
                 "(3 Хранителя → 0,61 от начальной)")]
        [FormerlySerializedAs("savedSpiritFactor")]
        [Range(0f, 1f)] public float savedKeeperFactor = 0.85f;

        [Header("Мана")]
        [Tooltip("Сколько маны в секунду тянет туман силой 1 вне дома. Днём (сила 1) 0,6/с — запас 100 за ~2,8 мин: " +
                 "~68 с от калитки в одну сторону (L7, радиус вылазки); ночью (сила 2) 1,2/с, со светлячком +0,8/с")]
        [Min(0f)] public float manaDrainPerStrength = 0.6f; // L7: радиус вылазки — днём ~68 с от калитки в одну сторону (LEVEL_DESIGN_RULES, «Радиус вылазки»)

        [Header("Местные круги")]
        [Tooltip("Множитель силы на участке дома: 0 — туман не заходит (огонь дома отгоняет)")]
        [Range(0f, 1f)] public float homeFactor = 0f;
        [Tooltip("Плавный край тумана у забора участка, м (только вид): снаружи круга, во двор не заходит")]
        [Min(0f)] public float homeEdge = 3f;

        [Header("Участок до пробуждения дома (К29, 02 §3)")]
        [Tooltip("Сила тумана на участке, пока дом не пробуждён (искра в очаг), — доля лесной: 0,33 — треть, " +
                 "дневник и камин видны с 2–3 м. Вид и сила в механике")]
        [Range(0f, 1f)] public float asleepFactor = 0.33f;
        [Tooltip("Расход маны на участке до пробуждения — доля лесного (manaDrainPerStrength × общая сила × ночь). " +
                 "0,33 днём: 0,2/с, полная мана за ~8 мин — пролог (~42 с ходьбы и чтение) с большим запасом. Мана там не растёт")]
        [Range(0f, 1f)] public float asleepManaDrain = 0.33f;
        [Tooltip("Пробуждение: за столько секунд круг ясности расходится от центра участка до ограды")]
        [Min(0f)] public float awakenSeconds = 4f;

        /// <summary>Участок дома в одной сцене: круг внутри ограды или вся сцена</summary>
        [System.Serializable]
        public class HomePlot
        {
            public string scene;
            [Tooltip("Вся сцена — участок (дом-хаб): «дома» везде. Центр и радиус не нужны")]
            public bool wholeScene;
            [Tooltip("Объект сцены в центре участка (точное имя): сдвинут — участок едет с ним")]
            public string centerObject;
            [Tooltip("Радиус участка, м — по внутреннему краю ограды. Внутри — «дома»: мана копится (BalanceProfile3D.manaRegenHome), туман ×homeFactor, мороки не трогают, свеча не горит")]
            [Min(0f)] public float radius;
        }

        [Header("Участок дома — где «дома» (World3D.IsSafe)")]
        [Tooltip("По сцене. Сцены нет в списке — участка нет (везде лес). До пробуждения дома на участке слабый туман (asleepFactor)")]
        public HomePlot[] homePlots =
        {
            new HomePlot { scene = "Isometric3D_Z1_v2test", centerObject = "Fence (плетень по кругу)", radius = 14.2f },
            new HomePlot { scene = "Isometric3D_Home", centerObject = "Fence (плетень по кругу)", radius = 14.2f },
        };

        public HomePlot PlotFor(string scene)
        {
            if (homePlots != null)
                foreach (var plot in homePlots)
                    if (plot != null && plot.scene == scene) return plot;
            return null;
        }

        [Header("Вид (M1b): клочья тумана в мире")]
        public bool viewEnabled = true;
        // Материал клочьев (шейдер StealthCastle/FogParticle3D) и атлас форм (Texture Sheet Animation) — префаб FX_FogPuffs
        // (Assets/Prefabs/Isometric3D/FX)
        public Color dayColor = new Color(0.80f, 0.84f, 0.86f);
        public Color nightColor = new Color(0.26f, 0.31f, 0.40f);
        [Tooltip("Плотность одного клочка на силу тумана 1: плотность на экране = сила в механике (днём 1, ночью 2)")]
        [Range(0f, 1f)] public float alphaPerStrength = 0.38f;
        [Tooltip("Потолок плотности клочка — как бы ни был силён туман, мир читается")]
        [Range(0f, 1f)] public float maxAlpha = 0.6f;
        [Tooltip("Сколько клочьев живёт в поле при силе 1 (ночью — вдвое больше)")]
        [Min(0f)] public float countPerStrength = 200f;
        [Tooltip("Предел клочьев в поле")]
        [Min(1)] public int maxParticles = 450;

        [Header("Поле вокруг кадра")]
        [Tooltip("Размер поля по земле, м (x — поперёк камеры, y — вдоль): кадр 19 × 21 м + запас за краями")]
        public Vector2 fieldSize = new Vector2(44f, 38f);
        [Tooltip("Сдвиг центра поля от героини вперёд по камере, м: вверх по экрану видно дальше (15 м), вниз — 6 м")]
        public float fieldForward = 4.5f;
        [Tooltip("Высота клочка над землёй, м: от и до")]
        public Vector2 height = new Vector2(0.2f, 1.5f);
        [Tooltip("Размер клочка, м: от и до")]
        public Vector2 size = new Vector2(4f, 9f);
        [Tooltip("Жизнь клочка, с: от и до (появляется и тает плавно)")]
        public Vector2 lifetime = new Vector2(12f, 20f);
        [Tooltip("Вращение клочка, °/с (до)")]
        [Min(0f)] public float spin = 6f;
        [Tooltip("Мягкий край у земли, стволов и стен, м")]
        [Min(0.01f)] public float softDistance = 0.8f;
        [Tooltip("Насколько точечный свет (светлячок, огонь) подсвечивает туман")]
        [Min(0f)] public float lightGain = 0.5f;

        [Header("Пузырь ясности вокруг героини")]
        [Tooltip("Радиус, где клочья тают, м: ≥ зрение морока + 1 (правило Т1) — морока видно раньше, чем он тебя")]
        [Min(0f)] public float bubbleRadius = 5.5f;
        [Tooltip("Ширина края пузыря, м: за ним клочья полной плотности")]
        [Min(0.1f)] public float bubbleEdge = 4f;
        [Tooltip("Светлячок светит — пузырь больше на столько метров (размер пузыря = свет)")]
        [Min(0f)] public float fireflyBubbleBonus = 2f; // НЕ ИСПОЛЬЗУЕТСЯ с 2026-11-26: островок даёт свеча (WitchcraftProfile3D)
        [Tooltip("Ниже этой доли маны пузырь начинает сжиматься")]
        [Range(0f, 1f)] public float lowManaFraction = 0.3f;
        [Tooltip("Размер пузыря при нуле маны — доля обычного")]
        [Range(0f, 1f)] public float lowManaBubble = 0.45f;

        [Header("Ветер")]
        [Tooltip("Ветер, м/с (x — на восток, y — на север): клочья плывут")]
        public Vector2 wind = new Vector2(0.25f, 0.1f);
        [Tooltip("Каждый клочок плывёт со своей скоростью: ветер × (от и до)")]
        public Vector2 windJitter = new Vector2(0.7f, 1.3f);
        [Tooltip("Первое заполнение: клочья уже прожили такую долю жизни (от и до), чтобы не растаяли все разом")]
        public Vector2 startAge = new Vector2(0.25f, 0.95f);

        private static FogProfile3D active;

        /// <summary>Профиль по умолчанию — ассет из Resources; в редакторе создаётся, если его нет</summary>
        public static FogProfile3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<FogProfile3D>("FogProfile3D");
#if UNITY_EDITOR
                if (active == null)
                {
                    active = CreateInstance<FogProfile3D>();
                    const string path = "Assets/Prefabs/Isometric3D/Resources/FogProfile3D.asset";
                    UnityEditor.AssetDatabase.CreateAsset(active, path);
                    UnityEditor.AssetDatabase.SaveAssets();
                    Debug.Log("[FogProfile3D] Created " + path);
                }
#endif
                if (active == null)
                {
                    active = CreateInstance<FogProfile3D>();
                    active.name = "FogProfile3D (default, no asset)";
                }
                return active;
            }
        }
    }
}
