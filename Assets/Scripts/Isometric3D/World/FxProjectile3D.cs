using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Корень летящего эффекта (огненная искра). Полётом и попаданием управляет заклинание; этот компонент —
    /// только вид конца полёта: Release() гасит эффект красиво (частицы и шлейф догорают, свет тает, а не
    /// исчезают в один кадр) и при попадании ставит вспышку impactPrefab. Всё — в инспекторе префаба
    /// </summary>
    public class FxProjectile3D : MonoBehaviour
    {
        [Tooltip("Вспышка при попадании (свой префаб, сам себя удаляет)")]
        public GameObject impactPrefab;
        [Tooltip("Вспышка и тогда, когда искра просто догорела на излёте")]
        public bool impactOnExpire;
        [Tooltip("Сколько секунд догорают частицы и шлейф после конца полёта")]
        [Min(0f)] public float lingerSeconds = 0.6f;
        [Tooltip("Что спрятать сразу при конце полёта (например, яркое ядро)")]
        public GameObject[] hideOnRelease = new GameObject[0];

        public bool Released { get; private set; }

        /// <summary>Конец полёта: hit — попала во что-то (вспышка), иначе догорела</summary>
        public void Release(bool hit)
        {
            if (Released) return;
            Released = true;
            foreach (var go in hideOnRelease) if (go != null) go.SetActive(false);
            foreach (var ps in GetComponentsInChildren<ParticleSystem>()) ps.Stop(false, ParticleSystemStopBehavior.StopEmitting);
            foreach (var trail in GetComponentsInChildren<TrailRenderer>()) trail.emitting = false;
            foreach (var light in GetComponentsInChildren<FxLight3D>()) light.FadeOut(lingerSeconds);
            if ((hit || impactOnExpire) && impactPrefab != null)
                Instantiate(impactPrefab, transform.position, Quaternion.identity).name = impactPrefab.name;
            Destroy(gameObject, lingerSeconds);
        }
    }
}
