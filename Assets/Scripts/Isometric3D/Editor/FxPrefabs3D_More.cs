using System.Collections.Generic;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Остальные префабы эффектов — по прежнему виду из кода (значения перенесены как были, дальше — инспектор префаба)
    /// </summary>
    public static partial class FxPrefabs3D
    {
        static partial void EnsureMore(FxLibrary3D lib, List<string> made)
        {
            lib.firefly = Ensure(lib.firefly, "FX_Firefly", BuildFirefly, made);
            lib.guideThread = Ensure(lib.guideThread, "FX_GuideThread", BuildGuideThread, made);
            lib.guideMote = Ensure(lib.guideMote, "FX_GuideMote", BuildGuideMote, made);
            lib.fogPuffs = Ensure(lib.fogPuffs, "FX_FogPuffs", BuildFogPuffs, made);
            lib.anchutkaVisual = Ensure(lib.anchutkaVisual, "FX_Anchutka", BuildAnchutka, made);
            lib.anchutkaDispel = Ensure(lib.anchutkaDispel, "FX_AnchutkaDispel", BuildAnchutkaDispel, made);
            lib.visionCone = Ensure(lib.visionCone, "FX_VisionCone", BuildVisionCone, made);
            lib.suspicionIndicator = Ensure(lib.suspicionIndicator, "FX_SuspicionIndicator", BuildSuspicion, made);
            lib.noiseRing = Ensure(lib.noiseRing, "FX_NoiseRing", BuildNoiseRing, made);
            if (lib.propHighlight == null) lib.propHighlight = PropHighlight();
        }

        // --- Светлячок (значения — бывший LightingProfile3D → «Светлячок героини») -------------------------

        private static readonly Color FireflyColor = new Color(0.75f, 1f, 0.55f);

        private static GameObject BuildFirefly()
        {
            var root = new GameObject("FX_Firefly");
            var rig = root.AddComponent<FireflyRig3D>();
            var soft = SoftDot();
            var spark = Mat("M_FX_FireflySpark", soft, true, Color.white);
            rig.core = Quad(root.transform, "Core", Mat("M_FX_FireflyCore", soft, true, FireflyColor * 6f), 0.22f);
            rig.halo = Quad(root.transform, "Halo", Mat("M_FX_FireflyHalo", soft, true, FireflyColor * 0.55f), 0.9f);

            // Цвет частиц: раньше color × яркость, частица хранит цвет в 0…1 — значит, по сути белый (так и было на экране)
            rig.trail = Ps(root.transform, "Trail", spark, true);
            {
                var m = rig.trail.main; m.playOnAwake = false;
                m.startLifetime = new ParticleSystem.MinMaxCurve(0.5f, 1.1f); m.startSize = new ParticleSystem.MinMaxCurve(0.04f, 0.09f);
                m.startSpeed = 0.05f; m.gravityModifier = -0.02f; m.startColor = Clamp(FireflyColor * 3f);
                var e = rig.trail.emission; e.rateOverTime = 6f; e.rateOverDistance = 10f;
                var sh = rig.trail.shape; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = 0.06f;
                Fade(rig.trail, 0f, 0f); Shrink(rig.trail, 0.3f);
            }
            rig.motes = Ps(root.transform, "Motes", spark, true);
            {
                var m = rig.motes.main; m.playOnAwake = false;
                m.startLifetime = new ParticleSystem.MinMaxCurve(2.5f, 4f); m.startSize = new ParticleSystem.MinMaxCurve(0.025f, 0.05f);
                m.startSpeed = 0f; m.gravityModifier = 0.004f; m.startColor = Clamp(FireflyColor * 1.6f); m.maxParticles = 60;
                var e = rig.motes.emission; e.rateOverTime = 9f;
                var sh = rig.motes.shape; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = 2.4f;
                var n = rig.motes.noise; n.enabled = true; n.strength = 0.08f; n.frequency = 0.4f;
                Fade(rig.motes, 0.3f, 0.7f);
            }
            rig.burst = Ps(root.transform, "Burst", spark, true);
            {
                var m = rig.burst.main; m.playOnAwake = false;
                m.startLifetime = new ParticleSystem.MinMaxCurve(0.35f, 0.7f); m.startSize = new ParticleSystem.MinMaxCurve(0.04f, 0.1f);
                m.startSpeed = new ParticleSystem.MinMaxCurve(1.2f, 2.8f); m.startColor = Clamp(FireflyColor * 4f);
                var e = rig.burst.emission; e.rateOverTime = 0f;
                var sh = rig.burst.shape; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = 0.05f;
                var lim = rig.burst.limitVelocityOverLifetime; lim.enabled = true; lim.drag = 3f;
                Fade(rig.burst, 0f, 0f); Shrink(rig.burst, 0.3f);
            }
            var glow = new GameObject("FireflyLight").AddComponent<Light>();
            glow.transform.SetParent(root.transform, false);
            glow.type = LightType.Point; glow.color = FireflyColor; glow.intensity = 4f; glow.range = 9f;
            glow.shadows = LightShadows.Hard; glow.shadowStrength = 0.85f; glow.shadowNearPlane = 0.3f;
            rig.glow = glow;
            var sight = new GameObject("WitchSight").AddComponent<Light>();
            sight.transform.SetParent(root.transform, false);
            sight.transform.localPosition = new Vector3(0f, 1.5f, 0f); // У героини: переезжает к ней, место — над её началом
            sight.type = LightType.Point; sight.shadows = LightShadows.None; sight.color = new Color(0.6f, 0.65f, 0.9f); sight.range = 3.2f; sight.intensity = 0f;
            rig.sight = sight;
            return root;
        }

        private static Color Clamp(Color c) => new Color(Mathf.Clamp01(c.r), Mathf.Clamp01(c.g), Mathf.Clamp01(c.b), Mathf.Clamp01(c.a));

        private static Renderer Quad(Transform parent, string name, Material mat, float size)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localScale = Vector3.one * size;
            go.AddComponent<MeshFilter>().sharedMesh = Resources.GetBuiltinResource<Mesh>("Quad.fbx");
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            return r;
        }

        // --- Нить светлячка (бывшие threadTexture / threadAdditive / threadColor; огоньки — motesAtlas, 4×4, 3 кадра/с) ---

        private static GameObject BuildGuideThread()
        {
            var root = new GameObject("FX_GuideThread");
            root.AddComponent<MeshFilter>();
            var r = root.AddComponent<MeshRenderer>();
            r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            var m = Mat("M_FX_GuideThread", Tex("GuideThread_Strip.png"), false, new Color(1f, 1f, 1f, 0.35f));
            r.sharedMaterial = m;
            root.AddComponent<GuideThread3D>();
            return root;
        }

        private static GameObject BuildGuideMote()
        {
            var root = new GameObject("FX_GuideMote");
            Flame(root.transform, Mat("M_FX_GuideMote", Tex("GuideMotes_4x4.png"), false, Color.white), 4, 4, 1f, 3f);
            return root;
        }

        // --- Туман (бывшие FogProfile3D.particleMaterial и puffSheetTiles 2×2) -------------------------------

        private static GameObject BuildFogPuffs()
        {
            var root = new GameObject("FX_FogPuffs");
            var mat = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath("7bac561ef43e6df4ea4734bebaa1629a"));
            var ps = root.AddComponent<ParticleSystem>();
            var m = ps.main;
            m.loop = true; m.playOnAwake = false; m.simulationSpace = ParticleSystemSimulationSpace.World;
            m.startSpeed = 0f; m.gravityModifier = 0f; m.scalingMode = ParticleSystemScalingMode.Hierarchy; m.maxParticles = 1000;
            var e = ps.emission; e.enabled = false;
            var sh = ps.shape; sh.enabled = false;
            Fade(ps, 0.25f, 0.7f);
            Sheet(ps, 2, 2);
            var r = root.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = mat; r.renderMode = ParticleSystemRenderMode.Billboard; r.sortMode = ParticleSystemSortMode.Distance;
            r.maxParticleSize = 5f; r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            return root;
        }

        // --- Анчуток (бывший MorokiProfile3D → «Вид»: рост 0,75 м, цвета, хвост 0,45 с, 14 клубов) ------------

        private const float AnchutkaSize = 0.75f;

        private static GameObject BuildAnchutka()
        {
            float s = AnchutkaSize;
            var root = new GameObject("FX_Anchutka");
            var rig = root.AddComponent<AnchutkaRig3D>();
            var body = UnlitMat("M_FX_AnchutkaBody", new Color(0.16f, 0.17f, 0.15f));
            var horn = UnlitMat("M_FX_AnchutkaHorn", new Color(0.28f, 0.20f, 0.14f));
            var eye = UnlitMat("M_FX_AnchutkaEye", new Color(1f, 0.42f, 0.08f) * 4f);
            Part(root.transform, PrimitiveType.Sphere, "Body", Vector3.zero, new Vector3(0.62f, 0.62f, 0.55f) * s, Vector3.zero, body);
            Part(root.transform, PrimitiveType.Sphere, "Belly", new Vector3(0f, -0.3f, -0.05f) * s, new Vector3(0.42f, 0.42f, 0.38f) * s, Vector3.zero, body);
            Part(root.transform, PrimitiveType.Sphere, "Tail", new Vector3(0f, -0.55f, -0.18f) * s, new Vector3(0.22f, 0.3f, 0.22f) * s, Vector3.zero, body);
            Part(root.transform, PrimitiveType.Capsule, "ArmL", new Vector3(-0.32f, -0.2f, 0.08f) * s, new Vector3(0.08f, 0.22f, 0.08f) * s, new Vector3(0f, 0f, -35f), body);
            Part(root.transform, PrimitiveType.Capsule, "ArmR", new Vector3(0.32f, -0.2f, 0.08f) * s, new Vector3(0.08f, 0.22f, 0.08f) * s, new Vector3(0f, 0f, 35f), body);
            for (int side = -1; side <= 1; side += 2)
            {
                Part(root.transform, PrimitiveType.Cylinder, side < 0 ? "HornL" : "HornR", new Vector3(0.16f * side, 0.42f, 0f) * s,
                    new Vector3(0.05f, 0.2f, 0.05f) * s, new Vector3(0f, 0f, -22f * side), horn);
                Part(root.transform, PrimitiveType.Cylinder, side < 0 ? "TwigL" : "TwigR", new Vector3(0.27f * side, 0.55f, 0f) * s,
                    new Vector3(0.035f, 0.1f, 0.035f) * s, new Vector3(0f, 0f, -60f * side), horn);
            }
            rig.eyes = new Renderer[2];
            for (int i = 0; i < 2; i++)
            {
                float side = i == 0 ? -1f : 1f;
                rig.eyes[i] = Part(root.transform, PrimitiveType.Sphere, i == 0 ? "EyeL" : "EyeR", new Vector3(0.12f * side, 0.08f, 0.27f) * s,
                    new Vector3(0.12f, 0.1f, 0.06f) * s, Vector3.zero, eye);
            }
            var tail = new GameObject("Smoke");
            tail.transform.SetParent(root.transform, false);
            tail.transform.localPosition = new Vector3(0f, -0.55f, -0.2f) * s;
            var trail = tail.AddComponent<TrailRenderer>();
            trail.time = 0.45f; trail.startWidth = 0.28f * s; trail.endWidth = 0f;
            trail.sharedMaterial = SmokeMat();
            var c = new Color(0.16f, 0.17f, 0.15f);
            trail.startColor = new Color(c.r, c.g, c.b, 0.6f); trail.endColor = new Color(c.r, c.g, c.b, 0f);
            trail.shadowCastingMode = ShadowCastingMode.Off;
            var hit = root.AddComponent<SphereCollider>();
            hit.isTrigger = true; hit.radius = 0.45f * s;
            rig.hitbox = hit;
            return root;
        }

        private static GameObject BuildAnchutkaDispel()
        {
            float s = AnchutkaSize;
            // Корень — сама система (как было): stopAction = Destroy убирает весь объект
            var root = new GameObject("FX_AnchutkaDispel");
            var ps = root.AddComponent<ParticleSystem>();
            var m = ps.main;
            m.duration = 0.2f; m.loop = false; m.playOnAwake = true;
            m.startLifetime = new ParticleSystem.MinMaxCurve(0.6f, 1.2f); m.startSpeed = new ParticleSystem.MinMaxCurve(0.6f, 2.2f);
            m.startSize = new ParticleSystem.MinMaxCurve(s * 0.4f, s * 1.1f); m.startColor = new Color(0.16f, 0.17f, 0.15f);
            m.simulationSpace = ParticleSystemSimulationSpace.World; m.gravityModifier = -0.05f; m.stopAction = ParticleSystemStopAction.Destroy;
            var e = ps.emission; e.rateOverTime = 0f; e.SetBursts(new[] { new ParticleSystem.Burst(0f, 14) });
            var sh = ps.shape; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = s * 0.3f;
            var col = ps.colorOverLifetime; col.enabled = true;
            col.color = Grad(new[] { (Color.white, 0f), (Color.white, 1f) }, new[] { (0.9f, 0f), (0f, 1f) });
            var r = root.GetComponent<ParticleSystemRenderer>();
            r.sharedMaterial = SmokeMat(); r.shadowCastingMode = ShadowCastingMode.Off;
            return root;
        }

        private static Renderer Part(Transform parent, PrimitiveType type, string name, Vector3 pos, Vector3 scale, Vector3 euler, Material mat)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name;
            Object.DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = pos; go.transform.localRotation = Quaternion.Euler(euler); go.transform.localScale = scale;
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = mat; r.shadowCastingMode = ShadowCastingMode.Off;
            return r;
        }

        private static Material UnlitMat(string name, Color color)
        {
            string path = $"{MatFolder}/{name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(Shader.Find("Universal Render Pipeline/Unlit")) { name = name };
            m.SetColor("_BaseColor", color);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        /// <summary>Дым: Sprites/Default с мягким кругом (1 − r)² — как было</summary>
        private static Material SmokeMat()
        {
            string path = $"{MatFolder}/M_FX_Smoke.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            var tex = MakeTexture("FX_SoftSmoke.png", 32, 32, (u, v) => { float a = Mathf.Clamp01(1f - Mathf.Sqrt(u * u + v * v)); return a * a; }, TextureWrapMode.Clamp);
            m = new Material(Shader.Find("Sprites/Default")) { name = "M_FX_Smoke", mainTexture = tex };
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        // --- Стелс ------------------------------------------------------------------------------------------

        /// <summary>Прозрачный двусторонний URP Unlit (конус зрения, шкала подозрения)</summary>
        public static Material CreateConeMaterial()
        {
            var material = new Material(Shader.Find("Universal Render Pipeline/Unlit")) { name = "VisionCone" };
            material.SetFloat("_Surface", 1f);
            material.SetFloat("_Blend", 0f);
            material.SetFloat("_SrcBlend", (float)BlendMode.SrcAlpha);
            material.SetFloat("_DstBlend", (float)BlendMode.OneMinusSrcAlpha);
            material.SetFloat("_SrcBlendAlpha", (float)BlendMode.One);
            material.SetFloat("_DstBlendAlpha", (float)BlendMode.OneMinusSrcAlpha);
            material.SetFloat("_ZWrite", 0f);
            material.SetFloat("_Cull", (float)CullMode.Off);
            material.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            material.renderQueue = (int)RenderQueue.Transparent;
            return material;
        }

        /// <summary>Конус: материал — тот, что был у стража (Prefabs/Isometric3D/Materials/VisionCone.mat)</summary>
        private static GameObject BuildVisionCone()
        {
            var root = new GameObject("FX_VisionCone");
            root.AddComponent<MeshFilter>();
            var r = root.AddComponent<MeshRenderer>();
            r.shadowCastingMode = ShadowCastingMode.Off; r.receiveShadows = false;
            var mat = AssetDatabase.LoadAssetAtPath<Material>("Assets/Prefabs/Isometric3D/Materials/VisionCone.mat");
            if (mat == null)
            {
                mat = CreateConeMaterial();
                AssetDatabase.CreateAsset(mat, $"{MatFolder}/M_FX_VisionCone.mat");
            }
            r.sharedMaterial = mat;
            return root;
        }

        private static GameObject BuildSuspicion()
        {
            const float width = 1.3f, height = 0.18f;
            var root = new GameObject("FX_SuspicionIndicator");
            var rig = root.AddComponent<Enemies.SuspicionIndicatorRig3D>();
            // Очередь по слоям: прозрачные квады в миллиметре друг от друга иначе сортируются как попало
            var back = SuspicionMat("M_FX_SuspicionBack", new Color(0.05f, 0.05f, 0.06f, 0.75f), 0);
            var fill = SuspicionMat("M_FX_SuspicionFill", new Color(1f, 0.9f, 0.3f, 1f), 1);
            var tick = SuspicionMat("M_FX_SuspicionTick", Color.white, 2);
            Quad(root.transform, "Back", back, 1f).transform.localScale = new Vector3(width + 0.06f, height + 0.06f, 1f);
            root.transform.Find("Back").localPosition = new Vector3(0f, 0f, 0.002f);
            var anchor = new GameObject("FillAnchor").transform;
            anchor.SetParent(root.transform, false);
            anchor.localPosition = new Vector3(-width * 0.5f, 0f, 0f);
            rig.fillAnchor = anchor;
            rig.fill = Quad(anchor, "Fill", fill, 1f);
            rig.fill.transform.localPosition = new Vector3(width * 0.5f, 0f, 0f);
            rig.fill.transform.localScale = new Vector3(width, height, 1f);
            var tr = Quad(root.transform, "CheckTick", tick, 1f).transform;
            tr.localPosition = new Vector3(0f, 0f, -0.002f); tr.localScale = new Vector3(0.03f, height + 0.08f, 1f);
            rig.tick = tr;
            var iconGo = new GameObject("Icon");
            iconGo.transform.SetParent(root.transform, false);
            iconGo.transform.localPosition = new Vector3(0f, 0.48f, 0f);
            var icon = iconGo.AddComponent<TextMeshPro>();
            icon.fontSize = 8f; icon.fontStyle = FontStyles.Bold; icon.alignment = TextAlignmentOptions.Center;
            icon.rectTransform.sizeDelta = new Vector2(2f, 0.8f);
            icon.textWrappingMode = TextWrappingModes.NoWrap;
            // Обводка значка — материалом-ассетом (копия материала шрифта): иначе TMP делает копию в сцене, и в префаб она не попадает
            string iconPath = $"{MatFolder}/M_FX_SuspicionIcon.mat";
            var iconMat = AssetDatabase.LoadAssetAtPath<Material>(iconPath);
            if (iconMat == null && icon.font != null)
            {
                iconMat = new Material(icon.font.material) { name = "M_FX_SuspicionIcon" };
                iconMat.EnableKeyword("OUTLINE_ON");
                iconMat.SetFloat("_OutlineWidth", 0.2f);
                iconMat.SetColor("_OutlineColor", new Color32(0, 0, 0, 200));
                AssetDatabase.CreateAsset(iconMat, iconPath);
            }
            if (iconMat != null) icon.fontSharedMaterial = iconMat;
            icon.text = "";
            rig.icon = icon;
            rig.width = width;
            return root;
        }

        private static Material SuspicionMat(string name, Color color, int layer)
        {
            string path = $"{MatFolder}/{name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = CreateConeMaterial();
            m.name = name; m.color = color;
            m.renderQueue = (int)RenderQueue.Overlay + layer;
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        private static GameObject BuildNoiseRing()
        {
            var root = new GameObject("FX_NoiseRing");
            var ring = root.AddComponent<LineRenderer>();
            ring.useWorldSpace = true; ring.loop = true; ring.positionCount = 48;
            ring.widthMultiplier = 0.06f; ring.numCapVertices = 0;
            ring.shadowCastingMode = ShadowCastingMode.Off; ring.receiveShadows = false;
            string path = $"{MatFolder}/M_FX_NoiseRing.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(Shader.Find("Sprites/Default")) { name = "M_FX_NoiseRing" }; AssetDatabase.CreateAsset(m, path); }
            ring.sharedMaterial = m;
            ring.enabled = false;
            root.AddComponent<Player.NoiseRing3D>();
            return root;
        }

        /// <summary>Подсветка предмета для маскировки: URP Lit, цвет задаёт DisguisableProp3D (highlightColor / selectedColor)</summary>
        private static Material PropHighlight()
        {
            string path = $"{MatFolder}/M_FX_PropHighlight.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(Shader.Find("Universal Render Pipeline/Lit")) { name = "M_FX_PropHighlight" };
            m.SetColor("_BaseColor", new Color(1f, 0.9f, 0.6f, 1f));
            AssetDatabase.CreateAsset(m, path);
            return m;
        }
    }
}
