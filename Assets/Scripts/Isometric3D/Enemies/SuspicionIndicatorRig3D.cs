using TMPro;
using UnityEngine;

namespace StealthCastle.Isometric3D.Enemies
{
    /// <summary>
    /// Части и цвета шкалы подозрения в префабе FX_SuspicionIndicator. Размеры квадов, материалы (очередь отрисовки
    /// фона, заливки и риски — по слоям, чтобы не мерцали), шрифт и обводка значка — в объектах префаба
    /// </summary>
    public class SuspicionIndicatorRig3D : MonoBehaviour
    {
        [Tooltip("Якорь заливки у левого края шкалы: растёт слева направо (масштаб X = подозрение 0…1)")]
        public Transform fillAnchor;
        [Tooltip("Заливка: её цвет меняется по состоянию")]
        public Renderer fill;
        [Tooltip("Риска порога проверки")]
        public Transform tick;
        [Tooltip("Значок «?» / «!» и причина")]
        public TMP_Text icon;
        [Tooltip("Ширина шкалы, м (как у заливки) — для места риски")]
        [Min(0.1f)] public float width = 1.3f;
        [Tooltip("Над головой стража, м")]
        public float aboveHead = 0.45f;
        [Tooltip("Подозрение растёт (как конус патруля)")]
        public Color riseColor = new Color(1f, 0.9f, 0.3f, 1f);
        [Tooltip("Проверяет (как конус тревоги)")]
        public Color checkColor = new Color(1f, 0.55f, 0.1f, 1f);
        [Tooltip("Погоня")]
        public Color chaseColor = new Color(1f, 0.15f, 0.1f, 1f);
    }
}
