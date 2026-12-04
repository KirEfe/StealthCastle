using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Свеча, алтари, светлячок-проводник и первое заклинание (решения автора 2026-11-26, CONCEPT_WITCH_HOUSE «Туман»,
    /// «Светлячок», «Магия и бой»). Все числа — здесь, правятся в инспекторе вживую.
    /// Активный профиль: Resources/WitchcraftProfile3D (Assets/Prefabs/Isometric3D/Resources/WitchcraftProfile3D.asset).
    /// Настройки самого тумана — FogProfile3D (их не трогаем); отсюда туман берёт только размер островка у героини
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Witchcraft Profile", fileName = "WitchcraftProfile3D")]
    public class WitchcraftProfile3D : ScriptableObject
    {
        [System.Serializable]
        public class CandleTier
        {
            public string name = "Восковая свеча";
            [Tooltip("Открыт ли рецепт (пока — сразу доступна в запасе)")]
            public bool unlocked = true;
            [Tooltip("Радиус островка без тумана вокруг героини, м (за ним — плавный край из FogProfile3D)")]
            [Min(0f)] public float bubbleRadius = 5.5f;
            [Tooltip("Сколько секунд горит в руке")]
            [Min(1f)] public float burnSeconds = 180f;
            [Tooltip("Сколько таких свечей в запасе в начале игры")]
            [Min(0)] public int startStock = 5;
            public Color lightColor = new Color(1f, 0.72f, 0.4f);
            [Min(0f)] public float lightIntensity = 2.5f;
            [Tooltip("Дальность света, м")]
            [Min(0f)] public float lightRange = 7f;
        }

        [Header("Свеча в руке (F)")]
        [Tooltip("Виды свечей по силе: сильнее — шире островок и дольше горит. Берётся самая сильная из открытых, что есть в запасе")]
        public CandleTier[] tiers =
        {
            new CandleTier(),
            new CandleTier { name = "Медовая свеча", unlocked = false, bubbleRadius = 7.5f, burnSeconds = 240f, startStock = 0, lightIntensity = 3f, lightRange = 9f },
            new CandleTier { name = "Фонарь", unlocked = false, bubbleRadius = 10f, burnSeconds = 600f, startStock = 0, lightColor = new Color(1f, 0.8f, 0.55f), lightIntensity = 3.5f, lightRange = 12f },
        };
        [Tooltip("Островок без свечи, м: туман почти вплотную — видно на пару шагов")]
        [Min(0f)] public float noCandleBubbleRadius = 1.8f;
        [Tooltip("Как быстро островок растёт и сжимается, м/с")]
        [Min(0.1f)] public float bubbleChangeSpeed = 6f;
        [Tooltip("Горит ли свеча на участке дома (там тумана нет)")]
        public bool burnAtHome = false;
        [Tooltip("Выключено (К20): свечи делаются у камина. Включить — дома запас пополняется до стартового (отладка)")]
        public bool refillAtHome = false;
        [Tooltip("Где пламя относительно героини, м (вправо, вверх, вперёд)")]
        public Vector3 flameOffset = new Vector3(0.3f, 1.15f, 0.25f);
        [Tooltip("Мерцание света алтарей из сборки зоны: доля яркости (свет свечи и огня-префаба мерцает по FxLight3D в префабе)")]
        [Range(0f, 1f)] public float flicker = 0.15f;
        [Min(0f)] public float flickerSpeed = 7f;

        [Header("Алтари в лесу (E)")]
        [Tooltip("С какого расстояния алтарь откликается на E, м")]
        [Min(0.5f)] public float altarInteractRadius = 2.8f;
        [Tooltip("Высота своего огня над алтарём, м (если у модели алтаря нет своего света)")]
        [Min(0f)] public float altarFlameHeight = 1.1f;
        [Tooltip("Радиус островка без тумана у горящего алтаря, м (там туман не сжигает ману)")]
        [Min(0f)] public float altarClearRadius = 6f;
        [Tooltip("Плавный край островка, м")]
        [Min(0.01f)] public float altarClearEdge = 3f;
        [Tooltip("Восстановление маны у горящего алтаря, в секунду — передышка, не бустер")]
        [Min(0f)] public float altarManaRegen = 0.25f;
        [Tooltip("Свеча в алтаре горит во столько раз дольше, чем в руке")]
        [Min(0.1f)] public float altarBurnFactor = 5f;
        [Tooltip("Алтари в начале игры горят (иначе — пустые, нужна свеча)")]
        public bool altarsStartLit = false;
        [Header("Мороки гасят алтари, пока героини нет рядом")]
        [Tooltip("Героиня дальше этого — алтарь «без присмотра», м")]
        [Min(0f)] public float extinguishAwayDistance = 25f;
        [Tooltip("Сколько секунд без присмотра, прежде чем мороки могут погасить")]
        [Min(0f)] public float extinguishAfterSeconds = 60f;
        [Tooltip("Шанс погасить за минуту без присмотра (днём)")]
        [Range(0f, 1f)] public float extinguishChancePerMinute = 0.3f;
        [Tooltip("Как часто мороки «пробуют» погасить, с (шанс в минуту делится на попытки)")]
        [Min(0.5f)] public float extinguishRollSeconds = 5f;
        [Tooltip("Ночью мороки сильнее: шанс умножается")]
        [Min(0f)] public float extinguishNightMultiplier = 2f;

        [Header("Светлячок-проводник (G — дорога домой)")]
        [Tooltip("На сколько метров вперёд по дороге домой улетает светлячок")]
        [Min(1f)] public float guideDistance = 7f;
        [Tooltip("Сколько секунд показывает дорогу")]
        [Min(0.5f)] public float guideSeconds = 4f;
        [Tooltip("Насколько быстрее обычного он летит, когда ведёт")]
        [Min(0.1f)] public float guideSpeedup = 2f;

        public enum ThreadStyle
        {
            [InspectorName("Волнистая (текстура GuideThread_Strip)")] Wavy,
            [InspectorName("Прямая светящаяся нить")] StraightGlow,
            [InspectorName("Линия на земле")] GroundLine,
            [InspectorName("Огоньки-крошки")] Motes,
        }

        [Header("Нить светлячка к дому (вместе с G)")]
        [Tooltip("Вид подсказки пути")]
        public ThreadStyle threadStyle = ThreadStyle.StraightGlow;
        [Tooltip("Сколько метров нити на один повтор текстуры (больше — волна положе). 0 — по ширине × пропорции текстуры (растягивает и ширину)")]
        [Min(0f)] public float threadTileLength = 6f;
        [Tooltip("Прямая нить и линия на земле: ширина яркой сердцевины (доля ширины ленты)")]
        [Range(0.01f, 1f)] public float threadCoreWidth = 0.16f;
        [Tooltip("Прямая нить: как быстро гаснет свечение к краям (больше — уже ореол)")]
        [Min(0.1f)] public float threadGlowFalloff = 2.2f;
        public Color threadCoreColor = new Color(1f, 0.97f, 0.8f);
        public Color threadGlowColor = new Color(0.75f, 0.95f, 0.45f);
        [Tooltip("Прямая нить: бегущие по ней искорки — сколько на один повтор (0 — без них)")]
        [Min(0)] public int threadSparkles = 3;
        [Tooltip("Прямая нить: размер искорок (больше — мельче)")]
        [Min(1f)] public float threadSparkleSharpness = 40f;
        [Tooltip("Прямая нить: яркость ореола (сердцевина — всегда полная)")]
        [Range(0f, 1f)] public float threadGlowAlpha = 0.55f;
        [Tooltip("Линия на земле: ширина, м, и высота над землёй, м")]
        [Min(0.01f)] public float groundLineWidth = 0.7f;
        [Min(0f)] public float groundLineHeight = 0.06f;
        // Вид огоньков (атлас, кадры, мерцание) — префаб FX_GuideMote; вид ленты (текстура, смешивание, цвет и прозрачность) —
        // материал M_FX_GuideThread в префабе FX_GuideThread (Assets/Prefabs/Isometric3D/FX)
        [Tooltip("Огоньки-крошки: расстояние между огоньками, м")]
        [Min(0.2f)] public float motesSpacing = 1.2f;
        [Tooltip("Огоньки-крошки: размер, м")]
        [Min(0.01f)] public float motesSize = 0.6f;
        [Tooltip("Огоньки-крошки: скорость, с которой огоньки текут к дому, м/с")]
        public float motesFlow = 1.2f;
        [Tooltip("Ширина нити, м")]
        [Min(0.01f)] public float threadWidth = 0.45f;
        [Tooltip("Высота нити над землёй, м")]
        [Min(0f)] public float threadHeight = 0.6f;
        [Tooltip("Длина видимой нити от героини, м")]
        [Min(1f)] public float threadMaxLength = 40f;
        [Tooltip("Шаг точек нити, м (меньше — плавнее по рельефу)")]
        [Min(0.2f)] public float threadPointStep = 1.2f;
        [Tooltip("Как далеко искать навигационную сетку у героини и у цели, м")]
        [Min(0.5f)] public float threadNavSnap = 6f;
        [Tooltip("Как часто пересчитывать путь, пока нить видна, с")]
        [Min(0.05f)] public float threadRepathSeconds = 0.5f;
        [Tooltip("Скорость течения узора к дому (повторов текстуры в секунду)")]
        public float threadScroll = 0.6f;
        [Tooltip("Нить проявляется из-под ног героини на этой длине, м")]
        [Min(0.01f)] public float threadFadeIn = 1.5f;
        [Tooltip("Последняя доля длины нити тает вдали (0,25 — последняя четверть)")]
        [Range(0.01f, 1f)] public float threadFadeOut = 0.25f;
        [Tooltip("Появление и таяние нити, с")]
        [Min(0.05f)] public float threadFadeSeconds = 1.2f;

        // Огонь свечи и алтаря (атласы, размер, кадры, свет и его мерцание) — префабы FX_CandleFlame и FX_AltarFire
        // (Assets/Prefabs/Isometric3D/FX)

        [Header("Огненная искра — первое заклинание (ЛКМ)")]
        [Tooltip("Стоимость в мане")]
        [Min(0f)] public float fireManaCost = 8f;
        [Tooltip("Перезарядка, с")]
        [Min(0f)] public float fireCooldown = 0.6f;
        [Tooltip("Скорость искры, м/с")]
        [Min(0.1f)] public float fireSpeed = 14f;
        [Tooltip("Предел полёта, м, на всякий случай: обычно искра гаснет раньше — о преграду или за краем экрана (fireScreenMargin)")]
        [Min(0.5f)] public float fireRange = 40f;
        [Tooltip("Искра гаснет (со вспышкой), когда вылетела за край экрана дальше этой доли его ширины/высоты. 0 — ровно на краю")]
        [Min(0f)] public float fireScreenMargin = 0f;
        [Tooltip("Радиус попадания, м: в морока, алтарь, маяк, очаг")]
        [Min(0.05f)] public float fireHitRadius = 0.45f;
        [Tooltip("Искра гаснет о преграду (стена, столб, мебель), только если та ближе этого к её центру, м. Уже радиуса попадания: в тесном доме широкая искра гасла о кресло у огня раньше очага")]
        [Min(0.01f)] public float fireObstacleRadius = 0.2f;
        [Tooltip("Высота полёта над ступнями героини, м (уровень пояса); искра летит на ней параллельно земле")]
        [Min(0f)] public float fireHeight = 0.9f;
        [Tooltip("Искра появляется впереди героини на столько, м")]
        [Min(0f)] public float fireSpawnAhead = 0.4f;
        [Tooltip("При запуске героиня сразу поворачивается к цели и смотрит так столько секунд, даже на ходу (как в Diablo/Hades). 0 — только мгновенный поворот")]
        [Min(0f)] public float fireFaceSeconds = 0.3f;
        [Tooltip("Липкость прицела, м: курсор не на цели, но цель (морок, маяк, очаг, алтарь) ближе этого к точке на земле — искра летит в неё. 0 — выключено. Велико — искра «сама» выбирает цель, пропадает точность")]
        [Min(0f)] public float fireAimStickRadius = 0.5f;
        [Tooltip("Длина луча из камеры через курсор, м (точка даров — искры и корней)")]
        [Min(1f)] public float cursorRayDistance = 200f;

        [Header("Дар Земля: корни держат (К9, ЛКМ)")]
        [Tooltip("Цена корней, маны (дороже искры)")]
        [Min(0f)] public float earthRootsCost = 15f;
        [Tooltip("Перезарядка, с")]
        [Min(0f)] public float earthRootsCooldown = 1f;
        [Tooltip("Дальность от героини до точки под курсором, м")]
        [Min(0.5f)] public float earthRange = 11f;
        [Tooltip("Радиус круга корней, м")]
        [Min(0.1f)] public float earthRootsRadius = 2.5f;
        [Tooltip("Сколько секунд корни держат морока (хватает на 2–3 искры)")]
        [Min(0f)] public float earthRootsHold = 4f;
        // Вид корней — префаб FxLibrary3D.earthRoots, лоза на морока — earthRootsVine (визуал)
        [Tooltip("Под какое удержание, с, снят вид хватки (FX_EarthRoots, FX_EarthRootsVine). Другой earthRootsHold — вид ускоряется/замедляется сам (темп = это / earthRootsHold)")]
        [Min(0.1f)] public float earthFxBaseHold = 4f;
        [Tooltip("Под какой радиус, м, снято кольцо хватки (FX_EarthRoots). Другой earthRootsRadius — кольцо масштабируется сам (earthRootsRadius / это)")]
        [Min(0.1f)] public float earthFxBaseRadius = 2.5f;
        [Tooltip("Имя клипа отпускания в префабе лозы (FxLibrary3D.earthRootsVine): играет, если морок развеян раньше срока")]
        public string earthVineReleaseClip = "EarthRootsVine_Release";
        [Tooltip("Лоза ищет землю под мороком лучом сверху: от высоты морока + это, м, вниз на тройную длину")]
        [Min(0.5f)] public float earthVineGroundProbe = 4f;
        // Вид искры (ядро, пламя, угольки, шлейф, свет, вспышка попадания) — префаб FX_FireSpark (Assets/Prefabs/Isometric3D/FX)

        private static WitchcraftProfile3D active;

        /// <summary>Профиль по умолчанию — ассет из Resources; в редакторе создаётся, если его нет</summary>
        public static WitchcraftProfile3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<WitchcraftProfile3D>("WitchcraftProfile3D");
#if UNITY_EDITOR
                if (active == null)
                {
                    active = CreateInstance<WitchcraftProfile3D>();
                    const string path = "Assets/Prefabs/Isometric3D/Resources/WitchcraftProfile3D.asset";
                    UnityEditor.AssetDatabase.CreateAsset(active, path);
                    UnityEditor.AssetDatabase.SaveAssets();
                    Debug.Log("[WitchcraftProfile3D] Created " + path);
                }
#endif
                if (active == null)
                {
                    active = CreateInstance<WitchcraftProfile3D>();
                    active.name = "WitchcraftProfile3D (default, no asset)";
                }
                return active;
            }
        }

        /// <summary>Самая сильная открытая свеча, которая есть в запасе; -1 — нет ни одной</summary>
        public int BestTier(int[] stock)
        {
            for (int i = tiers.Length - 1; i >= 0; i--)
                if (tiers[i].unlocked && stock != null && i < stock.Length && stock[i] > 0) return i;
            return -1;
        }
    }
}
