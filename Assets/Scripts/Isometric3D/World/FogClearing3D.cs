using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Местный круг тумана (M1a): алтарь и места силы, свеча героини, исцелённая поляна — туман слабее
    /// (factor &lt; 1, 0 — нет совсем); гнездо морока — гуще (factor &gt; 1). Внутри radius — полный factor,
    /// дальше за edge метров плавно переходит к обычному туману. Круги перемножаются.
    /// Считается только там, где нужно (у героини) — размер леса не влияет
    /// </summary>
    public class FogClearing3D : MonoBehaviour
    {
        [Tooltip("Множитель силы тумана внутри круга: 0 — ясно, 0,5 — вдвое слабее, 2 — гнездо, вдвое гуще")]
        [Min(0f)] public float factor = 0f;
        [Tooltip("Радиус полного действия, м")]
        [Min(0f)] public float radius = 4f;
        [Tooltip("Ширина плавного края, м")]
        [Min(0.01f)] public float edge = 2f;

        private static readonly List<FogClearing3D> all = new List<FogClearing3D>();
        public static IReadOnlyList<FogClearing3D> All => all;

        private void OnEnable() => all.Add(this);
        private void OnDisable() => all.Remove(this);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => all.Clear();

        /// <summary>Множитель в точке: factor внутри, 1 за краем</summary>
        public float FactorAt(Vector3 position)
        {
            var d = position - transform.position;
            d.y = 0f;
            float t = Mathf.SmoothStep(0f, 1f, (d.magnitude - radius) / edge);
            return Mathf.Lerp(factor, 1f, t);
        }

        private void OnDrawGizmosSelected()
        {
            Gizmos.color = factor <= 1f ? new Color(1f, 0.85f, 0.4f, 0.8f) : new Color(0.6f, 0.3f, 0.8f, 0.8f);
            DrawCircle(radius);
            Gizmos.color *= new Color(1f, 1f, 1f, 0.4f);
            DrawCircle(radius + edge);
        }

        private void DrawCircle(float r)
        {
            var c = transform.position;
            var prev = c + new Vector3(r, 0f, 0f);
            for (int i = 1; i <= 48; i++)
            {
                float a = i * Mathf.PI * 2f / 48f;
                var next = c + new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r);
                Gizmos.DrawLine(prev, next);
                prev = next;
            }
        }
    }
}
