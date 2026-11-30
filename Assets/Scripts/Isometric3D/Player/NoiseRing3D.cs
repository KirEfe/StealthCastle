using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Вид кольца шума (префаб FX_NoiseRing): LineRenderer на этом же объекте (толщина, материал), цвета ступеней
    /// и вспышка на шаге. Радиус и шаги считает PlayerNoise3D
    /// </summary>
    [RequireComponent(typeof(LineRenderer))]
    public class NoiseRing3D : MonoBehaviour
    {
        [Tooltip("Точек на круг")]
        [Range(8, 128)] public int segments = 48;
        public Color slowColor = new Color(0.55f, 0.8f, 1f);
        public Color walkColor = new Color(1f, 1f, 1f);
        public Color runColor = new Color(1f, 0.55f, 0.15f);
        [Tooltip("Прозрачность между шагами")]
        [Range(0f, 1f)] public float baseAlpha = 0.25f;
        [Tooltip("Добавка прозрачности во вспышке шага")]
        [Range(0f, 1f)] public float pulseAlpha = 0.55f;
        [Tooltip("Как быстро гаснет вспышка шага")]
        [Min(0f)] public float pulseDecay = 6f;
        [Tooltip("Как быстро радиус кольца догоняет новый, м/с")]
        [Min(0.1f)] public float radiusSpeed = 20f;

        public LineRenderer Line { get; private set; }

        private void Awake()
        {
            Line = GetComponent<LineRenderer>();
            Line.positionCount = segments;
            Line.enabled = false;
        }
    }
}
