using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Настройки «окна» в том, что закрывает героиню (WallCutaway3D, шейдер StealthCastle/OccluderLit).
    /// Два режима: стены и дома — окно по форме тела; деревья — крона растворяется целиком (CutawayOccluder3D.Mode).
    /// Активный профиль: Resources/CutawayProfile3D (Assets/Prefabs/Isometric3D/Resources/CutawayProfile3D.asset) —
    /// сам ассет, не копия: правки в инспекторе в Play mode применяются сразу и остаются.
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Cutaway Profile", fileName = "CutawayProfile3D")]
    public class CutawayProfile3D : ScriptableObject
    {
        [Header("Стены и дома: окно по форме тела")]
        [Tooltip("От оси тела до края окна, м")]
        [Min(0f)] public float windowHalfWidth = 0.9f;
        [Tooltip("Растворение по краю окна, м")]
        [Min(0.01f)] public float softEdge = 0.4f;
        [Tooltip("От груди до ног (низ окна), м")]
        [Min(0f)] public float feetBelow = 1.0f;
        [Tooltip("От груди до макушки (верх окна, с запасом), м")]
        [Min(0f)] public float headAbove = 0.8f;
        [Tooltip("Цоколь: ниже этой высоты от ног героини стены не режутся, м")]
        [Min(0f)] public float plinthHeight = 0.5f;
        [Tooltip("Грудь над ногами — центр окна, м")]
        [Min(0f)] public float chestHeight = 1f;
        [Tooltip("Насколько ближе к камере (по полу) начинается срез, м")]
        public float frontMargin = 0.1f;
        [Tooltip("Радиус нетронутого угла стены или дома, м (там героиню показывает силуэт)")]
        [Min(0f)] public float cornerKeep = 0.7f;
        [Tooltip("Мягкость края у угла, м")]
        [Min(0f)] public float cornerSoft = 0.3f;
        [Tooltip("Скорость открытия окна, 1/с: 5 — за 0,2 с")]
        [Min(0.1f)] public float fadeSpeed = 5f;
        [Tooltip("Сколько держать окно открытым после того, как стена перестала мешать, с")]
        [Min(0f)] public float holdTime = 0.3f;

        [Header("Деревья: крона растворяется целиком")]
        [Tooltip("Сколько кроны остаётся видно, когда она закрывает героиню: 0 — исчезает совсем, 1 — не растворяется")]
        [Range(0f, 1f)] public float crownMinOpacity = 0.25f;
        [Tooltip("Скорость растворения кроны, 1/с: 3 — за ~0,35 с")]
        [Min(0.1f)] public float crownFadeOutSpeed = 3f;
        [Tooltip("Скорость возвращения кроны, 1/с: 1,5 — за ~0,7 с (медленнее — не мигает, когда героиня ходит по краю)")]
        [Min(0.1f)] public float crownFadeInSpeed = 1.5f;
        [Tooltip("Сколько держать крону растворённой после того, как перестала мешать, с")]
        [Min(0f)] public float crownHoldTime = 0.6f;
        [Tooltip("Запас вокруг кроны при проверке «закрывает ли», м: больше — крона растворяется раньше, чем коснётся героини")]
        [Min(0f)] public float crownRadius = 0f;
        [Tooltip("Точность формы кроны: крона делится на N×N столбиков (от низа до верха вершин модели в каждом). " +
                 "Больше — точнее по краю, но дольше первая проверка дерева. Нужен Read/Write у модели (меню Apply Wall Cut Shader to Materials)")]
        [Range(2, 32)] public int crownGridCells = 16;
        [Tooltip("Только для моделей без Read/Write: крона — эллипсоид в габарите, ширина — доля ширины габарита")]
        [Range(0.3f, 1.2f)] public float crownWidth = 0.85f;
        [Tooltip("Где начинается крона — доля высоты дерева от земли. Лучи проверяют эллипсоид от этой высоты до макушки; " +
                 "ствол ниже не считается (он тонкий, героиню за ним показывает силуэт)")]
        [Range(0f, 0.9f)] public float crownStart = 0.25f;
        [Tooltip("Низ ствола не растворяется: столько метров от земли у дерева, чтобы было видно, где оно стоит")]
        [Min(0f)] public float trunkKeep = 1.2f;
        [Tooltip("Переход от целого ствола к растворённой кроне, м")]
        [Min(0.01f)] public float trunkKeepSoft = 1f;

        [Header("Общее")]
        [Tooltip("Объекты дальше от героини не проверяются, м")]
        [Min(1f)] public float probeRange = 30f;

        [Header("Лучи-зонды к телу героини")]
        [Tooltip("Зонды плеч в стороны от груди, м")]
        [Min(0f)] public float probeShoulder = 0.28f;
        [Tooltip("Высоты зондов от ступней: щиколотки, колени, голова, м")]
        public float probeAnkle = 0.15f, probeKnee = 0.6f, probeHead = 1.6f;
        [Tooltip("Зонды плеч выше груди на столько, м")]
        public float probeShoulderLift = 0.2f;
        [Tooltip("Габарит, в котором стоит сама героиня, не считаем «перед»: луч короче на столько, м")]
        [Min(0f)] public float probeSelfMargin = 0.15f;
        [Tooltip("Угол стены: соседняя поперечная стена ищется с запасом, м")]
        [Min(0f)] public float cornerSearchExpand = 0.7f;
        [Tooltip("Поиск камеры и героини, пока их нет: раз в столько секунд")]
        [Min(0.05f)] public float targetSearchInterval = 0.5f;

        private static CutawayProfile3D active;

        /// <summary>Профиль по умолчанию — ассет из Resources; в редакторе создаётся, если его нет</summary>
        public static CutawayProfile3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<CutawayProfile3D>("CutawayProfile3D");
#if UNITY_EDITOR
                if (active == null)
                {
                    active = CreateInstance<CutawayProfile3D>();
                    const string path = "Assets/Prefabs/Isometric3D/Resources/CutawayProfile3D.asset";
                    UnityEditor.AssetDatabase.CreateAsset(active, path);
                    UnityEditor.AssetDatabase.SaveAssets();
                    Debug.Log("[CutawayProfile3D] Created " + path);
                }
#endif
                if (active == null)
                {
                    active = CreateInstance<CutawayProfile3D>();
                    active.name = "CutawayProfile3D (default, no asset)";
                }
                return active;
            }
        }
    }
}
