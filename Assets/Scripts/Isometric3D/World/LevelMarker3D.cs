using UnityEngine;
using UnityEngine.Serialization;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Метка левел-дизайна на ручной сцене зоны (L10): что это за место по паспорту зоны.
    /// Ничего не делает в игре — по меткам работают валидатор правил и встройка логики (точки входа, алтари, ворота).
    /// </summary>
    public class LevelMarker3D : MonoBehaviour
    {
        public enum Kind
        {
            Landmark, Altar, KeeperPlace, Grave, Gate, Shortcut, Laz, Clearing, ViewPoint, MinorLandmark, Entry,
            Room, GhostPlace, Prologue, Window // Дом рода (L9): комната, место сестры, предмет пролога, окно сестры
            // Порядок не менять: в сценах kind хранится индексом. KeeperPlace (2) — место Хранителя леса, бывш. SpiritPlace
        }

        public Kind kind;
        [Tooltip("Номер точки в паспорте зоны (0 — без номера)")] public int id;
        [TextArea] public string note;
        [FormerlySerializedAs("protectedFromSpirits")]
        [Tooltip("Безопасное место: мороки держатся дальше 8,5 м (правило О5)")] public bool protectedFromMoroki;

        private void OnDrawGizmos()
        {
            Gizmos.color = kind switch
            {
                Kind.Altar => new Color(1f, 0.6f, 0.1f),
                Kind.Grave => Color.black,
                Kind.Gate or Kind.Shortcut or Kind.Laz => new Color(0.4f, 0.6f, 0.2f),
                Kind.Entry => Color.cyan,
                _ => Color.white,
            };
            Gizmos.DrawWireSphere(transform.position + Vector3.up * 0.5f, 1f);
        }
    }
}
