using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Префабы эффектов (правило PIPELINE_RULES.md: визуал — в префабах). Сборщик создаёт ТОЛЬКО недостающие
    /// префабы, материалы и текстуры: первый раз — по прежнему виду из кода, дальше их правят в инспекторе,
    /// и повторный запуск правки не затирает. Пересоздать один эффект — удалить его префаб и запустить снова.
    /// Префабы: Assets/Prefabs/Isometric3D/FX; материалы: Assets/Art/Generated/Materials/FX;
    /// мягкие текстуры: Assets/Art/Generated/Textures/FX. Ссылки для игры — Resources/FxLibrary3D
    /// </summary>
    public static partial class FxPrefabs3D
    {
        public const string PrefabFolder = "Assets/Prefabs/Isometric3D/FX";
        public const string MatFolder = "Assets/Art/Generated/Materials/FX";
        public const string TexFolder = "Assets/Art/Generated/Textures/FX";
        public const string LibraryPath = "Assets/Prefabs/Isometric3D/Resources/FxLibrary3D.asset";

        [MenuItem("StealthCastle/3D/FX/Create Missing FX Prefabs")]
        public static void Menu() => Debug.Log(CreateMissing());

        /// <summary>Создать недостающие префабы и заполнить пустые ссылки FxLibrary3D. Отчёт — строкой</summary>
        public static string CreateMissing()
        {
            Folder(PrefabFolder); Folder(MatFolder); Folder(TexFolder);
            var made = new System.Collections.Generic.List<string>();
            var lib = Library();
            lib.fireSpark = Ensure(lib.fireSpark, "FX_FireSpark", BuildFireSpark, made);
            lib.candleFlame = Ensure(lib.candleFlame, "FX_CandleFlame", BuildCandleFlame, made);
            lib.altarFire = Ensure(lib.altarFire, "FX_AltarFire", BuildAltarFire, made);
            EnsureMore(lib, made);
            EditorUtility.SetDirty(lib);
            AssetDatabase.SaveAssets();
            return made.Count == 0 ? "[FX] all prefabs exist" : "[FX] created: " + string.Join(", ", made);
        }

        static partial void EnsureMore(FxLibrary3D lib, System.Collections.Generic.List<string> made);

        public static FxLibrary3D Library()
        {
            var lib = AssetDatabase.LoadAssetAtPath<FxLibrary3D>(LibraryPath);
            if (lib != null) return lib;
            lib = ScriptableObject.CreateInstance<FxLibrary3D>();
            AssetDatabase.CreateAsset(lib, LibraryPath);
            return lib;
        }

        /// <summary>Префаб уже есть — его (правки автора не трогаем); нет — собрать</summary>
        private static GameObject Ensure(GameObject current, string name, Func<GameObject> build, System.Collections.Generic.List<string> made)
        {
            string path = $"{PrefabFolder}/{name}.prefab";
            var existing = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (existing != null) return current != null ? current : existing;
            var root = build();
            root.name = name;
            var saved = PrefabUtility.SaveAsPrefabAsset(root, path);
            UnityEngine.Object.DestroyImmediate(root);
            made.Add(name);
            return current != null ? current : saved;
        }

        // --- Огненная искра (новый вид) -----------------------------------------------------------------

        /// <summary>
        /// Искра: горячее ядро из языков пламени (атлас FireFlames_4x4) и мягкий ореол, за ней — тающие языки огня,
        /// всплывающие угольки и короткий светящийся шлейф; тёплый мерцающий свет. Попала — вспышка FX_FireSparkHit
        /// </summary>
        private static GameObject BuildFireSpark()
        {
            var root = new GameObject("FX_FireSpark");
            var fx = root.AddComponent<FxProjectile3D>();
            var fireAdd = Mat("M_FX_FireAdd", Tex("FireFlames_4x4.png"), true, new Color(2.2f, 1.5f, 0.9f));
            var glowAdd = Mat("M_FX_GlowAdd", SoftDot(), true, new Color(2.5f, 1.6f, 0.8f));
            var trailAdd = Mat("M_FX_TrailAdd", SoftLine(), true, new Color(2.4f, 1.3f, 0.5f));

            // Ореол — мягкое пятно вокруг ядра (bloom делает свечение)
            var halo = Ps(root.transform, "Halo", glowAdd, false);
            {
                var m = halo.main; m.startLifetime = 0.12f; m.startSpeed = 0f; m.startSize = new ParticleSystem.MinMaxCurve(0.75f, 0.9f);
                m.startColor = new Color(1f, 0.55f, 0.18f, 0.55f); m.maxParticles = 8;
                var e = halo.emission; e.rateOverTime = 30f; e.SetBursts(new[] { new ParticleSystem.Burst(0f, 2) });
                var sh = halo.shape; sh.enabled = false;
            }
            // Ядро — клубок языков пламени, быстро сменяющих друг друга (живое мерцание огня)
            var core = Ps(root.transform, "Core", fireAdd, false);
            {
                var m = core.main; m.startLifetime = new ParticleSystem.MinMaxCurve(0.1f, 0.18f); m.startSpeed = 0f;
                m.startSize = new ParticleSystem.MinMaxCurve(0.32f, 0.46f); m.startRotation = new ParticleSystem.MinMaxCurve(-0.5f, 0.5f);
                m.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 0.95f, 0.75f), new Color(1f, 0.7f, 0.3f)); m.maxParticles = 16;
                var e = core.emission; e.rateOverTime = 45f; e.SetBursts(new[] { new ParticleSystem.Burst(0f, 3) });
                var sh = core.shape; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = 0.04f;
                Sheet(core, 4, 4);
                Fade(core, 0.15f, 0.7f);
            }
            // Языки пламени за искрой: остаются в мире, всплывают, краснеют и тают
            var flames = Ps(root.transform, "Flames", fireAdd, true);
            {
                var m = flames.main; m.startLifetime = new ParticleSystem.MinMaxCurve(0.22f, 0.4f); m.startSpeed = new ParticleSystem.MinMaxCurve(0f, 0.3f);
                m.startSize = new ParticleSystem.MinMaxCurve(0.22f, 0.36f); m.startRotation = new ParticleSystem.MinMaxCurve(-0.6f, 0.6f);
                m.gravityModifier = -0.15f; m.maxParticles = 60;
                var e = flames.emission; e.rateOverTime = 0f; e.rateOverDistance = 7f;
                var sh = flames.shape; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = 0.06f;
                Sheet(flames, 4, 4);
                ColorOverLife(flames, new[] { (new Color(1f, 0.9f, 0.6f), 0f), (new Color(1f, 0.5f, 0.15f), 0.45f), (new Color(0.6f, 0.12f, 0.05f), 1f) },
                    new[] { (0.9f, 0f), (0.7f, 0.5f), (0f, 1f) });
                Shrink(flames, 0.35f);
            }
            // Угольки: мелкие искорки разлетаются и всплывают
            var embers = Ps(root.transform, "Embers", glowAdd, true);
            {
                var m = embers.main; m.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.7f); m.startSpeed = new ParticleSystem.MinMaxCurve(0.4f, 1.4f);
                m.startSize = new ParticleSystem.MinMaxCurve(0.035f, 0.07f); m.gravityModifier = -0.12f; m.maxParticles = 60;
                m.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 0.85f, 0.45f), new Color(1f, 0.45f, 0.1f));
                var e = embers.emission; e.rateOverTime = 10f; e.rateOverDistance = 5f;
                var sh = embers.shape; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = 0.08f;
                var n = embers.noise; n.enabled = true; n.strength = 0.6f; n.frequency = 1.5f;
                Fade(embers, 0f, 0.6f);
            }
            // Шлейф — короткая светящаяся полоса (траектория читается даже в тумане)
            var trailGo = new GameObject("Trail");
            trailGo.transform.SetParent(root.transform, false);
            var trail = trailGo.AddComponent<TrailRenderer>();
            trail.time = 0.16f; trail.minVertexDistance = 0.05f;
            trail.widthCurve = new AnimationCurve(new Keyframe(0f, 0.2f), new Keyframe(1f, 0f));
            trail.colorGradient = Grad(new[] { (new Color(1f, 0.85f, 0.5f), 0f), (new Color(1f, 0.35f, 0.08f), 1f) }, new[] { (0.9f, 0f), (0f, 1f) });
            trail.sharedMaterial = trailAdd;
            trail.shadowCastingMode = ShadowCastingMode.Off; trail.receiveShadows = false;
            trail.alignment = LineAlignment.View;
            // Свет — тёплый, мерцает
            PointLight(root.transform, "Light", new Color(1f, 0.55f, 0.15f), 3f, 5f, 0.25f, 18f);

            fx.lingerSeconds = 0.6f;
            fx.hideOnRelease = new[] { core.gameObject, halo.gameObject };
            fx.impactPrefab = HitPrefab(fireAdd, glowAdd);
            return root;
        }

        /// <summary>Вспышка попадания: клуб пламени, сноп угольков, вспышка света — гаснет сама</summary>
        private static GameObject HitPrefab(Material fireAdd, Material glowAdd)
        {
            const string path = PrefabFolder + "/FX_FireSparkHit.prefab";
            var existing = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (existing != null) return existing;
            var root = new GameObject("FX_FireSparkHit");
            root.AddComponent<FxAutoDestroy3D>().lifetime = 1.2f;
            var puff = Ps(root.transform, "Flames", fireAdd, true);
            {
                var m = puff.main; m.loop = false; m.duration = 0.1f; m.startLifetime = new ParticleSystem.MinMaxCurve(0.25f, 0.45f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(0.8f, 2.2f); m.startSize = new ParticleSystem.MinMaxCurve(0.3f, 0.6f);
                m.startRotation = new ParticleSystem.MinMaxCurve(-3.1f, 3.1f); m.gravityModifier = -0.3f;
                var e = puff.emission; e.rateOverTime = 0f; e.SetBursts(new[] { new ParticleSystem.Burst(0f, 9) });
                var sh = puff.shape; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = 0.1f;
                var lim = puff.limitVelocityOverLifetime; lim.enabled = true; lim.drag = 4f;
                Sheet(puff, 4, 4);
                ColorOverLife(puff, new[] { (new Color(1f, 0.9f, 0.6f), 0f), (new Color(1f, 0.45f, 0.12f), 0.5f), (new Color(0.4f, 0.1f, 0.05f), 1f) },
                    new[] { (1f, 0f), (0.8f, 0.4f), (0f, 1f) });
            }
            var sparks = Ps(root.transform, "Embers", glowAdd, true);
            {
                var m = sparks.main; m.loop = false; m.duration = 0.1f; m.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.8f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(2f, 5f); m.startSize = new ParticleSystem.MinMaxCurve(0.03f, 0.07f); m.gravityModifier = 0.5f;
                m.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 0.9f, 0.5f), new Color(1f, 0.5f, 0.12f));
                var e = sparks.emission; e.rateOverTime = 0f; e.SetBursts(new[] { new ParticleSystem.Burst(0f, 18) });
                var sh = sparks.shape; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = 0.05f;
                var lim = sparks.limitVelocityOverLifetime; lim.enabled = true; lim.drag = 2f;
                var r = sparks.GetComponent<ParticleSystemRenderer>(); r.renderMode = ParticleSystemRenderMode.Stretch; r.velocityScale = 0.04f; r.lengthScale = 1f;
                Fade(sparks, 0f, 0.5f);
            }
            var light = PointLight(root.transform, "Flash", new Color(1f, 0.55f, 0.18f), 5f, 5f, 0.2f, 20f);
            light.GetComponent<FxLight3D>().fadeAfterSpawn = 0.35f;
            var saved = PrefabUtility.SaveAsPrefabAsset(root, path);
            UnityEngine.Object.DestroyImmediate(root);
            return saved;
        }

        // --- Огонь свечи и алтаря --------------------------------------------------------------------------

        /// <summary>Пламя свечи: рисованные кадры CandleFlames_2x2 сменяются ~8 раз в секунду с коротким наплывом; низ — в точке; свет</summary>
        private static GameObject BuildCandleFlame()
        {
            var root = new GameObject("FX_CandleFlame");
            root.AddComponent<FxFire3D>();
            var mat = Mat("M_FX_CandleFlame", Tex("CandleFlames_2x2.png"), false, Color.white);
            Flame(root.transform, mat, 2, 2, 0.3f, 8f);
            // Свет: цвет и сила — как у восковой свечи; в руке их задаёт вид свечи (Candle3D)
            PointLight(root.transform, "Light", new Color(1f, 0.72f, 0.4f), 2.5f, 7f, 0.15f, 7f).transform.localPosition = new Vector3(0f, 0.15f, 0f);
            return root;
        }

        /// <summary>Огонь алтаря: кадры FireFlames_4x4, высота 1,1 м; свет как у алтарей зоны</summary>
        private static GameObject BuildAltarFire()
        {
            var root = new GameObject("FX_AltarFire");
            root.AddComponent<FxFire3D>();
            var mat = Mat("M_FX_AltarFire", Tex("FireFlames_4x4.png"), false, Color.white);
            Flame(root.transform, mat, 4, 4, 1.1f, 8f);
            PointLight(root.transform, "Light", new Color(1f, 0.65f, 0.3f), 3f, 8f, 0.15f, 7f).transform.localPosition = new Vector3(0f, 0.5f, 0f);
            return root;
        }

        /// <summary>
        /// Рисованное пламя частицами: один кадр атласа за раз, новый — fps раз в секунду (случайный), короткий
        /// наплыв между кадрами; лицом к камере, низ — в начале объекта (pivot), лёгкое дрожание размера
        /// </summary>
        private static ParticleSystem Flame(Transform parent, Material mat, int tilesX, int tilesY, float size, float fps)
        {
            var ps = Ps(parent, "Flame", mat, false);
            var m = ps.main;
            m.startLifetime = 1.25f / fps; m.startSpeed = 0f;
            m.startSize = new ParticleSystem.MinMaxCurve(size * 0.92f, size * 1.08f);
            m.maxParticles = 4; m.prewarm = true;
            var e = ps.emission; e.rateOverTime = fps;
            var sh = ps.shape; sh.enabled = false;
            Sheet(ps, tilesX, tilesY);
            Fade(ps, 0.12f, 0.8f);
            var r = ps.GetComponent<ParticleSystemRenderer>();
            r.pivot = new Vector3(0f, 0.5f, 0f); // Низ пламени — на фитиле
            return ps;
        }

        // --- Помощники --------------------------------------------------------------------------------------

        public static ParticleSystem Ps(Transform parent, string name, Material mat, bool world)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var ps = go.AddComponent<ParticleSystem>();
            var m = ps.main;
            m.loop = true; m.playOnAwake = true;
            m.simulationSpace = world ? ParticleSystemSimulationSpace.World : ParticleSystemSimulationSpace.Local;
            m.scalingMode = ParticleSystemScalingMode.Hierarchy;
            var r = go.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = mat;
            r.renderMode = ParticleSystemRenderMode.Billboard;
            r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            return ps;
        }

        public static GameObject PointLight(Transform parent, string name, Color color, float intensity, float range, float flicker, float flickerSpeed)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            var l = go.AddComponent<Light>();
            l.type = LightType.Point; l.shadows = LightShadows.None;
            l.color = color; l.intensity = intensity; l.range = range;
            var f = go.AddComponent<FxLight3D>();
            f.flicker = flicker; f.flickerSpeed = flickerSpeed;
            return go;
        }

        /// <summary>Случайный кадр атласа на всю жизнь частицы</summary>
        public static void Sheet(ParticleSystem ps, int x, int y)
        {
            var s = ps.textureSheetAnimation;
            s.enabled = true; s.mode = ParticleSystemAnimationMode.Grid;
            s.numTilesX = x; s.numTilesY = y;
            s.animation = ParticleSystemAnimationType.WholeSheet;
            s.frameOverTime = new ParticleSystem.MinMaxCurve(0f);
            s.startFrame = new ParticleSystem.MinMaxCurve(0f, 0.999f); // Доля листа 0…1
            s.cycleCount = 1;
        }

        /// <summary>Прозрачность: наплыв до fadeIn, держится до fadeOut, гаснет к концу жизни</summary>
        public static void Fade(ParticleSystem ps, float fadeIn, float fadeOut)
        {
            var c = ps.colorOverLifetime; c.enabled = true;
            var keys = fadeIn > 0f
                ? new[] { (0f, 0f), (1f, fadeIn), (1f, fadeOut), (0f, 1f) }
                : fadeOut > 0f ? new[] { (1f, 0f), (1f, fadeOut), (0f, 1f) } : new[] { (1f, 0f), (0f, 1f) };
            c.color = Grad(new[] { (Color.white, 0f), (Color.white, 1f) }, keys);
        }

        public static void ColorOverLife(ParticleSystem ps, (Color c, float t)[] colors, (float a, float t)[] alphas)
        {
            var c = ps.colorOverLifetime; c.enabled = true;
            c.color = Grad(colors, alphas);
        }

        public static void Shrink(ParticleSystem ps, float end)
        {
            var s = ps.sizeOverLifetime; s.enabled = true;
            s.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 1f, 1f, end));
        }

        public static Gradient Grad((Color c, float t)[] colors, (float a, float t)[] alphas)
        {
            var g = new Gradient();
            var ck = new GradientColorKey[colors.Length];
            for (int i = 0; i < colors.Length; i++) ck[i] = new GradientColorKey(colors[i].c, colors[i].t);
            var ak = new GradientAlphaKey[alphas.Length];
            for (int i = 0; i < alphas.Length; i++) ak[i] = new GradientAlphaKey(alphas[i].a, alphas[i].t);
            g.SetKeys(ck, ak);
            return g;
        }

        public static Texture2D Tex(string file) => AssetDatabase.LoadAssetAtPath<Texture2D>($"{TexFolder}/{file}");

        /// <summary>Материал частиц URP (Particles/Unlit, прозрачный, двусторонний): есть — его, нет — создать</summary>
        public static Material Mat(string name, Texture texture, bool additive, Color baseColor)
        {
            string path = $"{MatFolder}/{name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(Shader.Find("Universal Render Pipeline/Particles/Unlit")) { name = name };
            SetupTransparent(m, additive);
            m.SetTexture("_BaseMap", texture);
            m.SetColor("_BaseColor", baseColor);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        public static void SetupTransparent(Material m, bool additive)
        {
            m.SetFloat("_Surface", 1f);
            m.SetFloat("_Blend", additive ? 2f : 0f);
            m.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            m.SetFloat("_DstBlend", (float)(additive ? BlendMode.One : BlendMode.OneMinusSrcAlpha));
            m.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
            m.SetFloat("_DstBlendAlpha", (float)(additive ? BlendMode.One : BlendMode.OneMinusSrcAlpha));
            m.SetFloat("_ZWrite", 0f);
            m.SetFloat("_Cull", 0f);
            m.SetOverrideTag("RenderType", "Transparent");
            m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.renderQueue = (int)RenderQueue.Transparent;
        }

        /// <summary>Мягкое круглое пятно (ореол, угольки, пылинки): альфа к краю — плавно</summary>
        public static Texture2D SoftDot() => MakeTexture("FX_SoftDot.png", 64, 64, (u, v) =>
        {
            float r = Mathf.Sqrt(u * u + v * v);
            float a = Mathf.Clamp01(1f - r);
            a = a * a * (3f - 2f * a);
            return a * a;
        }, TextureWrapMode.Clamp);

        /// <summary>Мягкая полоса поперёк (шлейфы): по длине ровно, к краям тает</summary>
        public static Texture2D SoftLine() => MakeTexture("FX_SoftLine.png", 16, 64, (u, v) =>
        {
            float a = Mathf.Clamp01(1f - Mathf.Abs(v));
            return a * a * (3f - 2f * a);
        }, TextureWrapMode.Clamp);

        /// <summary>Белая текстура с альфой alpha(u, v), u и v — от −1 до 1; есть — её</summary>
        public static Texture2D MakeTexture(string file, int w, int h, Func<float, float, float> alpha, TextureWrapMode wrap)
        {
            string path = $"{TexFolder}/{file}";
            var t = AssetDatabase.LoadAssetAtPath<Texture2D>(path);
            if (t != null) return t;
            var tex = new Texture2D(w, h, TextureFormat.RGBA32, false);
            for (int y = 0; y < h; y++)
            for (int x = 0; x < w; x++)
            {
                float u = (x + 0.5f) / w * 2f - 1f, v = (y + 0.5f) / h * 2f - 1f;
                tex.SetPixel(x, y, new Color(1f, 1f, 1f, alpha(u, v)));
            }
            File.WriteAllBytes(path, tex.EncodeToPNG());
            UnityEngine.Object.DestroyImmediate(tex);
            AssetDatabase.ImportAsset(path);
            var imp = (TextureImporter)AssetImporter.GetAtPath(path);
            imp.alphaIsTransparency = true; imp.wrapMode = wrap; imp.textureCompression = TextureImporterCompression.Uncompressed;
            imp.SaveAndReimport();
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        private static void Folder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            string parent = Path.GetDirectoryName(path).Replace('\\', '/');
            Folder(parent);
            AssetDatabase.CreateFolder(parent, Path.GetFileName(path));
        }
    }
}
