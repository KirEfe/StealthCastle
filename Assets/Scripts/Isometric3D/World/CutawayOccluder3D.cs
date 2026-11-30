using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Помечает рендереры объекта (и детей) для WallCutaway3D: что-то, что может закрыть героиню от камеры.
    /// Дерево — крона растворяется целиком; дом — окно по форме тела, как у стен. Настройки — CutawayProfile3D.
    /// Материал должен быть на шейдере StealthCastle/OccluderLit. Стены WallBlock3D помечают себя сами.
    /// </summary>
    public class CutawayOccluder3D : MonoBehaviour
    {
        public enum Mode
        {
            [Tooltip("Дом (BoxCollider на корне) — окно, остальное — крона")] Auto,
            [Tooltip("Окно по форме тела, как у стен")] Window,
            [Tooltip("Растворяется целиком (дерево)")] Crown,
        }

        [Tooltip("Как открывается, когда закрывает героиню. Auto: дом (BoxCollider на корне) — окно, остальное (деревья) — крона целиком")]
        [SerializeField] private Mode mode = Mode.Auto;

        private void Awake()
        {
            bool crown = mode == Mode.Crown || (mode == Mode.Auto && GetComponent<BoxCollider>() == null);
            WallCutaway3D.MarkOccluder(gameObject, crown);
        }
    }
}
