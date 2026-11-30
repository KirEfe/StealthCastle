using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Кладовая — точка спасения из погони (ГДД, решение 2026-11-04): тупичок с дверью и кучей предметов.
    /// В погоне превратиться можно только внутри неё. Объём комнаты и сторона двери — для валидатора,
    /// генератора и механик погони (B4). Кусок не повёрнут, поэтому объём — оси мира.
    /// </summary>
    public class Closet3D : MonoBehaviour
    {
        [SerializeField] private Vector3 size = new Vector3(4f, 2.6f, 4f);
        [SerializeField] private ConnectionPoint3D.Dir doorSide = ConnectionPoint3D.Dir.West;

        public ConnectionPoint3D.Dir DoorSide => doorSide;

        public void Configure(Vector3 roomSize, ConnectionPoint3D.Dir door)
        {
            size = roomSize;
            doorSide = door;
        }

        /// <summary>Объём комнаты в мире (вместе с её стенами)</summary>
        public Bounds WorldBounds => new Bounds(transform.position + Vector3.up * size.y * 0.5f, size);

        public bool Contains(Vector3 position)
        {
            var b = WorldBounds;
            return position.x >= b.min.x && position.x <= b.max.x && position.z >= b.min.z && position.z <= b.max.z;
        }

        /// <summary>Середина проёма двери на полу</summary>
        public Vector3 DoorPoint
        {
            get
            {
                var dir = ConnectionPoint3D.DirectionToVector(doorSide);
                return transform.position + new Vector3(dir.x * size.x * 0.5f, 0f, dir.z * size.z * 0.5f);
            }
        }

        private void OnDrawGizmos()
        {
            Gizmos.color = new Color(1f, 0.7f, 0.2f, 0.6f);
            var b = WorldBounds;
            Gizmos.DrawWireCube(b.center, b.size);
            Gizmos.DrawSphere(DoorPoint + Vector3.up * 0.1f, 0.25f);
        }
    }
}
