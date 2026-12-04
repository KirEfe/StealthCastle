using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Вид тумана (M1b): клочья тумана в мире — система частиц. Клочок рождается на земле в поле вокруг кадра,
    /// остаётся там, где родился (мировое пространство), плывёт по ветру и тает; поле — пул, а не туман на весь лес,
    /// поэтому размер леса не влияет. Сколько клочьев и насколько плотные — сила тумана (Fog3D: общая × ночь):
    /// плотность на экране = сила в механике. Где туман слаб (дом, круги FogClearing3D) — клочья не рождаются;
    /// у героини (пузырь ясности), у земли и стволов — тают в шейдере FogParticle3D.
    /// Ставит World3D при старте сцены (объект только в игре, в сцену не пишется). Числа — FogProfile3D, раздел «Вид»
    /// </summary>
    public class FogField3D : MonoBehaviour
    {
        private const int MaxClearings = 16; // = MAX_CLEARINGS в шейдере

        private static readonly int TintId = Shader.PropertyToID("_FogTint");
        private static readonly int AlphaId = Shader.PropertyToID("_FogAlpha");
        private static readonly int HeroId = Shader.PropertyToID("_FogHero");
        private static readonly int ParamsId = Shader.PropertyToID("_FogParams");
        private static readonly int HomeId = Shader.PropertyToID("_FogHome");
        private static readonly int HomeEdgeId = Shader.PropertyToID("_FogHomeEdge");
        private static readonly int CountId = Shader.PropertyToID("_FogClearingCount");
        private static readonly int ClearingsId = Shader.PropertyToID("_FogClearings");
        private static readonly int FactorsId = Shader.PropertyToID("_FogClearingFactors");

        private readonly Vector4[] clearings = new Vector4[MaxClearings];
        private readonly float[] factors = new float[MaxClearings];

        private ParticleSystem system;
        private ParticleSystemRenderer systemRenderer;
        private Player.PlayerController3D player;
        private CapsuleCollider capsule;
        private float toEmit;
        private bool warmed;
        private Camera depthCamera;

        public float BubbleRadius { get; private set; }
        public float Alpha { get; private set; }
        public int Count => system != null ? system.particleCount : 0;

        private void Start()
        {
            player = FindFirstObjectByType<Player.PlayerController3D>();
            capsule = player != null ? player.GetComponent<CapsuleCollider>() : null;
            system = FogParticles3D.Build(transform, "FogField (M1b)", FogProfile3D.Default.maxParticles);
            if (system == null) { enabled = false; return; }
            systemRenderer = system.GetComponent<ParticleSystemRenderer>();
        }

        private void LateUpdate()
        {
            if (system == null) return;
            var p = FogProfile3D.Default;
            RequestDepth();
            var main = system.main;
            if (main.maxParticles != p.maxParticles) main.maxParticles = p.maxParticles;

            float strength = Fog3D.Global * Fog3D.PhaseFactor;
            Alpha = p.viewEnabled ? Mathf.Min(p.maxAlpha, strength * p.alphaPerStrength) : 0f;
            systemRenderer.enabled = Alpha > 0f;
            ApplyGlobals(p);
            if (Alpha <= 0f) return;

            // Сколько клочьев должно жить: сила × countPerStrength. Рождаем, сколько не хватает в среднем
            float target = Mathf.Min(p.maxParticles, strength * p.countPerStrength);
            float life = FogParticles3D.AverageLife(p);
            if (!warmed)
            {
                warmed = true;
                Spawn(p, Mathf.RoundToInt(target), true); // Сразу полное поле, без «нарастания» при входе в сцену
                return;
            }
            toEmit += target / life * Time.deltaTime;
            int n = Mathf.FloorToInt(toEmit);
            if (n > 0)
            {
                toEmit -= n;
                Spawn(p, Mathf.Min(n, p.maxParticles - system.particleCount), false);
            }
        }

        private void Spawn(FogProfile3D p, int count, bool scatterAge)
        {
            var cam = Camera.main;
            if (cam == null || count <= 0) return;
            Vector3 forward = cam.transform.forward;
            forward.y = 0f;
            forward = forward.sqrMagnitude > 0.001f ? forward.normalized : Vector3.forward;
            var right = new Vector3(forward.z, 0f, -forward.x);
            Vector3 center = Feet() + forward * p.fieldForward;
            for (int i = 0; i < count; i++)
            {
                var point = center + right * Random.Range(-0.5f, 0.5f) * p.fieldSize.x + forward * Random.Range(-0.5f, 0.5f) * p.fieldSize.y;
                // Где туман слаб (дом, круги ясности) — не рождаем: меньше частиц и не висят зря
                if (Fog3D.LocalFactor(point) < Random.value) continue;
                FogParticles3D.Emit(system, p, point, p.height, p.size);
            }
            if (scatterAge) FogParticles3D.ScatterAges(system, p);
        }

        /// <summary>Мягкому краю клочка нужна глубина кадра (камера могла смениться при загрузке)</summary>
        private void RequestDepth()
        {
            var cam = Camera.main;
            if (cam == null || cam == depthCamera) return;
            depthCamera = cam;
            var data = cam.GetUniversalAdditionalCameraData();
            if (data != null) data.requiresDepthTexture = true;
        }

        private Vector3 Feet()
        {
            if (capsule != null) return capsule.bounds.center - Vector3.up * capsule.bounds.extents.y;
            return player != null ? player.transform.position : Vector3.zero;
        }

        private void ApplyGlobals(FogProfile3D p)
        {
            var dayNight = DayNight3D.Current;
            float night = dayNight != null ? dayNight.Nightness : (GameSession3D.Instance.IsNight ? 1f : 0f);
            Shader.SetGlobalColor(TintId, Color.Lerp(p.dayColor, p.nightColor, night));
            Shader.SetGlobalFloat(AlphaId, Alpha);

            // Пузырь: размер = свет, мало маны — сжимается
            // Островок — от свечи в руке (Candle3D, WitchcraftProfile3D); светлячок туман не разгоняет (2026-11-26)
            var candle = Candle3D.Current;
            float radius = candle != null ? candle.BubbleRadius : p.bubbleRadius;
            var mana = Mana3D.Current;
            if (mana != null && p.lowManaFraction > 0f && mana.Fraction < p.lowManaFraction)
                radius *= Mathf.Lerp(p.lowManaBubble, 1f, mana.Fraction / p.lowManaFraction);
            BubbleRadius = radius;
            var feet = Feet();
            Shader.SetGlobalVector(HeroId, new Vector4(feet.x, feet.y, feet.z, radius));
            Shader.SetGlobalVector(ParamsId, new Vector4(p.bubbleEdge, p.softDistance, p.lightGain, 0f));

            var world = World3D.Current;
            if (world != null)
            {
                // Участок — круг (центр, радиус); вся сцена — огромный круг; участка нет — радиус 0 (за краем = лес)
                // w — круг ясности (К29): дом спит — −1e4 (везде asleepFactor), туман уходит — растёт до ограды, пробуждён — = r
                float r = world.HomePlotWholeScene ? 1e6f : world.HasHomePlot ? world.HomePlotRadius : 0f;
                var c = world.HomePlotCenter;
                float clear = world.AwakenProgress >= 1f ? r : world.ClearRadius;
                if (clear < 0f) clear = -1e4f;
                Shader.SetGlobalVector(HomeId, new Vector4(c.x, c.z, r, clear));
                Shader.SetGlobalVector(HomeEdgeId, world.HasHomePlot
                    ? new Vector4(p.homeFactor, p.homeEdge, p.asleepFactor, 0f)
                    : new Vector4(1f, p.homeEdge, 1f, 0f));
            }
            else Shader.SetGlobalVector(HomeEdgeId, new Vector4(1f, 0.01f, 1f, 0f));

            var all = FogClearing3D.All;
            int count = Mathf.Min(all.Count, MaxClearings);
            for (int i = 0; i < count; i++)
            {
                var c = all[i];
                var pos = c.transform.position;
                clearings[i] = new Vector4(pos.x, pos.z, c.radius, c.edge);
                factors[i] = c.factor;
            }
            Shader.SetGlobalInteger(CountId, count);
            Shader.SetGlobalVectorArray(ClearingsId, clearings);
            Shader.SetGlobalFloatArray(FactorsId, factors);
        }
    }
}
