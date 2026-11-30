using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Общее для клочьев тумана (M1b): система частиц в мировом пространстве с плавным появлением и таянием,
    /// поиск земли под точкой, рождение клочка. Пользуются FogField3D (поле вокруг кадра) и FogPatch3D (ручные пятна)
    /// </summary>
    public static class FogParticles3D
    {
        private static readonly int AlphaScaleId = Shader.PropertyToID("_AlphaScale");
        private static int groundMask = -1;

        /// <summary>
        /// Система клочьев из префаба FX_FogPuffs (ссылка — FxLibrary3D): материал, атлас форм, прозрачность по жизни,
        /// сортировка — в префабе. Рождаем вручную (Emit), клочок остаётся там, где родился. null — префаба нет
        /// </summary>
        public static ParticleSystem Build(Transform parent, string name, int maxParticles)
        {
            var go = FxLibrary3D.Spawn(FxLibrary3D.Default.fogPuffs, "клочья тумана", parent, Vector3.zero, Quaternion.identity);
            if (go == null) return null;
            go.name = name;
            go.layer = LayerMask.NameToLayer("Ignore Raycast");
            go.transform.position = Vector3.zero;
            go.transform.rotation = Quaternion.identity;
            var system = go.GetComponent<ParticleSystem>();
            if (system == null) { Debug.LogWarning("[FogParticles3D] В префабе клочьев нет ParticleSystem"); Object.Destroy(go); return null; }
            var main = system.main;
            main.maxParticles = Mathf.Max(1, maxParticles);
            system.Play();
            return system;
        }

        /// <summary>Плотность клочьев этой системы относительно поля (1 — как поле)</summary>
        public static void SetAlphaScale(ParticleSystem system, MaterialPropertyBlock block, float scale)
        {
            var renderer = system.GetComponent<ParticleSystemRenderer>();
            renderer.GetPropertyBlock(block);
            block.SetFloat(AlphaScaleId, scale);
            renderer.SetPropertyBlock(block);
        }

        /// <summary>Высота земли под точкой: слой Ground, запасной — Terrain</summary>
        public static bool Ground(Vector3 point, out float height)
        {
            if (groundMask == -1) groundMask = LayerMask.GetMask("Ground");
            if (Physics.Raycast(new Vector3(point.x, point.y + 40f, point.z), Vector3.down, out var hit, 120f, groundMask, QueryTriggerInteraction.Ignore))
            {
                height = hit.point.y;
                return true;
            }
            var terrain = Terrain.activeTerrain;
            height = terrain != null ? terrain.SampleHeight(point) + terrain.transform.position.y : point.y;
            return true;
        }

        /// <summary>Клочок на земле в точке: высота, размер, жизнь, вращение — из профиля (или своих диапазонов)</summary>
        public static void Emit(ParticleSystem system, FogProfile3D p, Vector3 point, Vector2 height, Vector2 size)
        {
            if (!Ground(point, out float ground)) return;
            var emit = new ParticleSystem.EmitParams
            {
                position = new Vector3(point.x, ground + Random.Range(height.x, height.y), point.z),
                velocity = new Vector3(p.wind.x, 0f, p.wind.y) * Random.Range(p.windJitter.x, p.windJitter.y),
                startLifetime = Random.Range(p.lifetime.x, p.lifetime.y),
                startSize = Random.Range(size.x, size.y),
                rotation = Random.Range(0f, 360f),
                angularVelocity = Random.Range(-p.spin, p.spin),
                startColor = Color.white,
            };
            system.Emit(emit, 1);
        }

        /// <summary>Первое заполнение — клочья разного возраста, чтобы не растаяли все разом</summary>
        public static void ScatterAges(ParticleSystem system, FogProfile3D p)
        {
            var particles = new ParticleSystem.Particle[system.particleCount];
            int n = system.GetParticles(particles);
            for (int i = 0; i < n; i++)
                particles[i].remainingLifetime = Random.Range(p.startAge.x, p.startAge.y) * particles[i].startLifetime;
            system.SetParticles(particles, n);
        }

        public static float AverageLife(FogProfile3D p) => Mathf.Max(0.5f, (p.lifetime.x + p.lifetime.y) * 0.5f);
    }
}
