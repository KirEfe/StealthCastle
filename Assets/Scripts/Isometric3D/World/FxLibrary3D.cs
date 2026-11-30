using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Ссылки на префабы эффектов (Assets/Prefabs/Isometric3D/FX) для компонентов, которые игра добавляет сама
    /// (искра, свеча, алтарь, светлячок…): у такого компонента нет инспектора в сцене, поэтому ссылку он берёт отсюда.
    /// Здесь только ССЫЛКИ — весь вид (частицы, свет, материалы, размеры, цвета) настраивается в самих префабах,
    /// и правка префаба сразу действует везде. У компонента на префабе (страж, героиня) есть своё поле —
    /// заполненное, оно главнее этого списка.
    /// Активный список: Resources/FxLibrary3D (Assets/Prefabs/Isometric3D/Resources/FxLibrary3D.asset)
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/FX Library", fileName = "FxLibrary3D")]
    public class FxLibrary3D : ScriptableObject
    {
        [Header("Огонь")]
        [Tooltip("Огненная искра (ЛКМ): ядро, языки пламени, угольки, шлейф, свет. Корень — FxProjectile3D")]
        public GameObject fireSpark;
        [Tooltip("Пламя свечи: в руке героини и на точках Flame свечей и подсвечников")]
        public GameObject candleFlame;
        [Tooltip("Огонь алтаря")]
        public GameObject altarFire;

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

        [Header("Стелс")]
        [Tooltip("Конус зрения стража на полу (меш строится лучами в игре — вид и материал здесь)")]
        public GameObject visionCone;
        [Tooltip("Значок подозрения над стражем")]
        public GameObject suspicionIndicator;
        [Tooltip("Кольцо шума героини")]
        public GameObject noiseRing;
        [Tooltip("Материал подсветки предмета для маскировки (DisguisableProp3D), цвет задаёт предмет")]
        public Material propHighlight;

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

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => active = null;
    }
}
