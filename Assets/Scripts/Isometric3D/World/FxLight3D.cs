using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Живой свет огня: мерцание шумом Перлина вокруг базовой яркости, плавное угасание, вспышка, которая гаснет
    /// сама (для попаданий). Стоит на объекте со светом в префабе эффекта; яркость, цвет и дальность — у самого Light,
    /// мерцание — здесь. Код игры может менять базовую яркость (свеча разной силы) через BaseIntensity
    /// </summary>
    [RequireComponent(typeof(Light))]
    public class FxLight3D : MonoBehaviour
    {
        [Tooltip("Размах мерцания: 0,15 — яркость ±15 %")]
        [Range(0f, 1f)] public float flicker = 0.15f;
        [Tooltip("Скорость мерцания")]
        [Min(0f)] public float flickerSpeed = 7f;
        [Tooltip("Вспышка: свет гаснет сам за столько секунд после появления (0 — горит, пока объект жив)")]
        [Min(0f)] public float fadeAfterSpawn;

        private Light lightSource;
        private float seed;
        private float fade = 1f;
        private float fadeSpeed;

        /// <summary>Яркость без мерцания (по умолчанию — из Light в префабе)</summary>
        public float BaseIntensity { get; set; }
        public Light Light => lightSource;

        private void Awake()
        {
            lightSource = GetComponent<Light>();
            BaseIntensity = lightSource.intensity;
            seed = Random.value * 100f;
            if (fadeAfterSpawn > 0f) fadeSpeed = 1f / fadeAfterSpawn;
        }

        /// <summary>Плавно погасить за seconds</summary>
        public void FadeOut(float seconds) => fadeSpeed = seconds > 0f ? 1f / seconds : 1000f;

        private void Update()
        {
            if (fadeSpeed > 0f) fade = Mathf.MoveTowards(fade, 0f, fadeSpeed * Time.deltaTime);
            float noise = Mathf.PerlinNoise(Time.time * flickerSpeed, seed) * 2f - 1f;
            lightSource.intensity = BaseIntensity * Mathf.Max(0f, 1f + flicker * noise) * fade;
        }
    }
}
