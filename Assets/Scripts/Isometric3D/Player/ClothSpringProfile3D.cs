using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Настройки пружинных костей ткани (плащ героини). Правятся в инспекторе, в том числе в Play mode — сразу.
    /// Активный — Resources/ClothSpringProfile3D; своё — в поле profileOverride у ClothSpring3D
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Cloth Spring Profile", fileName = "ClothSpringProfile3D")]
    public class ClothSpringProfile3D : ScriptableObject
    {
        [Header("Кости")]
        [Tooltip("Префикс имён костей ткани в модели (цепочки: <префикс><цепочка>_<кость>)")]
        public string bonePrefix = "cape_";

        [Header("Движение")]
        [Tooltip("Возврат к позе покоя за кадр при 60 к/с (0 — болтается свободно, 1 — жёсткий)")]
        [Range(0f, 1f)] public float stiffness = 0.15f;
        [Tooltip("Жёсткость у корня больше, к низу — меньше: множитель для первой кости цепочки")]
        [Range(1f, 4f)] public float rootStiffnessMultiplier = 2f;
        [Tooltip("Гашение скорости за кадр при 60 к/с (0 — качается долго, 1 — без инерции)")]
        [Range(0f, 1f)] public float damping = 0.2f;
        [Tooltip("Тяга вниз, м/с²")]
        public float gravity = 4f;
        [Tooltip("Насколько ткань отстаёт при движении героини (0 — едет вместе с телом, 1 — полностью отстаёт)")]
        [Range(0f, 1f)] public float inertia = 0.35f;
        [Tooltip("Висеть вниз вопреки наклону тела (0 — держит форму относительно тела, 1 — всегда отвесно). " +
                 "Плащ на наклоне и на корточках свисает, а не торчит за спиной")]
        [Range(0f, 1f)] public float hangDown = 0f;
        [Tooltip("Наибольший угол отклонения кости от позы покоя, °")]
        [Range(0f, 120f)] public float maxAngle = 45f;
        [Tooltip("Скачок героини дальше этого (телепорт, возрождение), м — ткань ставится в покой")]
        public float resetDistance = 2f;

        [Header("Ведение костями тела (юбку — бёдра, пелерину — плечи)")]
        [Tooltip("Кости, за которыми идут корни цепочек, через запятую (пусто — не ведутся)")]
        public string followBones = "";
        [Tooltip("Доля поворота ведущей кости, которую повторяет цепочка (1 — целиком)")]
        [Range(0f, 1f)] public float followStrength = 0f;
        [Tooltip("Какие цепочки ведёт кость: 0 — только на её стороне (пелерина над плечом), 1 — все (юбка вокруг ног)")]
        [Range(0f, 1f)] public float followSpread = 1f;
        [Tooltip("Вести, только когда кость движется в сторону цепочки (колено вперёд — передняя часть юбки идёт за ним, задняя нет)")]
        public bool followOnlyTowardChain = false;
        [Tooltip("Нижние кости цепочки свисают к земле на эту долю (юбка с поднятого колена свисает вниз)")]
        [Range(0f, 1f)] public float childHangDown = 0f;

        [Header("Столкновения с телом (радиусы, м)")]
        [Tooltip("Толщина ткани: на столько кончик кости держится от тела")]
        public float clothThickness = 0.03f;
        public float hipsRadius = 0.14f;
        public float thighRadius = 0.09f;
        public float shinRadius = 0.07f;
        [Tooltip("Плечо и предплечье: руки не проходят сквозь край плаща")]
        public float armRadius = 0.06f;

        public static ClothSpringProfile3D Default
        {
            get
            {
                if (cached == null) cached = Resources.Load<ClothSpringProfile3D>("ClothSpringProfile3D");
                if (cached == null) cached = CreateInstance<ClothSpringProfile3D>();
                return cached;
            }
        }

        private static ClothSpringProfile3D cached;
    }
}
