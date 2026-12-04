using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Ссылки на префабы эффектов (Assets/Prefabs/Isometric3D/FX) для компонентов, которые игра добавляет сама
    /// (искра, свеча, алтарь, светлячок…): у такого компонента нет инспектора в сцене, поэтому ссылку он берёт отсюда.
    /// Здесь только ССЫЛКИ — весь вид (частицы, свет, материалы, размеры, цвета) настраивается в самих префабах,
    /// и правка префаба сразу действует везде. У компонента на префабе (героиня, морок) есть своё поле —
    /// заполненное, оно главнее этого списка.
    /// Активный список: Resources/FxLibrary3D (Assets/Prefabs/Isometric3D/Resources/FxLibrary3D.asset)
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/FX Library", fileName = "FxLibrary3D")]
    public class FxLibrary3D : ScriptableObject
    {
        [Header("Огонь")]
        [Tooltip("Огненная искра (ЛКМ): ядро, языки пламени, угольки, шлейф, свет. Корень — FxProjectile3D")]
        public GameObject fireSpark;
        [Tooltip("Вспышка у героини в момент запуска искры (в мире, гаснет сама). Пусто — без вспышки")]
        public GameObject fireCast;
        [Tooltip("Пламя свечи: в руке героини и на точках Flame свечей и подсвечников")]
        public GameObject candleFlame;
        [Tooltip("Огонь алтаря")]
        public GameObject altarFire;
        [Tooltip("Огонь-маяк на лугу Лешего (К3, В3). Пусто — огонь алтаря")]
        public GameObject beaconFire;
        [Tooltip("Основание огня-маяка (чаша или столб): незажжённая форма в тумане (В3, Т4). Ставится на метки маяков всегда. Пусто — без основания")]
        public GameObject beaconBase;
        [Tooltip("Голос стаи Анчуток, когда заметила (К12): префаб с AudioSource (3D-звук) и самоудалением. Пусто — тихо")]
        public GameObject anchutkaVoice;
        [Tooltip("Замах анчутка (К12, В7): 3D-звук, ставится дочерним к бесёнку в начале Windup (звук летит с ним); одновременно не больше MorokiProfile3D.anchutka.windupVoiceMax. Звук подогнан под anchutka.windup — меняют замах, говорят визуалу. Пусто — тихо")]
        public GameObject anchutkaWindup;
        [Tooltip("Узелок с добычей (К13, В8): тёплый огонёк, виден сквозь туман. Пусто — узелок невидим, но берётся")]
        public GameObject bundle;
        [Tooltip("Дар Земля: корни вырываются и держат (К9, В5). Пусто — корней не видно, держание работает")]
        public GameObject earthRoots;
        [Tooltip("Дар Земля: лоза на одного пойманного морока (EarthVine3D) — на земле под ним. Клип отпускания (WitchcraftProfile3D.earthVineReleaseClip) — если морок развеян раньше срока. Пусто — без лоз")]
        public GameObject earthRootsVine;
        [Tooltip("Дар Земля: маны не хватило — корни вздрагивают (К9). Пусто — без вида")]
        public GameObject earthRootsFizzle;
        [Tooltip("Мост из корней (К10, В6): точка — дальний берег, мост вдоль +Z к ближнему; растёт по Z. Пусто — мост невидим, но ходить можно")]
        public GameObject rootBridge;
        [Tooltip("Корни, свисающие с дальнего края оврага до дара (С7). Ребёнок SliceProfile3D.Bridge.hintChild включается, пока даром Земля целятся в мост. Пусто — без вида")]
        public GameObject rootBridgeHanging;
        [Tooltip("Пыль и комья, пока мост растёт: только при живом росте, не при загрузке готового моста. Точка — дальний берег, +Z к ближнему; разовая (самоудаление). Пусто — без пыли")]
        public GameObject rootBridgeGrow;

        [Header("Кружение Лешего (К2, В2)")]
        [Tooltip("Листья кружат над туманом в центре круга кружения, пока оно не снято (LoopCircle3D). Снят под радиус SliceProfile3D.Circle.whirlFxBaseRadius. Пусто — без вида")]
        public GameObject loopWhirl;
        [Tooltip("Кружение снято: листья гаснут и ложатся (разовая, в центре круга). Пусто — без вида")]
        public GameObject loopWhirlStop;

        [Header("Пролог в доме (В13, В14; код — Prologue3D)")]
        [Tooltip("Огонь в очаге: вспыхивает от искры и горит всегда (К26). Ставится в мировую точку сокета камина (SliceProfile3D.prologue.hearthFlameSocket) с масштабом 1. Пусто — огонь алтаря")]
        public GameObject hearthFire;
        [Tooltip("Вспышка, когда искра попала в холодный очаг (разовая, с самоудалением; в той же точке, что огонь). Пусто — без вида")]
        public GameObject hearthIgnite;
        [Tooltip("Камин сделал свечи (К20): разовая, в точке огня очага (сокет HD-камина), масштаб 1. Пусто — без вида")]
        public GameObject candleMaking;
        [Tooltip("Холодный дом (пыль, холодный свет), пока очаг не зажжён. Ставится в начало координат сцены Home — дети в координатах сцены. Пусто — без вида")]
        public GameObject homeCold;
        [Tooltip("Тёплый дом (свет, звук очага), когда очаг горит (Д17). Ставится в начало координат сцены Home. Пусто — без вида")]
        public GameObject homeWarm;
        [Tooltip("Рябина-призрак: модель (Animator — по желанию). Встаёт у камней, идёт к камину, остаётся у метки места сестры. Пусто — заглушка SliceProfile3D.prologue.ghostPlaceholder")]
        public GameObject rjabinaGhost;
        [Tooltip("Вспышка у камней, когда Рябина встаёт (разовая, с самоудалением). Пусто — без вида")]
        public GameObject rjabinaRise;
        [Tooltip("Чары на нише камина, пока она закрыта (в точке и с поворотом метки ниши, масштаб 1). Пусто — огонёк нити (guideMote)")]
        public GameObject nicheCharm;
        [Tooltip("Чары спадают с ниши (разовая, с самоудалением). Пусто — без вида")]
        public GameObject nicheOpen;

        [Header("Подсказка действия")]
        [Tooltip("Подсветка «можно действовать» у предмета с подсказкой E, пока героиня рядом (InteractGlint3D). Корень — у низа предмета, масштаб = размер предмета (HudProfile3D.glint*). Пусто — без подсветки")]
        public GameObject interactGlint;

        [Header("Светлячок")]
        [Tooltip("Светлячок героини: ядро, ореол, шлейф, пылинки, вспышка, свет (Firefly3D)")]
        public GameObject firefly;
        [Tooltip("Нить светлячка к дому (GuideThread3D на корне)")]
        public GameObject guideThread;
        [Tooltip("Огонёк-крошка нити (вид нити «огоньки»)")]
        public GameObject guideMote;

        [Header("Туман")]
        [Tooltip("Система клочьев тумана (FogField3D, FogPatch3D)")]
        public GameObject fogPuffs;

        [Header("Мороки")]
        [Tooltip("Вид анчутка (пока заглушка из примитивов)")]
        public GameObject anchutkaVisual;
        [Tooltip("Клуб дыма, когда анчутка развеян")]
        public GameObject anchutkaDispel;

        [Header("Шум")]
        [Tooltip("Кольцо шума героини")]
        public GameObject noiseRing;
        // 2026-11-30: visionCone, suspicionIndicator (страж, Р12) и propHighlight (маскировка, Р13) удалены

        private static FxLibrary3D active;

        public static FxLibrary3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<FxLibrary3D>("FxLibrary3D");
                if (active == null)
                {
                    Debug.LogWarning("[FxLibrary3D] Resources/FxLibrary3D не найден — эффекты не появятся (меню StealthCastle/3D/FX/Create Missing FX Prefabs)");
                    active = CreateInstance<FxLibrary3D>();
                }
                return active;
            }
        }

        /// <summary>Своё поле компонента, иначе ссылка из списка</summary>
        public static GameObject Pick(GameObject own, GameObject fallback) => own != null ? own : fallback;

        private static readonly System.Collections.Generic.HashSet<string> warnedPlaceholders = new System.Collections.Generic.HashSet<string>();

        /// <summary>Префаб вида, а пока его нет — заглушка; предупреждение один раз за запуск на имя поля</summary>
        public static GameObject PickOrPlaceholder(GameObject own, GameObject placeholder, string field)
        {
            if (own != null) return own;
            if (warnedPlaceholders.Add(field))
                Debug.LogWarning($"[FX] FxLibrary3D.{field} не задан — {(placeholder != null ? "заглушка " + placeholder.name : "без вида")}");
            return placeholder;
        }

        /// <summary>Создать эффект из префаба; null — префаб не задан (пишет предупреждение один раз на имя)</summary>
        public static GameObject Spawn(GameObject prefab, string what, Transform parent, Vector3 localPosition, Quaternion localRotation)
        {
            if (prefab == null)
            {
                Debug.LogWarning($"[FX] Не задан префаб «{what}» (FxLibrary3D или поле компонента)");
                return null;
            }
            var go = Instantiate(prefab, parent, false);
            go.name = prefab.name;
            go.transform.localPosition = localPosition;
            go.transform.localRotation = localRotation;
            return go;
        }

        /// <summary>
        /// Подогнать эффект, снятый под другие числа профиля: scale — масштаб корня (частицы масштабируются по иерархии),
        /// speed — темп (клипы Animation, частицы, самоудаление). 1 — без изменений
        /// </summary>
        public static void Fit(GameObject go, float scale, float speed)
        {
            if (go == null) return;
            if (scale > 0f && !Mathf.Approximately(scale, 1f))
            {
                go.transform.localScale *= scale;
                foreach (var ps in go.GetComponentsInChildren<ParticleSystem>(true)) { var m = ps.main; m.scalingMode = ParticleSystemScalingMode.Hierarchy; }
            }
            if (speed <= 0f || Mathf.Approximately(speed, 1f)) return;
            foreach (var a in go.GetComponentsInChildren<Animation>(true))
                foreach (AnimationState st in a) st.speed = speed;
            foreach (var ps in go.GetComponentsInChildren<ParticleSystem>(true)) { var m = ps.main; m.simulationSpeed *= speed; }
            foreach (var d in go.GetComponentsInChildren<FxAutoDestroy3D>(true)) d.lifetime /= speed;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() { active = null; warnedPlaceholders.Clear(); }
    }
}
