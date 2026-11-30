using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Туманное пятно (M1b) — ставится руками в локацию: ложбина, овраг, река, у стены тумана. Гуще поля и ниже —
    /// туман рассказывает о месте (в низинах лежит, на бугре реже). Прямоугольник size по земле (поворот — у объекта);
    /// клочья рождаются на земле внутри, тем же шейдером, что и поле (FogField3D), и так же зависят от силы тумана:
    /// ночью гуще, после спасённых духов реже, выключен вид в профиле — пятна тоже нет. Работает, только когда
    /// героиня близко (activeDistance) — пятен в локации может быть много.
    /// Только вид: чтобы пятно ещё и тянуло ману сильнее (гнездо морока), рядом — FogClearing3D с factor &gt; 1.
    /// Префаб: Assets/Prefabs/Isometric3D/World/FogPatch.prefab
    /// </summary>
    public class FogPatch3D : MonoBehaviour
    {
        [Tooltip("Размер пятна по земле, м (x — вправо, y — вперёд по объекту)")]
        public Vector2 size = new Vector2(16f, 12f);
        [Tooltip("Клочьев на 100 м² при силе тумана 1. Поле вокруг кадра — около 12")]
        [Min(0f)] public float density = 24f;
        [Tooltip("Плотность клочка относительно поля: 1 — как поле, 1,5 — гуще")]
        [Range(0f, 3f)] public float alphaScale = 1.4f;
        [Tooltip("Высота клочка над землёй, м: от и до. Ниже поля — туман лежит в низине")]
        public Vector2 height = new Vector2(0.05f, 0.9f);
        [Tooltip("Размер клочка, м: от и до")]
        public Vector2 puffSize = new Vector2(4f, 8f);
        [Tooltip("Пятно живёт, только если героиня ближе этого к его краю, м (кадр — до 15 м вперёд)")]
        [Min(0f)] public float activeDistance = 30f;
        [Tooltip("Предел клочьев в пятне")]
        [Min(1)] public int maxParticles = 220;

        private ParticleSystem system;
        private MaterialPropertyBlock block;
        private Transform player;
        private float toEmit;
        private bool active;

        public int Count => system != null ? system.particleCount : 0;
        public bool Active => active;

        private void Start()
        {
            system = FogParticles3D.Build(transform, "FogPatch particles", maxParticles);
            if (system == null) { enabled = false; return; }
            block = new MaterialPropertyBlock();
            var hero = FindFirstObjectByType<Player.PlayerController3D>();
            player = hero != null ? hero.transform : null;
        }

        private void LateUpdate()
        {
            if (system == null) return;
            var p = FogProfile3D.Default;
            var main = system.main;
            if (main.maxParticles != maxParticles) main.maxParticles = maxParticles;
            FogParticles3D.SetAlphaScale(system, block, alphaScale);

            bool near = p.viewEnabled && player != null && DistanceToEdge(player.position) <= activeDistance;
            if (!near)
            {
                active = false; // Клочья дотают сами
                return;
            }
            float strength = Fog3D.Global * Fog3D.PhaseFactor;
            float target = Mathf.Min(maxParticles, density * size.x * size.y / 100f * strength);
            if (!active)
            {
                // Героиня подошла: пятно сразу полное (его край ещё за кадром)
                active = true;
                Spawn(p, Mathf.RoundToInt(target) - system.particleCount);
                FogParticles3D.ScatterAges(system, p);
                return;
            }
            toEmit += target / FogParticles3D.AverageLife(p) * Time.deltaTime;
            int n = Mathf.FloorToInt(toEmit);
            if (n > 0)
            {
                toEmit -= n;
                Spawn(p, Mathf.Min(n, maxParticles - system.particleCount));
            }
        }

        private void Spawn(FogProfile3D p, int count)
        {
            for (int i = 0; i < count; i++)
            {
                var local = new Vector3(Random.Range(-0.5f, 0.5f) * size.x, 0f, Random.Range(-0.5f, 0.5f) * size.y);
                var point = transform.position + Yaw * local; // Масштаб объекта не влияет — размер только в size
                if (Fog3D.LocalFactor(point) < Random.value) continue; // Дом и круги ясности
                FogParticles3D.Emit(system, p, point, height, puffSize);
            }
        }

        /// <summary>Расстояние по земле от точки до края пятна (0 — внутри)</summary>
        public float DistanceToEdge(Vector3 world)
        {
            var local = Quaternion.Inverse(Yaw) * (world - transform.position);
            float dx = Mathf.Max(0f, Mathf.Abs(local.x) - size.x * 0.5f);
            float dz = Mathf.Max(0f, Mathf.Abs(local.z) - size.y * 0.5f);
            return Mathf.Sqrt(dx * dx + dz * dz);
        }

        private Quaternion Yaw => Quaternion.Euler(0f, transform.eulerAngles.y, 0f);

        private void OnDrawGizmos()
        {
            Gizmos.matrix = Matrix4x4.TRS(transform.position, Yaw, Vector3.one);
            Gizmos.color = new Color(0.75f, 0.82f, 0.9f, 0.18f);
            Gizmos.DrawCube(new Vector3(0f, (height.x + height.y) * 0.5f, 0f), new Vector3(size.x, height.y - height.x, size.y));
            Gizmos.color = new Color(0.75f, 0.82f, 0.9f, 0.8f);
            Gizmos.DrawWireCube(new Vector3(0f, (height.x + height.y) * 0.5f, 0f), new Vector3(size.x, height.y - height.x, size.y));
            Gizmos.matrix = Matrix4x4.identity;
        }
    }
}
