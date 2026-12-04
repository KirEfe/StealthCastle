using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Дар Земля в лесу (В5, В6): префабы FX корней-хватки, отказа, корней над оврагом и моста.
    /// Решения автора 2026-12-03: цвет Земли — земляничный; хватка — «кольцо + лозы» (концепты Concepts/FX/earth/).
    /// Модели — из Blender (Tools/Blender/furniture/earth_roots_grab.py, root_bridge*.py) → Prefabs/Isometric3D/Props.
    /// Движение — легаси Animation с клипами в Art/Generated/Animations/FX (правятся в окне Animation),
    /// частицы и свет — в инспекторе префаба. Хватка рассчитана на hold 4 с и радиус 2,5 (WitchcraftProfile3D);
    /// другой hold — скорость Animation и частиц (Нужно от кода). Меню пересобирает ТОЛЬКО эти пять префабов
    /// (правки в инспекторе затрутся — сначала перенести их сюда) и заполняет их ссылки в FxLibrary3D.
    /// </summary>
    public static partial class FxPrefabs3D
    {
        public const string AnimFolder = "Assets/Art/Generated/Animations/FX";
        private const string PropsFolder = "Assets/Prefabs/Isometric3D/Props";

        // Земляничный свет (как прожилки моделей, earth_roots_parts.GLOW)
        private static readonly Color Earth = new Color(1f, 0.42f, 0.62f);
        private static readonly Color Dust = new Color(0.42f, 0.33f, 0.24f, 0.75f);

        // Хватка: время, с (кольцо и лозы — одним ритмом)
        private const float RiseEnd = 0.4f, WarnAt = 3.3f, ReleaseAt = 4.0f, GrabEnd = 4.5f;

        [MenuItem("StealthCastle/3D/FX/Rebuild Earth FX (roots, bridge)")]
        public static void EarthMenu() => Debug.Log(RebuildEarth());

        public static string RebuildEarth()
        {
            Folder(PrefabFolder); Folder(MatFolder); Folder("Assets/Art/Generated/Animations"); Folder(AnimFolder);
            var lib = Library();
            var made = new List<string>();
            lib.earthRoots = Save("FX_EarthRoots", BuildEarthRoots(), made);
            Save("FX_EarthRootsVine", BuildEarthVine(), made);
            lib.earthRootsFizzle = Save("FX_EarthRootsFizzle", BuildEarthFizzle(), made);
            lib.rootBridgeHanging = Save("FX_RootBridgeHanging", BuildRootHang(), made);
            lib.rootBridge = Save("FX_RootBridge", BuildRootBridge(), made);
            lib.rootBridgeGrow = Save("FX_RootBridgeGrow", BuildRootGrow(), made);
            EditorUtility.SetDirty(lib);
            AssetDatabase.SaveAssets();
            return "[FX] earth rebuilt: " + string.Join(", ", made);
        }

        /// <summary>Только пыль роста моста (остальные префабы Земли не трогает)</summary>
        [MenuItem("StealthCastle/3D/FX/Rebuild Root Bridge Grow Dust")]
        public static void GrowMenu() => Debug.Log(RebuildGrow());

        public static string RebuildGrow()
        {
            Folder(PrefabFolder); Folder(MatFolder); Folder("Assets/Art/Generated/Animations"); Folder(AnimFolder);
            var lib = Library();
            var made = new List<string>();
            lib.rootBridgeGrow = Save("FX_RootBridgeGrow", BuildRootGrow(), made);
            EditorUtility.SetDirty(lib);
            AssetDatabase.SaveAssets();
            return "[FX] earth rebuilt: " + string.Join(", ", made);
        }

        private static GameObject Save(string name, GameObject root, List<string> made)
        {
            root.name = name;
            var saved = PrefabUtility.SaveAsPrefabAsset(root, $"{PrefabFolder}/{name}.prefab");
            UnityEngine.Object.DestroyImmediate(root);
            made.Add(name);
            return saved;
        }

        // --- Хватка: кольцо в точке дара --------------------------------------------------------------------

        /// <summary>
        /// Кольцо хватки: по краю круга (радиус 2,5) вспыхивает земляничное кольцо и прорастают ростки земляники,
        /// внутри — слабый свет и всплывающие искорки, из-под кромки — земля. Держит → к концу мигает (предупреждение)
        /// → ростки уходят в землю, кольцо гаснет, вверх — облачко искр (конец читается)
        /// </summary>
        private static GameObject BuildEarthRoots()
        {
            var root = new GameObject("FX_EarthRoots");
            // Кольцо — из светящихся точек по краю круга: плоский круг на неровной земле наполовину тонет в рельефе
            var ring = Ps(root.transform, "Ring", Mat("M_FX_EarthMote", Tex("FX_SoftDot.png"), true, Earth), false);
            {
                var m = ring.main; m.loop = false; m.duration = GrabEnd; m.startLifetime = GrabEnd; m.startSpeed = 0f;
                m.startSize = new ParticleSystem.MinMaxCurve(0.45f, 0.8f); m.maxParticles = 90;
                var e = ring.emission; e.rateOverTime = 0f; e.SetBursts(new[] { new ParticleSystem.Burst(0f, 80) });
                var sh = ring.shape; sh.shapeType = ParticleSystemShapeType.Circle; sh.radius = 2.5f; sh.radiusThickness = 0f;
                sh.rotation = new Vector3(-90f, 0f, 0f);
                ring.transform.localPosition = new Vector3(0f, 0.2f, 0f);
                var sz = ring.sizeOverLifetime; sz.enabled = true;
                sz.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0f, 0.2f), new Keyframe(RiseEnd / GrabEnd, 1f),
                    new Keyframe(ReleaseAt / GrabEnd, 1f), new Keyframe(1f, 0.3f)));
                Envelope(ring, 1f);
            }
            var motes = Ps(root.transform, "Motes", Mat("M_FX_EarthMote", Tex("FX_SoftDot.png"), true, Earth), true);
            {
                var m = motes.main; m.loop = false; m.duration = GrabEnd;
                m.startLifetime = new ParticleSystem.MinMaxCurve(1.0f, 1.8f); m.startSize = new ParticleSystem.MinMaxCurve(0.06f, 0.13f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(0.3f, 0.7f); m.maxParticles = 120;
                var e = motes.emission;
                e.rateOverTime = new ParticleSystem.MinMaxCurve(16f, Steps((0f, 1f), (WarnAt / GrabEnd, 1f), (WarnAt / GrabEnd + 0.01f, 0f)));
                e.SetBursts(new[] { new ParticleSystem.Burst(ReleaseAt, 26) });
                var sh = motes.shape; sh.shapeType = ParticleSystemShapeType.Circle; sh.radius = 2.4f;
                sh.rotation = new Vector3(-90f, 0f, 0f);  // круг по земле, скорость — вверх
                var n = motes.noise; n.enabled = true; n.strength = 0.15f; n.frequency = 0.6f;
                Fade(motes, 0.2f, 0.6f); Shrink(motes, 0.4f);
            }
            DustBurst(root.transform, 2.5f, 34, 0f);

            var sprouts = new GameObject("Sprouts").transform;
            sprouts.SetParent(root.transform, false);
            var model = Model("EarthSprout");
            var rnd = new System.Random(7);
            const int count = 16;
            var clip = NewClip("EarthRoots_Grab", WrapMode.Once);
            for (int i = 0; i < count; i++)
            {
                float a = (i + (float)rnd.NextDouble() * 0.5f) / count * Mathf.PI * 2f;
                float r = 2.5f + ((float)rnd.NextDouble() - 0.5f) * 0.3f;
                var s = Inst(model, sprouts, $"Sprout_{i:00}");
                s.localPosition = new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r);
                s.localRotation = Quaternion.Euler(0f, (float)rnd.NextDouble() * 360f, 0f);
                float size = 1.0f + (float)rnd.NextDouble() * 0.4f, delay = (float)rnd.NextDouble() * 0.15f, ph = (float)rnd.NextDouble() * 6f;
                Sample(clip, "Sprouts/" + s.name, GrabEnd, t => Vector3.one * size * SproutScale(t, delay, ph));
            }
            // свет: вспыхнул → держит → мигает → гаснет
            PlainLight(root.transform, "Light", Earth, 6.5f, new Vector3(0f, 2.2f, 0f));
            SampleFloat(clip, "Light", typeof(Light), "m_Intensity", GrabEnd, t => 4f * Envelope(t));
            Animate(root, clip);
            root.AddComponent<FxAutoDestroy3D>().lifetime = GrabEnd + 0.4f;

            return root;
        }

        /// <summary>Рост ростка: выскочил с перехлёстом, качается, в предупреждение вздрагивает, уходит в землю</summary>
        private static float SproutScale(float t, float delay, float ph)
        {
            float rise = Mathf.Clamp01((t - delay) / 0.3f);
            float s = rise < 1f ? Overshoot(rise) : 1f + 0.03f * Mathf.Sin(t * 3f + ph);
            if (t > WarnAt && t < ReleaseAt) s *= 1f - 0.12f * Mathf.Abs(Mathf.Sin((t - WarnAt) * 14f + ph));
            if (t >= ReleaseAt) s *= 1f - Smooth((t - ReleaseAt) / (GrabEnd - ReleaseAt - 0.05f));
            return Mathf.Max(0f, s);
        }

        /// <summary>Яркость хватки 0…1: вспышка, держание, мигание-предупреждение, угасание</summary>
        private static float Envelope(float t)
        {
            if (t < RiseEnd) return Smooth(t / RiseEnd);
            if (t < WarnAt) return 1f;
            if (t < ReleaseAt) return 0.65f + 0.35f * Mathf.Cos((t - WarnAt) * 18f);
            return 1f - Smooth((t - ReleaseAt) / (GrabEnd - ReleaseAt));
        }

        /// <summary>Прозрачность частицы-кольца по Envelope (не больше 8 ключей — предел Gradient)</summary>
        private static void Envelope(ParticleSystem ps, float alpha)
        {
            float L = GrabEnd;
            ColorOverLife(ps, new[] { (Color.white, 0f), (Color.white, 1f) }, new[]
            {
                (0f, 0f), (alpha, RiseEnd / L), (alpha, WarnAt / L), (alpha * 0.35f, (WarnAt + 0.17f) / L),
                (alpha, (WarnAt + 0.35f) / L), (alpha * 0.35f, (WarnAt + 0.52f) / L), (alpha, ReleaseAt / L), (0f, 1f),
            });
        }

        // --- Хватка: лоза на одного морока ------------------------------------------------------------------

        /// <summary>
        /// Лоза: точка — земля под мороком. Поднимается из светящейся лунки, на высоте морока обвивает его
        /// (поворот вокруг оси на рост), покачивается, к концу свет мигает, лоза разворачивается и уходит в землю.
        /// Клипы: «Grab» (сам, 4,5 с) и «Release» (0,5 с — морок развеян раньше: код включает его)
        /// </summary>
        private static GameObject BuildEarthVine()
        {
            var root = new GameObject("FX_EarthRootsVine");
            var vine = Inst(Model("EarthRootVine"), root.transform, "Vine");
            string glow = GlowPath(vine, root.transform);
            var puddle = Ps(root.transform, "Puddle", Mat("M_FX_EarthRing", Tex("FX_SoftRing.png"), true, Earth), false);
            Single(puddle, 0.9f, 0.06f);
            Envelope(puddle, 1f);
            DustBurst(root.transform, 0.25f, 10, 0f);

            var grab = NewClip("EarthRootsVine_Grab", WrapMode.Once);
            Sample(grab, "Vine", GrabEnd, VineScale);
            SampleRot(grab, "Vine", GrabEnd, t => new Vector3(0f, VineTwist(t), 3f * Mathf.Sin(t * 2.1f)));
            if (glow != null)
                SampleColor(grab, glow, GrabEnd, t => Color.white * (0.4f + 1.4f * Envelope(t)));
            var release = NewClip("EarthRootsVine_Release", WrapMode.Once);
            Sample(release, "Vine", 0.5f, t => new Vector3(1f, 1f - Smooth(t / 0.5f), 1f));
            SampleRot(release, "Vine", 0.5f, t => new Vector3(0f, 120f * Smooth(t / 0.5f), 0f));
            if (glow != null)
                SampleColor(release, glow, 0.5f, t => Color.white * (1.8f * (1f - t / 0.5f)));
            var anim = Animate(root, grab);
            anim.AddClip(release, release.name);
            root.AddComponent<FxAutoDestroy3D>().lifetime = GrabEnd + 0.4f;
            return root;
        }

        private static Vector3 VineScale(float t)
        {
            float rise = Mathf.Clamp01(t / RiseEnd);
            float y = rise < 1f ? Overshoot(rise) : 1f;
            if (t >= ReleaseAt) y *= 1f - Smooth((t - ReleaseAt) / (GrabEnd - ReleaseAt - 0.05f));
            float w = Mathf.Lerp(0.6f, 1f, Smooth(rise));
            return new Vector3(w, Mathf.Max(0f, y), w);
        }

        /// <summary>Поворот лозы: на рост закручивается (обвивает), на уход — раскручивается</summary>
        private static float VineTwist(float t)
        {
            float twist = -140f * (1f - Smooth(Mathf.Clamp01(t / (RiseEnd + 0.15f))));
            if (t >= ReleaseAt) twist += 120f * Smooth((t - ReleaseAt) / (GrabEnd - ReleaseAt));
            return twist;
        }

        // --- Отказ: маны не хватило -------------------------------------------------------------------------

        /// <summary>Несколько ростков высовываются, никнут и уходят обратно; серая пыль, без света — «не хватило сил»</summary>
        private static GameObject BuildEarthFizzle()
        {
            const float L = 1.0f;
            var root = new GameObject("FX_EarthRootsFizzle");
            var model = Model("EarthSprout");
            var clip = NewClip("EarthRoots_Fizzle", WrapMode.Once);
            var rnd = new System.Random(3);
            for (int i = 0; i < 5; i++)
            {
                float a = i / 5f * Mathf.PI * 2f + (float)rnd.NextDouble(), r = 0.3f + (float)rnd.NextDouble() * 0.5f;
                var s = Inst(model, root.transform, $"Sprout_{i}");
                s.localPosition = new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r);
                float yaw = (float)rnd.NextDouble() * 360f, size = 1.1f + (float)rnd.NextDouble() * 0.4f, d = (float)rnd.NextDouble() * 0.1f;
                Sample(clip, s.name, L, t =>
                {
                    float up = Smooth(Mathf.Clamp01((t - d) / 0.15f)) * 0.75f, down = 1f - Smooth(Mathf.Clamp01((t - 0.65f) / 0.3f));
                    return Vector3.one * size * up * down;
                });
                SampleRot(clip, s.name, L, t => new Vector3(65f * Smooth(Mathf.Clamp01((t - 0.2f - d) / 0.45f)), yaw, 0f));
            }
            var dust = DustBurst(root.transform, 0.6f, 14, 0f);
            var m = dust.main; m.startColor = new Color(0.5f, 0.47f, 0.44f, 0.6f);
            Animate(root, clip);
            root.AddComponent<FxAutoDestroy3D>().lifetime = 1.4f;
            return root;
        }

        // --- Мост: корни над оврагом и сам мост --------------------------------------------------------------

        /// <summary>
        /// Корни над оврагом (С1, С7): прожилки медленно дышат светом — живое место ждёт дара. Ребёнок «Hint»
        /// выключен: код включает его, когда целятся даром Земля в мост (свет и искорки по корням)
        /// </summary>
        private static GameObject BuildRootHang()
        {
            var root = new GameObject("FX_RootBridgeHanging");
            var model = Inst(Model("RootBridgeHanging"), root.transform, "Model");
            string glow = GlowPath(model, root.transform);
            var clip = NewClip("RootBridgeHanging_Breath", WrapMode.Loop);
            if (glow != null) SampleColor(clip, glow, 4f, t => Color.white * (1.1f + 0.7f * (0.5f - 0.5f * Mathf.Cos(t / 4f * Mathf.PI * 2f))));
            SampleRot(clip, "Model", 4f, t => new Vector3(0.6f * Mathf.Sin(t / 4f * Mathf.PI * 2f), 0f, 0f));
            Animate(root, clip);

            var hint = new GameObject("Hint");
            hint.transform.SetParent(root.transform, false);
            PlainLight(hint.transform, "Light", Earth, 4.5f, new Vector3(0f, -0.6f, 1.2f)).intensity = 2f;
            var motes = Ps(hint.transform, "Motes", Mat("M_FX_EarthMote", Tex("FX_SoftDot.png"), true, Earth), true);
            {
                var m = motes.main; m.startLifetime = new ParticleSystem.MinMaxCurve(1.2f, 2f);
                m.startSize = new ParticleSystem.MinMaxCurve(0.06f, 0.12f); m.startSpeed = new ParticleSystem.MinMaxCurve(0.2f, 0.5f);
                var e = motes.emission; e.rateOverTime = 12f;
                var sh = motes.shape; sh.shapeType = ParticleSystemShapeType.Box; sh.scale = new Vector3(3.2f, 0.4f, 2.2f);
                sh.position = new Vector3(0f, -1.2f, 1.0f); sh.rotation = new Vector3(-90f, 0f, 0f);
                Fade(motes, 0.25f, 0.6f); Shrink(motes, 0.4f);
            }
            hint.SetActive(false);
            return root;
        }

        /// <summary>Мост: прожилки дышат светом медленнее и ровнее, чем у корней «до»</summary>
        private static GameObject BuildRootBridge()
        {
            var root = new GameObject("FX_RootBridge");
            var model = Inst(Model("RootBridge"), root.transform, "Model");
            string glow = GlowPath(model, root.transform);
            var clip = NewClip("RootBridge_Breath", WrapMode.Loop);
            if (glow != null) SampleColor(clip, glow, 5f, t => Color.white * (1.2f + 0.45f * (0.5f - 0.5f * Mathf.Cos(t / 5f * Mathf.PI * 2f))));
            Animate(root, clip);
            return root;
        }

        // Рост моста: сняты на SliceProfile3D.bridges[].growSeconds = 2,5 с; длина роста по +Z — как у модели RootBridge
        private const float GrowEnd = 2.5f, GrowLen = 10f, DeckY = 0.6f;
        // Пыль роста плотнее и темнее пыли хватки: должна читаться на белом тумане оврага
        private static readonly Color GrowDust = new Color(0.36f, 0.27f, 0.19f, 0.9f);

        /// <summary>
        /// Пыль роста моста (В6, только живой рост): точка — дальний берег, +Z — к ближнему. Вдоль моста бежит «фронт»
        /// вместе с кончиком корней: из-под него сыплются комья земли в овраг, клубится пыль, вверх — земляничные искры,
        /// под фронтом — тёплый свет. На старте — выброс земли у дальнего берега, в конце — у ближнего (корни вцепились)
        /// </summary>
        private static GameObject BuildRootGrow()
        {
            var root = new GameObject("FX_RootBridgeGrow");
            var clip = NewClip("RootBridge_Grow", WrapMode.Once);
            var clodMat = Mat("M_FX_EarthClod", Tex("FX_SoftDot.png"), false, new Color(0.32f, 0.22f, 0.14f));

            var front = new GameObject("Front").transform;
            front.SetParent(root.transform, false);
            // Всё рождается НАД настилом у кончика: камера сверху (38°), под мостом пыль закрыта самим мостом.
            // Комья: тёмные, подлетают из-под корней вверх и в стороны, падают мимо краёв в овраг (мир — остаются за фронтом)
            var clods = Ps(front, "Clods", clodMat, true);
            {
                var m = clods.main; m.loop = false; m.duration = GrowEnd;
                m.startLifetime = new ParticleSystem.MinMaxCurve(1.0f, 1.6f); m.startSize = new ParticleSystem.MinMaxCurve(0.12f, 0.26f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(1.6f, 3.0f); m.gravityModifier = 1.0f; m.maxParticles = 300;
                var e = clods.emission; e.rateOverTime = 70f;
                var sh = clods.shape; sh.shapeType = ParticleSystemShapeType.Box; sh.scale = new Vector3(2.4f, 0.4f, 0.2f);
                sh.position = new Vector3(0f, DeckY, 0f); sh.rotation = new Vector3(-90f, 0f, 0f); sh.randomDirectionAmount = 0.45f;
                Fade(clods, 0f, 0.75f);
            }
            // Пыль: мягкие клубы цвета земли, медленно оседают
            var dust = Ps(front, "Dust", AssetDatabase.LoadAssetAtPath<Material>($"{MatFolder}/M_FX_Smoke.mat"), true);
            {
                var m = dust.main; m.loop = false; m.duration = GrowEnd;
                m.startLifetime = new ParticleSystem.MinMaxCurve(1.2f, 1.9f); m.startSize = new ParticleSystem.MinMaxCurve(0.9f, 1.7f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(0.3f, 0.8f); m.gravityModifier = 0.05f; m.startColor = GrowDust; m.maxParticles = 140;
                m.startRotation = new ParticleSystem.MinMaxCurve(0f, Mathf.PI * 2f);
                var e = dust.emission; e.rateOverTime = 34f;
                var sh = dust.shape; sh.shapeType = ParticleSystemShapeType.Box; sh.scale = new Vector3(3.0f, 0.8f, 0.3f);
                sh.position = new Vector3(0f, DeckY, 0f); sh.rotation = new Vector3(-90f, 0f, 0f);
                var sz = dust.sizeOverLifetime; sz.enabled = true; sz.size = new ParticleSystem.MinMaxCurve(1f, AnimationCurve.Linear(0f, 0.6f, 1f, 1.4f));
                Fade(dust, 0.15f, 0.5f);
            }
            // Искры Земли: тот же земляничный, что у хватки и прожилок, — «это сделал дар»
            var motes = Ps(front, "Motes", Mat("M_FX_EarthMote", Tex("FX_SoftDot.png"), true, Earth), true);
            {
                var m = motes.main; m.loop = false; m.duration = GrowEnd;
                m.startLifetime = new ParticleSystem.MinMaxCurve(0.9f, 1.6f); m.startSize = new ParticleSystem.MinMaxCurve(0.09f, 0.18f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(0.5f, 1.1f); m.maxParticles = 120;
                var e = motes.emission; e.rateOverTime = 34f;
                var sh = motes.shape; sh.shapeType = ParticleSystemShapeType.Box; sh.scale = new Vector3(1.8f, 0.2f, 0.4f);
                sh.position = new Vector3(0f, DeckY + 0.2f, 0f); sh.rotation = new Vector3(-90f, 0f, 0f);
                var n = motes.noise; n.enabled = true; n.strength = 0.2f; n.frequency = 0.6f;
                Fade(motes, 0.2f, 0.6f); Shrink(motes, 0.4f);
            }
            PlainLight(front, "Light", Earth, 3.5f, new Vector3(0f, 1.2f, 0f));
            // Фронт идёт ровно с ростом моста (BridgeSite3D: масштаб по Z = t / growSeconds)
            clip.SetCurve("Front", typeof(Transform), "localPosition.x", Curve(GrowEnd, t => 0f));
            clip.SetCurve("Front", typeof(Transform), "localPosition.y", Curve(GrowEnd, t => 0f));
            clip.SetCurve("Front", typeof(Transform), "localPosition.z", Curve(GrowEnd, t => GrowLen * t / GrowEnd));
            SampleFloat(clip, "Front/Light", typeof(Light), "m_Intensity", GrowEnd + 0.6f,
                t => t < 0.3f ? 1.4f * Smooth(t / 0.3f) : t < GrowEnd ? 1.4f : 1.4f * (1f - Smooth((t - GrowEnd) / 0.6f)));

            // Начало и конец: выброс земли у берегов
            var start = new GameObject("StartBurst").transform; start.SetParent(root.transform, false);
            DustBurst(start, 1.6f, 34, 0f);
            var end = new GameObject("EndBurst").transform; end.SetParent(root.transform, false);
            end.localPosition = new Vector3(0f, 0f, GrowLen);
            DustBurst(end, 1.6f, 40, GrowEnd);
            var endMotes = Ps(end, "Motes", Mat("M_FX_EarthMote", Tex("FX_SoftDot.png"), true, Earth), true);
            {
                var m = endMotes.main; m.loop = false; m.duration = GrowEnd + 0.1f;
                m.startLifetime = new ParticleSystem.MinMaxCurve(0.9f, 1.5f); m.startSize = new ParticleSystem.MinMaxCurve(0.07f, 0.14f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(0.6f, 1.3f); m.maxParticles = 40;
                var e = endMotes.emission; e.rateOverTime = 0f; e.SetBursts(new[] { new ParticleSystem.Burst(GrowEnd, 30) });
                var sh = endMotes.shape; sh.shapeType = ParticleSystemShapeType.Circle; sh.radius = 1.0f; sh.rotation = new Vector3(-90f, 0f, 0f);
                var n = endMotes.noise; n.enabled = true; n.strength = 0.2f; n.frequency = 0.6f;
                Fade(endMotes, 0.1f, 0.6f); Shrink(endMotes, 0.4f);
            }

            Animate(root, clip);
            root.AddComponent<FxAutoDestroy3D>().lifetime = GrowEnd + 1.8f;
            return root;
        }

        // --- Помощники Земли --------------------------------------------------------------------------------

        private static GameObject Model(string name)
        {
            var go = AssetDatabase.LoadAssetAtPath<GameObject>($"{PropsFolder}/{name}.prefab");
            if (go == null) throw new Exception($"[FX] нет модели {PropsFolder}/{name}.prefab — собрать из Blender");
            return go;
        }

        private static Transform Inst(GameObject model, Transform parent, string name)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(model);
            go.name = name;
            go.transform.SetParent(parent, false);
            return go.transform;
        }

        private static string GlowPath(Transform model, Transform root)
        {
            foreach (var r in model.GetComponentsInChildren<MeshRenderer>(true))
                if (r.name == "Glow" || r.name.EndsWith("_Glow")) return AnimationUtility.CalculateTransformPath(r.transform, root);
            return null;
        }

        /// <summary>Одна лежащая на земле частица на всё время эффекта (кольцо, лунка)</summary>
        private static void Single(ParticleSystem ps, float size, float lift)
        {
            var m = ps.main; m.loop = false; m.duration = GrabEnd; m.startLifetime = GrabEnd; m.startSpeed = 0f;
            m.startSize = size; m.maxParticles = 1;
            var e = ps.emission; e.rateOverTime = 0f; e.SetBursts(new[] { new ParticleSystem.Burst(0f, 1) });
            var sh = ps.shape; sh.enabled = false;
            var r = ps.GetComponent<ParticleSystemRenderer>();
            r.renderMode = ParticleSystemRenderMode.HorizontalBillboard;
            ps.transform.localPosition = new Vector3(0f, lift, 0f);
            var s = ps.sizeOverLifetime; s.enabled = true;
            s.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0f, 0.55f), new Keyframe(RiseEnd / GrabEnd, 1f),
                new Keyframe(ReleaseAt / GrabEnd, 1f), new Keyframe(1f, 1.08f)));
        }

        /// <summary>Комья земли из-под кромки круга радиуса radius</summary>
        private static ParticleSystem DustBurst(Transform parent, float radius, int count, float at)
        {
            var ps = Ps(parent, "Dust", AssetDatabase.LoadAssetAtPath<Material>($"{MatFolder}/M_FX_Smoke.mat"), true);
            var m = ps.main; m.loop = false; m.duration = 1f;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.5f, 0.9f); m.startSize = new ParticleSystem.MinMaxCurve(0.25f, 0.55f);
            m.startSpeed = new ParticleSystem.MinMaxCurve(0.8f, 1.8f); m.gravityModifier = 0.6f; m.startColor = Dust;
            var e = ps.emission; e.rateOverTime = 0f; e.SetBursts(new[] { new ParticleSystem.Burst(at, (short)count) });
            var sh = ps.shape; sh.shapeType = ParticleSystemShapeType.Circle; sh.radius = radius; sh.radiusThickness = 0.15f;
            sh.rotation = new Vector3(-90f, 0f, 0f);
            Fade(ps, 0f, 0.4f);
            return ps;
        }

        private static Light PlainLight(Transform parent, string name, Color color, float range, Vector3 pos)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos;
            var l = go.AddComponent<Light>();
            l.type = LightType.Point; l.shadows = LightShadows.None; l.color = color; l.range = range; l.intensity = 0f;
            return l;
        }

        private static AnimationClip NewClip(string name, WrapMode wrap)
        {
            string path = $"{AnimFolder}/{name}.anim";
            var clip = AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
            if (clip == null) { clip = new AnimationClip(); AssetDatabase.CreateAsset(clip, path); }
            clip.ClearCurves();
            clip.legacy = true; clip.wrapMode = wrap; clip.frameRate = 30f;
            return clip;
        }

        private static Animation Animate(GameObject root, AnimationClip clip)
        {
            var a = root.AddComponent<Animation>();
            a.clip = clip; a.AddClip(clip, clip.name);
            a.playAutomatically = true; a.wrapMode = clip.wrapMode;
            a.cullingType = AnimationCullingType.AlwaysAnimate;
            EditorUtility.SetDirty(clip);
            return a;
        }

        private const float Dt = 1f / 30f;

        private static AnimationCurve Curve(float len, Func<float, float> f)
        {
            var c = new AnimationCurve();
            int n = Mathf.CeilToInt(len / Dt);
            for (int i = 0; i <= n; i++) { float t = Mathf.Min(len, i * Dt); c.AddKey(t, f(t)); }
            for (int i = 0; i < c.length; i++) c.SmoothTangents(i, 0f);
            return c;
        }

        private static void Sample(AnimationClip clip, string path, float len, Func<float, Vector3> scale)
        {
            clip.SetCurve(path, typeof(Transform), "localScale.x", Curve(len, t => scale(t).x));
            clip.SetCurve(path, typeof(Transform), "localScale.y", Curve(len, t => scale(t).y));
            clip.SetCurve(path, typeof(Transform), "localScale.z", Curve(len, t => scale(t).z));
        }

        private static void SampleRot(AnimationClip clip, string path, float len, Func<float, Vector3> euler)
        {
            clip.SetCurve(path, typeof(Transform), "localRotation.x", Curve(len, t => Quaternion.Euler(euler(t)).x));
            clip.SetCurve(path, typeof(Transform), "localRotation.y", Curve(len, t => Quaternion.Euler(euler(t)).y));
            clip.SetCurve(path, typeof(Transform), "localRotation.z", Curve(len, t => Quaternion.Euler(euler(t)).z));
            clip.SetCurve(path, typeof(Transform), "localRotation.w", Curve(len, t => Quaternion.Euler(euler(t)).w));
        }

        private static void SampleFloat(AnimationClip clip, string path, Type type, string prop, float len, Func<float, float> f) =>
            clip.SetCurve(path, type, prop, Curve(len, f));

        /// <summary>Яркость свечения модели: _EmissionColor её Glow-материала (по рендереру, MaterialPropertyBlock)</summary>
        private static void SampleColor(AnimationClip clip, string path, float len, Func<float, Color> f)
        {
            clip.SetCurve(path, typeof(MeshRenderer), "material._EmissionColor.r", Curve(len, t => f(t).r));
            clip.SetCurve(path, typeof(MeshRenderer), "material._EmissionColor.g", Curve(len, t => f(t).g));
            clip.SetCurve(path, typeof(MeshRenderer), "material._EmissionColor.b", Curve(len, t => f(t).b));
        }

        private static AnimationCurve Steps(params (float t, float v)[] keys)
        {
            var c = new AnimationCurve();
            foreach (var k in keys) c.AddKey(new Keyframe(k.t, k.v, 0f, 0f));
            return c;
        }

        private static float Smooth(float x) { x = Mathf.Clamp01(x); return x * x * (3f - 2f * x); }

        /// <summary>0→1 с перехлёстом ~12% (выскочил и сел)</summary>
        private static float Overshoot(float x)
        {
            x = Mathf.Clamp01(x);
            const float k = 1.9f;
            float u = x - 1f;
            return 1f + (k + 1f) * u * u * u + k * u * u;
        }
    }
}
