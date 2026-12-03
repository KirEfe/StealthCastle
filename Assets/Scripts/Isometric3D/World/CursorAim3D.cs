using UnityEngine;
using UnityEngine.InputSystem;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Точка под курсором для даров (общая для Огня и Земли): луч из камеры через курсор.
    /// Земля — первое попадание в слой Ground (пол дома — тоже Ground); мимо земли — плоскость на высоте героини.
    /// Цель искры — морок (не развеянный), алтарь, ISparkTarget3D на луче, даже за деревом; нет — ближайшая к точке
    /// на земле в радиусе «липкости». Числа — WitchcraftProfile3D (cursorRayDistance, fireAimStickRadius)
    /// </summary>
    public static class CursorAim3D
    {
        private static readonly RaycastHit[] rayHits = new RaycastHit[32];
        private static readonly Collider[] near = new Collider[32];

        private static bool CursorRay(out Ray ray)
        {
            var cam = Camera.main;
            var mouse = Mouse.current;
            ray = default;
            if (cam == null || mouse == null) return false;
            ray = cam.ScreenPointToRay(mouse.position.ReadValue());
            return true;
        }

        private static int GroundMask
        {
            get { int g = LayerMask.NameToLayer("Ground"); return g >= 0 ? 1 << g : ~0; }
        }

        /// <summary>Точка на земле под курсором; земли под лучом нет — плоскость на высоте from. Нет камеры или мыши — false</summary>
        public static bool GroundPoint(WitchcraftProfile3D p, Vector3 from, out Vector3 point)
        {
            point = from;
            if (!CursorRay(out var ray)) return false;
            if (Physics.Raycast(ray, out var hit, p.cursorRayDistance, GroundMask, QueryTriggerInteraction.Ignore)) { point = hit.point; return true; }
            if (new Plane(Vector3.up, from).Raycast(ray, out float enter)) { point = ray.GetPoint(enter); return true; }
            return false;
        }

        /// <summary>Не дальше range от from по горизонтали; высота точки сохраняется</summary>
        public static Vector3 ClampFlat(Vector3 from, Vector3 point, float range)
        {
            var flat = point - from; flat.y = 0f;
            if (flat.magnitude <= range) return point;
            return from + flat.normalized * range + Vector3.up * (point.y - from.y);
        }

        /// <summary>То, что зажигает или развеивает искра (как в FireSpell3D)</summary>
        public static bool IsSparkTarget(Collider c)
        {
            if (c == null) return false;
            var morok = c.GetComponentInParent<Morok3D>();
            if (morok != null) return !morok.Dispelled;
            return c.GetComponentInParent<Altar3D>() != null || c.GetComponentInParent<ISparkTarget3D>() != null;
        }

        /// <summary>
        /// Цель искры под курсором: сначала цели на луче (ближняя), потом ближайшая к ground в радиусе stick.
        /// aim — центр коллайдера цели (у маяка и очага это сфера попадания). ignore — сама героиня
        /// </summary>
        public static bool SparkTarget(WitchcraftProfile3D p, Vector3 ground, float stick, Transform ignore, out Vector3 aim)
        {
            aim = ground;
            if (CursorRay(out var ray))
            {
                int n = Physics.RaycastNonAlloc(ray, rayHits, p.cursorRayDistance, ~0, QueryTriggerInteraction.Collide);
                float best = float.MaxValue;
                for (int i = 0; i < n; i++)
                {
                    var c = rayHits[i].collider;
                    if (rayHits[i].distance >= best || (ignore != null && c.transform.IsChildOf(ignore)) || !IsSparkTarget(c)) continue;
                    best = rayHits[i].distance;
                    aim = c.bounds.center;
                }
                if (best < float.MaxValue) return true;
            }
            if (stick <= 0f) return false;
            // Липкость: столбик над точкой на земле до высоты полёта
            int m = Physics.OverlapCapsuleNonAlloc(ground, ground + Vector3.up * p.fireHeight, stick, near, ~0, QueryTriggerInteraction.Collide);
            float closest = float.MaxValue;
            bool found = false;
            for (int i = 0; i < m; i++)
            {
                var c = near[i];
                if ((ignore != null && c.transform.IsChildOf(ignore)) || !IsSparkTarget(c)) continue;
                var d = c.bounds.ClosestPoint(ground) - ground; d.y = 0f;
                if (d.sqrMagnitude >= closest) continue;
                closest = d.sqrMagnitude;
                aim = c.bounds.center;
                found = true;
            }
            return found;
        }
    }
}
