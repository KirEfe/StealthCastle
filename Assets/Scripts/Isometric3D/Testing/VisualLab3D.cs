using System.Collections.Generic;
using StealthCastle.Isometric3D.Core;
using UnityEngine;

namespace StealthCastle.Isometric3D.Testing
{
    /// <summary>
    /// Визуальная лаборатория (V2): игровая камера и свет, настоящий кусок уровня, кандидаты ходят по кругу
    /// на игровых скоростях. Слева героиня (капсула и манекен), справа страж (капсула и манекен) — сравнение рядом.
    /// Читаемость: цвет, подсветка, масштаб, контур, кольцо под ногами. Анимации: клип на режим и подгонка
    /// скорости воспроизведения к скорости движения (против «скольжения»). Выбор сохраняется в CharacterVisualProfile3D.
    /// Сцену собирает StealthCastle/3D/Visual Lab/Create Visual Lab Scene.
    /// </summary>
    public class VisualLab3D : MonoBehaviour
    {
        public enum Mode { Idle, Sneak, Walk, Run }
        private static readonly string[] ModeNames = { "Стоит", "Крадётся", "Шаг", "Бег" };

        [SerializeField] private GameObject heroineModel;
        [SerializeField] private GameObject guardModel;
        [SerializeField] private Material litMaterial;
        [SerializeField] private Material outlineMaterial;
        [SerializeField] private List<AnimationClip> clips = new List<AnimationClip>();
        [SerializeField] private List<GameObject> pieces = new List<GameObject>();
        [SerializeField] private CameraSystem3D cameraSystem;

        private CharacterVisualProfile3D profile;
        private readonly List<Walker> walkers = new List<Walker>();
        private GameObject pieceInstance;
        private int pieceIndex;
        private Transform focus;
        private Mode mode = Mode.Walk;
        private bool autoCycle;
        private float autoTimer;
        private bool editGuard;
        private Vector2 scroll;
        private GUIStyle boxStyle, labelStyle;
        private string status = "";
        private bool lightTab;

        // Исходный свет сцены — множители считаются от него
        private Light sun;
        private float sunBase;
        private Color ambientBase, skyBase, equatorBase, groundBase;
        private readonly List<Light> torchLights = new List<Light>();
        private readonly List<GameObject> wallTorches = new List<GameObject>();
        private static readonly Vector2[] WallSlots =
        {
            new Vector2(-5.2f, -3.5f), new Vector2(5.2f, 3.5f), new Vector2(-3.5f, 5.2f), new Vector2(3.5f, -5.2f),
            new Vector2(-5.2f, 3.5f), new Vector2(5.2f, -3.5f), new Vector2(3.5f, 5.2f), new Vector2(-3.5f, -5.2f),
        };
        private static readonly Color[] TorchColors =
        {
            new Color(1f, 0.56f, 0.24f), new Color(1f, 0.7f, 0.38f), new Color(1f, 0.42f, 0.15f), new Color(0.55f, 0.7f, 1f),
        };
        private static readonly string[] TorchColorNames = { "Факел", "Свеча", "Угли", "Холодный" };

        private static readonly Color[] Palette =
        {
            new Color(0.35f, 0.45f, 1f), new Color(0.7f, 0.35f, 1f), new Color(0.2f, 0.95f, 0.75f),
            new Color(1f, 0.85f, 0.2f), new Color(0.9f, 0.25f, 0.2f), new Color(1f, 0.55f, 0.15f), Color.white,
        };

        // Исходные клипы контроллеров по режимам — их подменяет AnimatorOverrideController
        private static readonly string[] HeroineDefaults = { "Idle_Loop", "Crouch_Fwd_Loop", "Walk_Loop", "Sprint_Loop" };
        private static readonly string[] GuardDefaults = { "Idle_Loop", "Walk_Formal_Loop", "Walk_Loop", "Sprint_Loop" };
        // Оценка из V1 (размах стопы ×2) — подбирается на глаз ползунком, пока ноги не перестанут скользить
        private static readonly float[] DefaultClipSpeeds = { 1f, 1.2f, 1.4f, 5f };

        private class Walker
        {
            public GameObject root;
            public bool guard;
            public bool mannequin;
            public bool witch;
            public Animator animator;
            public AnimatorOverrideController overrides;
            public Renderer[] renderers;
            public LineRenderer ring;
            public float phase;
            public Vector3 loopCenter;
        }

        public void Configure(GameObject heroine, GameObject guard, Material lit, Material outline,
            List<AnimationClip> clipList, List<GameObject> pieceList, CameraSystem3D cam)
        {
            heroineModel = heroine;
            guardModel = guard;
            litMaterial = lit;
            outlineMaterial = outline;
            clips = clipList;
            pieces = pieceList;
            cameraSystem = cam;
        }

        private void Start()
        {
            var source = Resources.Load<CharacterVisualProfile3D>(CharacterVisualProfile3D.ResourcePath);
            profile = source != null ? Instantiate(source) : ScriptableObject.CreateInstance<CharacterVisualProfile3D>();
            Defaults(profile.heroine, HeroineDefaults);
            Defaults(profile.guard, GuardDefaults);

            foreach (var light in FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (light.type == LightType.Directional) { sun = light; sunBase = light.intensity; break; }
            ambientBase = RenderSettings.ambientLight;
            skyBase = RenderSettings.ambientSkyColor;
            equatorBase = RenderSettings.ambientEquatorColor;
            groundBase = RenderSettings.ambientGroundColor;

            focus = new GameObject("LabFocus").transform;
            if (cameraSystem != null) cameraSystem.SetTarget(focus);
            LoadPiece(0);
        }

        private static void Defaults(CharacterVisualProfile3D.Look look, string[] defaults)
        {
            if (look.clips == null || look.clips.Length != 4) look.clips = (string[])defaults.Clone();
            if (look.clipSpeeds == null || look.clipSpeeds.Length != 4) look.clipSpeeds = (float[])DefaultClipSpeeds.Clone();
        }

        // --- Сцена ---------------------------------------------------------------------------

        private void LoadPiece(int index)
        {
            if (pieceInstance != null) Destroy(pieceInstance);
            if (pieces.Count > 0)
            {
                pieceIndex = (index % pieces.Count + pieces.Count) % pieces.Count;
                pieceInstance = Instantiate(pieces[pieceIndex], Vector3.zero, Quaternion.identity);
                // Стражи куска не нужны: смотрим только на кандидатов
                foreach (var enemy in pieceInstance.GetComponentsInChildren<Enemies.EnemyAI3D>(true)) enemy.gameObject.SetActive(false);
            }
            RebuildWalkers();
        }

        private void RebuildWalkers()
        {
            foreach (var w in walkers) if (w.root != null) Destroy(w.root);
            walkers.Clear();
            partColors.Clear();
            glowingParts.Clear();
            // Слева — героиня (капсула, болванка ведьмы, манекен), справа — страж (капсула и манекен)
            var left = new Vector3(-2.6f, 0f, 0f);
            var right = new Vector3(2.6f, 0f, 0f);
            walkers.Add(CreateWalker(false, false, left, 0f));
            walkers.Add(CreateWalker(false, false, left, 0.25f, true));
            walkers.Add(CreateWalker(false, true, left, 0.5f));
            walkers.Add(CreateWalker(true, false, right, 0.25f));
            walkers.Add(CreateWalker(true, true, right, 0.75f));
            focus.position = Vector3.zero;
            ApplyLooks();
            ApplyLighting();
        }

        private Walker CreateWalker(bool guard, bool mannequin, Vector3 center, float phase, bool witch = false)
        {
            var w = new Walker { guard = guard, mannequin = mannequin, witch = witch, loopCenter = center, phase = phase };
            w.root = new GameObject((guard ? "Guard" : "Heroine") + (witch ? "_WitchProxy" : mannequin ? "_Mannequin" : "_Capsule"));
            if (witch) BuildWitchProxy(w.root.transform);
            else if (mannequin)
            {
                var prefab = guard ? guardModel : heroineModel;
                if (prefab != null)
                {
                    var model = Instantiate(prefab, w.root.transform);
                    model.transform.localPosition = Vector3.zero;
                    foreach (var driver in model.GetComponentsInChildren<Player.CharacterAnimDriver3D>(true)) driver.enabled = false;
                    w.animator = model.GetComponentInChildren<Animator>();
                    if (w.animator != null && w.animator.runtimeAnimatorController != null)
                    {
                        w.overrides = new AnimatorOverrideController(w.animator.runtimeAnimatorController);
                        w.animator.runtimeAnimatorController = w.overrides;
                    }
                }
            }
            else
            {
                // Капсула как в игре: тело и метка «лица»
                var body = GameObject.CreatePrimitive(PrimitiveType.Capsule);
                Destroy(body.GetComponent<Collider>());
                body.transform.SetParent(w.root.transform, false);
                body.transform.localPosition = new Vector3(0f, 0.9f, 0f);
                body.transform.localScale = new Vector3(0.8f, 0.9f, 0.8f);
                var face = GameObject.CreatePrimitive(PrimitiveType.Cube);
                Destroy(face.GetComponent<Collider>());
                face.transform.SetParent(body.transform, false);
                face.transform.localPosition = new Vector3(0f, 0.45f, 0.45f);
                face.transform.localScale = new Vector3(0.5f, 0.15f, 0.2f);
                face.GetComponent<Renderer>().sharedMaterial = litMaterial;
                face.name = "Face";
            }
            w.renderers = w.root.GetComponentsInChildren<Renderer>(true);
            int layer = LayerMask.NameToLayer(guard ? "Enemy" : "Player");
            if (layer >= 0) foreach (var t in w.root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;

            var ringGo = new GameObject("Ring");
            ringGo.transform.SetParent(w.root.transform, false);
            w.ring = ringGo.AddComponent<LineRenderer>();
            w.ring.useWorldSpace = false;
            w.ring.loop = true;
            w.ring.positionCount = 40;
            w.ring.widthMultiplier = 0.07f;
            w.ring.material = new Material(Shader.Find("Sprites/Default"));
            for (int i = 0; i < 40; i++)
            {
                float a = i * Mathf.PI * 2f / 40f;
                w.ring.SetPosition(i, new Vector3(Mathf.Cos(a) * 0.6f, 0.05f, Mathf.Sin(a) * 0.6f));
            }
            return w;
        }

        /// <summary>Цвет, подсветка, масштаб, контур, кольцо и клипы — из профиля на всех кандидатов</summary>
        private void ApplyLooks()
        {
            foreach (var w in walkers)
            {
                var look = w.guard ? profile.guard : profile.heroine;
                w.root.transform.localScale = Vector3.one * look.scale;
                foreach (var r in w.renderers)
                {
                    if (r == null || r is LineRenderer || r.name == OutlineName) continue;
                    bool face = r.name == "Face";
                    // У болванки ведьмы цвет каждой части свой (палитра образа) — общий цвет её не перекрашивает
                    bool part = partColors.TryGetValue(r, out var partColor);
                    var main = new Material(litMaterial);
                    var color = face ? Color.Lerp(look.tint, Color.black, 0.7f) : part ? partColor : look.tint;
                    main.SetColor("_BaseColor", color);
                    if (glowingParts.Contains(r))
                    {
                        main.EnableKeyword("_EMISSION");
                        main.SetColor("_EmissionColor", partColor * (1.5f + look.glow));
                    }
                    else if (look.glow > 0f && !face)
                    {
                        main.EnableKeyword("_EMISSION");
                        main.SetColor("_EmissionColor", color * look.glow);
                    }
                    if (r is SkinnedMeshRenderer skinned)
                    {
                        // Материал на каждую часть меша (у манекена их две); контур — отдельной копией поверх всей фигуры
                        var parts = new Material[skinned.sharedMesh.subMeshCount];
                        for (int i = 0; i < parts.Length; i++) parts[i] = main;
                        skinned.sharedMaterials = parts;
                        SetSkinnedOutline(skinned, look);
                    }
                    else if (look.outline && !face && outlineMaterial != null)
                    {
                        var outline = new Material(outlineMaterial);
                        outline.SetColor("_Color", look.outlineColor);
                        // Ширина в метрах мира → в единицы меша
                        outline.SetFloat("_Width", look.outlineWidth / Mathf.Max(0.0001f, r.transform.lossyScale.x));
                        if (part) outline.SetFloat("_SmoothNormalsInTangents", 1f);
                        r.sharedMaterials = new[] { main, outline };
                    }
                    else r.sharedMaterials = new[] { main };
                }
                w.ring.enabled = look.ring;
                w.ring.startColor = w.ring.endColor = look.ringColor;

                if (w.overrides != null)
                {
                    var defaults = w.guard ? GuardDefaults : HeroineDefaults;
                    for (int m = 0; m < 4; m++)
                    {
                        var original = FindClip(defaults[m]);
                        var chosen = FindClip(look.clips[m]);
                        if (original != null && chosen != null) w.overrides[original] = chosen;
                    }
                }
            }
        }

        private const string OutlineName = "OutlineShell";
        private readonly Dictionary<Mesh, Mesh> smoothNormalMeshes = new Dictionary<Mesh, Mesh>();

        /// <summary>
        /// Контур скинированной модели: копия рендерера на тех же костях, меш со сглаженными нормалями в тангентах,
        /// контурный материал на все части меша. Без сглаживания оболочка low-poly рвётся по жёстким граням
        /// </summary>
        private void SetSkinnedOutline(SkinnedMeshRenderer source, CharacterVisualProfile3D.Look look)
        {
            var existing = source.transform.parent != null ? source.transform.parent.Find(OutlineName) : null;
            if (!look.outline || outlineMaterial == null)
            {
                if (existing != null) Destroy(existing.gameObject);
                return;
            }

            SkinnedMeshRenderer shell;
            if (existing != null) shell = existing.GetComponent<SkinnedMeshRenderer>();
            else
            {
                var go = new GameObject(OutlineName) { layer = source.gameObject.layer };
                go.transform.SetParent(source.transform.parent, false);
                go.transform.localPosition = source.transform.localPosition;
                go.transform.localRotation = source.transform.localRotation;
                go.transform.localScale = source.transform.localScale;
                shell = go.AddComponent<SkinnedMeshRenderer>();
                shell.sharedMesh = SmoothNormalMesh(source.sharedMesh);
                shell.bones = source.bones;
                shell.rootBone = source.rootBone;
                shell.localBounds = source.localBounds;
                shell.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }

            var outline = new Material(outlineMaterial);
            outline.SetColor("_Color", look.outlineColor);
            outline.SetFloat("_SmoothNormalsInTangents", 1f);
            // Единицы после скининга не совпадают с метрами (у FBX масштаб в костях): коэффициент — мировая высота
            // к высоте запечённого меша
            outline.SetFloat("_Width", look.outlineWidth / SkinnedUnitsToMeters(source));
            var parts = new Material[shell.sharedMesh.subMeshCount];
            for (int i = 0; i < parts.Length; i++) parts[i] = outline;
            shell.sharedMaterials = parts;
        }

        private static float SkinnedUnitsToMeters(SkinnedMeshRenderer renderer)
        {
            var baked = new Mesh();
            renderer.BakeMesh(baked, false);
            float local = baked.bounds.size.y;
            Destroy(baked);
            return local > 0.0001f ? renderer.bounds.size.y / local : 1f;
        }

        private Mesh SmoothNormalMesh(Mesh source)
        {
            if (smoothNormalMeshes.TryGetValue(source, out var cached)) return cached;
            var mesh = Instantiate(source);
            BakeSmoothTangents(mesh);
            smoothNormalMeshes[source] = mesh;
            return mesh;
        }

        /// <summary>Сглаженная нормаль (среднее по вершинам в одной точке) — в тангенты, для контура без разрывов</summary>
        private static void BakeSmoothTangents(Mesh mesh)
        {
            var vertices = mesh.vertices;
            var normals = mesh.normals;
            var sums = new Dictionary<Vector3, Vector3>();
            for (int i = 0; i < vertices.Length; i++)
            {
                sums.TryGetValue(vertices[i], out var sum);
                sums[vertices[i]] = sum + normals[i];
            }
            var tangents = new Vector4[vertices.Length];
            for (int i = 0; i < vertices.Length; i++)
            {
                var n = sums[vertices[i]].normalized;
                tangents[i] = new Vector4(n.x, n.y, n.z, 1f);
            }
            mesh.tangents = tangents;
        }

        // --- Болванка ведьмы ------------------------------------------------------------------
        // Проверка силуэта и палитры образа до моделлера: шляпа с широкими полями и заломленным концом,
        // тёмно-бирюзовый плащ, сливовая юбка, янтарные детали, моховые акценты, зелёная сфера у пояса,
        // короткая метла за спиной, тяжёлые сапоги. Только примитивы — смотрим, читается ли образ с игровой камеры

        private static readonly Color WitchTeal = new Color(0.1f, 0.42f, 0.43f);
        private static readonly Color WitchPlum = new Color(0.42f, 0.2f, 0.38f);
        private static readonly Color WitchAmber = new Color(0.95f, 0.62f, 0.2f);
        private static readonly Color WitchMoss = new Color(0.38f, 0.5f, 0.22f);
        private static readonly Color WitchOrb = new Color(0.35f, 1f, 0.4f);
        private static readonly Color WitchHat = new Color(0.2f, 0.17f, 0.23f);
        private static readonly Color WitchSkin = new Color(0.93f, 0.78f, 0.65f);
        private static readonly Color WitchBoots = new Color(0.24f, 0.16f, 0.1f);
        private static readonly Color WitchWood = new Color(0.45f, 0.3f, 0.16f);
        private static readonly Color WitchStraw = new Color(0.86f, 0.72f, 0.38f);

        private readonly Dictionary<Renderer, Color> partColors = new Dictionary<Renderer, Color>();
        private readonly HashSet<Renderer> glowingParts = new HashSet<Renderer>();
        private readonly Dictionary<PrimitiveType, Mesh> primitiveMeshes = new Dictionary<PrimitiveType, Mesh>();

        private void BuildWitchProxy(Transform root)
        {
            // Сапоги
            Part(root, Primitive(PrimitiveType.Cube), new Vector3(-0.12f, 0.11f, 0.04f), Vector3.zero, new Vector3(0.16f, 0.22f, 0.3f), WitchBoots);
            Part(root, Primitive(PrimitiveType.Cube), new Vector3(0.12f, 0.11f, 0.04f), Vector3.zero, new Vector3(0.16f, 0.22f, 0.3f), WitchBoots);
            // Юбка, корпус, пояс, ворот, голова
            Part(root, Cone(0.44f, 0.26f, 0.7f), new Vector3(0f, 0.16f, 0f), Vector3.zero, Vector3.one, WitchPlum);
            Part(root, Cone(0.3f, 0.21f, 0.56f), new Vector3(0f, 0.86f, 0f), Vector3.zero, Vector3.one, WitchTeal);
            Part(root, Primitive(PrimitiveType.Cylinder), new Vector3(0f, 0.86f, 0f), Vector3.zero, new Vector3(0.62f, 0.035f, 0.62f), WitchAmber);
            Part(root, Primitive(PrimitiveType.Cylinder), new Vector3(0f, 1.42f, 0f), Vector3.zero, new Vector3(0.46f, 0.03f, 0.46f), WitchMoss);
            Part(root, Primitive(PrimitiveType.Sphere), new Vector3(0f, 1.6f, 0f), Vector3.zero, Vector3.one * 0.3f, WitchSkin);
            // Плащ — полотно за спиной, книзу отходит от тела
            Part(root, Primitive(PrimitiveType.Cube), new Vector3(0f, 0.9f, -0.34f), new Vector3(10f, 0f, 0f), new Vector3(0.66f, 1.1f, 0.06f), WitchTeal);
            // Зелёная стеклянная сфера у пояса — светится сама
            var orb = Part(root, Primitive(PrimitiveType.Sphere), new Vector3(0.3f, 0.74f, 0.12f), Vector3.zero, Vector3.one * 0.2f, WitchOrb);
            glowingParts.Add(orb);

            // Шляпа: широкие поля, конус, моховая лента, янтарная заплатка, конец заломлен назад в два колена
            var hat = Pivot(root, new Vector3(0f, 1.72f, 0f), new Vector3(-6f, 0f, 4f));
            Part(hat, Primitive(PrimitiveType.Cylinder), Vector3.zero, Vector3.zero, new Vector3(0.9f, 0.012f, 0.9f), WitchHat);
            Part(hat, Cone(0.26f, 0.13f, 0.42f), Vector3.zero, Vector3.zero, Vector3.one, WitchHat);
            Part(hat, Primitive(PrimitiveType.Cylinder), new Vector3(0f, 0.06f, 0f), Vector3.zero, new Vector3(0.54f, 0.035f, 0.54f), WitchMoss);
            Part(hat, Primitive(PrimitiveType.Cube), new Vector3(0.02f, 0.22f, 0.2f), new Vector3(-17f, 0f, 0f), new Vector3(0.11f, 0.09f, 0.02f), WitchAmber);
            var bend1 = Pivot(hat, new Vector3(0f, 0.42f, 0f), new Vector3(-35f, 0f, 10f));
            Part(bend1, Cone(0.13f, 0.08f, 0.18f), Vector3.zero, Vector3.zero, Vector3.one, WitchHat);
            var bend2 = Pivot(bend1, new Vector3(0f, 0.18f, 0f), new Vector3(-50f, 0f, 0f));
            Part(bend2, Cone(0.08f, 0f, 0.22f), Vector3.zero, Vector3.zero, Vector3.one, WitchHat);

            // Короткая метла за спиной, наискосок
            var broom = Pivot(root, new Vector3(0.05f, 0.95f, -0.5f), new Vector3(0f, 0f, 35f));
            Part(broom, Primitive(PrimitiveType.Cylinder), Vector3.zero, Vector3.zero, new Vector3(0.045f, 0.5f, 0.045f), WitchWood);
            var brush = Pivot(broom, new Vector3(0f, -0.5f, 0f), new Vector3(180f, 0f, 0f));
            Part(brush, Cone(0.04f, 0.15f, 0.32f), Vector3.zero, Vector3.zero, Vector3.one, WitchStraw);
        }

        private static Transform Pivot(Transform parent, Vector3 position, Vector3 euler)
        {
            var pivot = new GameObject("Pivot").transform;
            pivot.SetParent(parent, false);
            pivot.localPosition = position;
            pivot.localEulerAngles = euler;
            return pivot;
        }

        /// <summary>
        /// Часть болванки: размер запекается в вершины (масштаб объекта = 1), чтобы контур одинаковой толщины
        /// ложился и на плоские поля шляпы, и на тонкую рукоять метлы
        /// </summary>
        private Renderer Part(Transform parent, Mesh source, Vector3 position, Vector3 euler, Vector3 size, Color color)
        {
            var mesh = Instantiate(source);
            var vertices = mesh.vertices;
            var normals = mesh.normals;
            for (int i = 0; i < vertices.Length; i++)
            {
                vertices[i] = Vector3.Scale(vertices[i], size);
                normals[i] = new Vector3(normals[i].x / size.x, normals[i].y / size.y, normals[i].z / size.z).normalized;
            }
            mesh.vertices = vertices;
            mesh.normals = normals;
            mesh.RecalculateBounds();
            BakeSmoothTangents(mesh);

            var go = new GameObject("WitchPart");
            go.transform.SetParent(parent, false);
            go.transform.localPosition = position;
            go.transform.localEulerAngles = euler;
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var renderer = go.AddComponent<MeshRenderer>();
            partColors[renderer] = color;
            return renderer;
        }

        private Mesh Primitive(PrimitiveType type)
        {
            if (primitiveMeshes.TryGetValue(type, out var mesh)) return mesh;
            var go = GameObject.CreatePrimitive(type);
            mesh = go.GetComponent<MeshFilter>().sharedMesh;
            Destroy(go);
            primitiveMeshes[type] = mesh;
            return mesh;
        }

        /// <summary>Усечённый конус от y = 0 (радиус r0) до y = h (радиус r1), с крышками</summary>
        private static Mesh Cone(float r0, float r1, float h, int segments = 18)
        {
            var vertices = new List<Vector3>();
            var normals = new List<Vector3>();
            var triangles = new List<int>();

            void Tri(int a, int b, int c, Vector3 outward)
            {
                // Лицевая сторона в Unity — где Cross(b - a, c - a) смотрит на зрителя
                var cross = Vector3.Cross(vertices[b] - vertices[a], vertices[c] - vertices[a]);
                if (Vector3.Dot(cross, outward) < 0f) (b, c) = (c, b);
                triangles.Add(a); triangles.Add(b); triangles.Add(c);
            }

            for (int i = 0; i <= segments; i++)
            {
                float angle = i * Mathf.PI * 2f / segments;
                float cos = Mathf.Cos(angle), sin = Mathf.Sin(angle);
                var normal = new Vector3(cos * h, r0 - r1, sin * h).normalized;
                vertices.Add(new Vector3(cos * r0, 0f, sin * r0)); normals.Add(normal);
                vertices.Add(new Vector3(cos * r1, h, sin * r1)); normals.Add(normal);
            }
            for (int i = 0; i < segments; i++)
            {
                int b0 = i * 2, t0 = b0 + 1, b1 = b0 + 2, t1 = b0 + 3;
                var outward = normals[b0] + normals[b1];
                Tri(b0, t0, b1, outward);
                Tri(b1, t0, t1, outward);
            }

            void Cap(float y, float r, Vector3 normal)
            {
                if (r <= 0.0001f) return;
                int center = vertices.Count;
                vertices.Add(new Vector3(0f, y, 0f)); normals.Add(normal);
                for (int i = 0; i < segments; i++)
                {
                    float angle = i * Mathf.PI * 2f / segments;
                    vertices.Add(new Vector3(Mathf.Cos(angle) * r, y, Mathf.Sin(angle) * r)); normals.Add(normal);
                }
                for (int i = 0; i < segments; i++)
                    Tri(center, center + 1 + i, center + 1 + (i + 1) % segments, normal);
            }
            Cap(0f, r0, Vector3.down);
            Cap(h, r1, Vector3.up);

            var mesh = new Mesh();
            mesh.SetVertices(vertices);
            mesh.SetNormals(normals);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateBounds();
            return mesh;
        }

        private AnimationClip FindClip(string clipName)
        {
            foreach (var clip in clips) if (clip != null && clip.name == clipName) return clip;
            return null;
        }

        // --- Движение по кругу --------------------------------------------------------------

        private float SpeedFor(Mode m) => m switch
        {
            Mode.Sneak => profile.sneakSpeed,
            Mode.Walk => profile.walkSpeed,
            Mode.Run => profile.runSpeed,
            _ => 0f,
        };

        private void Update()
        {
            if (profile == null) return;
            if (autoCycle)
            {
                autoTimer += Time.deltaTime;
                if (autoTimer > 3f) { autoTimer = 0f; mode = (Mode)(((int)mode + 1) % 4); }
            }

            UpdateFlicker();
            float speed = SpeedFor(mode);
            const float radiusX = 1.9f, radiusZ = 3.2f; // Эллипс: проходит в куске между препятствиями чаще, чем квадрат
            float perimeter = Mathf.PI * (3f * (radiusX + radiusZ) - Mathf.Sqrt((3f * radiusX + radiusZ) * (radiusX + 3f * radiusZ)));
            foreach (var w in walkers)
            {
                var look = w.guard ? profile.guard : profile.heroine;
                w.phase = Mathf.Repeat(w.phase + speed * Time.deltaTime / perimeter, 1f);
                float a = w.phase * Mathf.PI * 2f;
                var pos = w.loopCenter + new Vector3(Mathf.Cos(a) * radiusX, 0f, Mathf.Sin(a) * radiusZ);
                var tangent = new Vector3(-Mathf.Sin(a) * radiusX, 0f, Mathf.Cos(a) * radiusZ);
                w.root.transform.position = pos;
                if (tangent.sqrMagnitude > 0.0001f) w.root.transform.rotation = Quaternion.LookRotation(tangent);

                if (w.animator != null)
                {
                    // Номера состояний контроллеров: героиня 0/1/2/3, страж 0/4 (патруль)/2/3
                    int state = mode switch
                    {
                        Mode.Sneak => w.guard ? Player.CharacterAnimDriver3D.PatrolWalk : Player.CharacterAnimDriver3D.Sneak,
                        Mode.Walk => Player.CharacterAnimDriver3D.Walk,
                        Mode.Run => Player.CharacterAnimDriver3D.Run,
                        _ => Player.CharacterAnimDriver3D.Idle,
                    };
                    w.animator.SetInteger("State", state);
                    float clipSpeed = look.clipSpeeds[(int)mode];
                    w.animator.speed = look.matchAnimSpeed && mode != Mode.Idle && clipSpeed > 0.01f ? speed / clipSpeed : 1f;
                }
            }
        }

        // --- Панель ------------------------------------------------------------------------

        private void OnGUI()
        {
            if (profile == null) return;
            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            EnsureStyles();
            bool changed = false;

            GUILayout.BeginArea(new Rect(12f, 12f, 340f, 696f), boxStyle);
            GUILayout.Label("<b>ВИЗУАЛЬНАЯ ЛАБОРАТОРИЯ</b>   колесо — зум, СКМ — поворот", labelStyle);
            scroll = GUILayout.BeginScrollView(scroll);

            using (new GUILayout.HorizontalScope())
            {
                if (GUILayout.Toggle(!lightTab, "Персонажи", GUI.skin.button)) lightTab = false;
                if (GUILayout.Toggle(lightTab, "Свет", GUI.skin.button)) lightTab = true;
            }
            using (new GUILayout.HorizontalScope())
            {
                if (GUILayout.Button("< Кусок")) LoadPiece(pieceIndex - 1);
                GUILayout.Label(pieces.Count > 0 ? pieces[pieceIndex].name : "-", labelStyle);
                if (GUILayout.Button("Кусок >")) LoadPiece(pieceIndex + 1);
            }

            if (lightTab)
            {
                if (DrawLightTab()) ApplyLighting();
                GUILayout.EndScrollView();
                DrawFooter();
                GUILayout.EndArea();
                return;
            }

            GUILayout.Label("<b>Режим</b> (слева героиня, справа страж)", labelStyle);
            using (new GUILayout.HorizontalScope())
            {
                for (int m = 0; m < 4; m++)
                    if (GUILayout.Toggle(mode == (Mode)m && !autoCycle, ModeNames[m], GUI.skin.button)) { mode = (Mode)m; autoCycle = false; }
            }
            autoCycle = GUILayout.Toggle(autoCycle, "  Менять режим каждые 3 с");
            Slider("Скорость: крадётся, м/с", ref profile.sneakSpeed, 0.5f, 5f);
            Slider("Скорость: шаг, м/с", ref profile.walkSpeed, 0.5f, 8f);
            Slider("Скорость: бег, м/с", ref profile.runSpeed, 1f, 12f);

            GUILayout.Space(6f);
            using (new GUILayout.HorizontalScope())
            {
                if (GUILayout.Toggle(!editGuard, "Героиня", GUI.skin.button)) editGuard = false;
                if (GUILayout.Toggle(editGuard, "Страж", GUI.skin.button)) editGuard = true;
            }
            var look = editGuard ? profile.guard : profile.heroine;

            GUILayout.Label("<b>Модель для игры</b>", labelStyle);
            using (new GUILayout.HorizontalScope())
            {
                if (GUILayout.Toggle(look.model == "capsule", "Капсула", GUI.skin.button)) look.model = "capsule";
                string mannequin = editGuard ? "mannequin_m" : "mannequin_f";
                if (GUILayout.Toggle(look.model == mannequin, "Манекен", GUI.skin.button)) look.model = mannequin;
                if (!editGuard && GUILayout.Toggle(look.model == "witch_proxy", "Болванка", GUI.skin.button)) look.model = "witch_proxy";
            }
            if (!editGuard)
                GUILayout.Label("<color=#A0A0A0>Болванка ведьмы держит палитру образа: «Цвет» её не перекрашивает, " +
                                "подсветка, масштаб, контур и кольцо — действуют.</color>", labelStyle);

            GUILayout.Label("<b>Цвет</b>", labelStyle);
            using (new GUILayout.HorizontalScope())
            {
                foreach (var color in Palette)
                {
                    var old = GUI.backgroundColor;
                    GUI.backgroundColor = color;
                    if (GUILayout.Button(look.tint == color ? "●" : " ", GUILayout.Width(36f))) { look.tint = color; changed = true; }
                    GUI.backgroundColor = old;
                }
            }
            changed |= Slider("Подсветка", ref look.glow, 0f, 2f);
            changed |= Slider("Масштаб", ref look.scale, 0.6f, 1.8f);

            bool outline = GUILayout.Toggle(look.outline, "  Контур");
            if (outline != look.outline) { look.outline = outline; changed = true; }
            if (look.outline) changed |= Slider("Толщина контура, м", ref look.outlineWidth, 0.005f, 0.12f, "0.000");
            bool ring = GUILayout.Toggle(look.ring, "  Кольцо под ногами");
            if (ring != look.ring) { look.ring = ring; look.ringColor = look.tint; changed = true; }

            GUILayout.Space(6f);
            GUILayout.Label("<b>Анимации манекена</b>", labelStyle);
            bool match = GUILayout.Toggle(look.matchAnimSpeed, "  Подгонять скорость анимации под шаг");
            if (match != look.matchAnimSpeed) look.matchAnimSpeed = match;
            for (int m = 0; m < 4; m++)
            {
                using (new GUILayout.HorizontalScope())
                {
                    GUILayout.Label(ModeNames[m], labelStyle, GUILayout.Width(70f));
                    if (GUILayout.Button("<", GUILayout.Width(24f))) { look.clips[m] = NextClip(look.clips[m], -1); changed = true; }
                    GUILayout.Label(look.clips[m], labelStyle, GUILayout.Width(170f));
                    if (GUILayout.Button(">", GUILayout.Width(24f))) { look.clips[m] = NextClip(look.clips[m], 1); changed = true; }
                }
                if (m > 0) Slider("   скорость клипа, м/с (ноги не скользят)", ref look.clipSpeeds[m], 0.3f, 8f);
            }

            GUILayout.EndScrollView();
            if (DrawFooter()) changed = false; // Профиль заменён — внешний вид уже применён
            GUILayout.EndArea();

            if (changed) ApplyLooks();
        }

        /// <summary>Низ панели на обеих вкладках: сохранить, откатить к сохранённому, сбросить к умолчаниям</summary>
        private bool DrawFooter()
        {
            bool reset = false;
#if UNITY_EDITOR
            if (GUILayout.Button("Сохранить в профиль визуала")) status = Save();
#endif
            using (new GUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Откатить к сохранённому")) { status = ResetProfile(true); reset = true; }
                if (GUILayout.Button("Сброс по умолчанию")) { status = ResetProfile(false); reset = true; }
            }
            if (status != "") GUILayout.Label(status, labelStyle);
            return reset;
        }

        /// <summary>Заменить рабочую копию профиля: сохранённым ассетом или заводскими значениями (ассет не трогаем)</summary>
        private string ResetProfile(bool fromSaved)
        {
            var source = fromSaved ? Resources.Load<CharacterVisualProfile3D>(CharacterVisualProfile3D.ResourcePath) : null;
            if (fromSaved && source == null) return "Сохранённого профиля нет — нечего откатывать";
            profile = source != null ? Instantiate(source) : ScriptableObject.CreateInstance<CharacterVisualProfile3D>();
            Defaults(profile.heroine, HeroineDefaults);
            Defaults(profile.guard, GuardDefaults);
            ApplyLooks();
            ApplyLighting();
            return fromSaved ? "Откат к сохранённому профилю" : "Настройки по умолчанию (не сохранены — жми «Сохранить»)";
        }

        // --- Свет ----------------------------------------------------------------------------

        private bool DrawLightTab()
        {
            var l = profile.lighting;
            bool changed = false;
            GUILayout.Label("<b>Общий свет</b>", labelStyle);
            using (new GUILayout.HorizontalScope())
            {
                if (GUILayout.Button("Как в игре")) { l.ambient = 1f; l.sun = 1f; changed = true; }
                if (GUILayout.Button("Полумрак")) { l.ambient = 0.35f; l.sun = 0.3f; changed = true; }
                if (GUILayout.Button("Тьма")) { l.ambient = 0.12f; l.sun = 0.05f; changed = true; }
            }
            changed |= Slider("Окружающий свет", ref l.ambient, 0f, 1.5f);
            changed |= Slider("Направленный свет", ref l.sun, 0f, 1.5f);

            GUILayout.Space(6f);
            bool torches = GUILayout.Toggle(l.guardTorches, "  <b>Факелы у стражей</b>", ToggleStyle());
            if (torches != l.guardTorches) { l.guardTorches = torches; changed = true; }
            changed |= Slider("Яркость факела", ref l.torchIntensity, 0f, 10f);
            changed |= Slider("Дальность факела, м", ref l.torchRange, 1f, 14f);
            GUILayout.Label("Цвет огня", labelStyle);
            using (new GUILayout.HorizontalScope())
            {
                for (int i = 0; i < TorchColors.Length; i++)
                {
                    var old = GUI.backgroundColor;
                    GUI.backgroundColor = TorchColors[i];
                    if (GUILayout.Button(l.torchColor == TorchColors[i] ? "● " + TorchColorNames[i] : TorchColorNames[i]))
                    { l.torchColor = TorchColors[i]; changed = true; }
                    GUI.backgroundColor = old;
                }
            }
            bool flicker = GUILayout.Toggle(l.flicker, "  Мерцание огня");
            if (flicker != l.flicker) l.flicker = flicker;

            GUILayout.Space(6f);
            bool wall = GUILayout.Toggle(l.wallTorches, "  <b>Настенные факелы</b>", ToggleStyle());
            if (wall != l.wallTorches) { l.wallTorches = wall; changed = true; }
            float count = l.wallCount;
            if (Slider("Сколько на кусок", ref count, 0f, 8f, "0")) { l.wallCount = Mathf.RoundToInt(count); changed = true; }
            changed |= Slider("Яркость настенного", ref l.wallIntensity, 0f, 10f);
            changed |= Slider("Дальность настенного, м", ref l.wallRange, 1f, 14f);

            GUILayout.Space(6f);
            int total = (l.guardTorches ? 2 : 0) + (l.wallTorches ? l.wallCount : 0);
            var urp = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline as UnityEngine.Rendering.Universal.UniversalRenderPipelineAsset;
            int limit = urp != null ? urp.maxAdditionalLightsCount : 0;
            GUILayout.Label($"Источников в куске: {total}. Лимит на один объект (Forward): {limit}." +
                            (total > limit ? "\n<color=#FFB040>Пол куска — один объект: часть факелов на нём не видна. В игре это снимает Forward+.</color>" : ""),
                labelStyle);
            GUILayout.Label("<color=#A0A0A0>Тени от факелов в проекте выключены (URP).</color>", labelStyle);
            return changed;
        }

        private GUIStyle ToggleStyle() => new GUIStyle(GUI.skin.toggle) { richText = true };

        private void ApplyLighting()
        {
            var l = profile.lighting;
            RenderSettings.ambientLight = ambientBase * l.ambient;
            RenderSettings.ambientSkyColor = skyBase * l.ambient;
            RenderSettings.ambientEquatorColor = equatorBase * l.ambient;
            RenderSettings.ambientGroundColor = groundBase * l.ambient;
            if (sun != null) sun.intensity = sunBase * l.sun;

            // Факелы стражей: в правой руке, чуть впереди — свет падает туда, куда страж идёт и смотрит
            torchLights.Clear();
            foreach (var w in walkers)
            {
                if (!w.guard) continue;
                var existing = w.root.transform.Find("Torch");
                if (!l.guardTorches) { if (existing != null) Destroy(existing.gameObject); continue; }
                var torch = existing != null ? existing.gameObject : CreateFlame("Torch", w.root.transform, new Vector3(0.35f, 1.5f, 0.25f));
                var light = torch.GetComponent<Light>();
                light.color = l.torchColor;
                light.intensity = l.torchIntensity;
                light.range = l.torchRange;
                SetFlameColor(torch, l.torchColor);
                torchLights.Add(light);
            }

            // Настенные факелы: слоты по периметру куска, в стороне от проёмов
            foreach (var go in wallTorches) if (go != null) Destroy(go);
            wallTorches.Clear();
            if (l.wallTorches)
            {
                for (int i = 0; i < Mathf.Min(l.wallCount, WallSlots.Length); i++)
                {
                    var slot = WallSlots[i];
                    var torch = CreateFlame("WallTorch", null, new Vector3(slot.x, 2f, slot.y));
                    var light = torch.GetComponent<Light>();
                    light.color = l.torchColor;
                    light.intensity = l.wallIntensity;
                    light.range = l.wallRange;
                    SetFlameColor(torch, l.torchColor);
                    wallTorches.Add(torch);
                }
            }
        }

        /// <summary>Точечный свет и маленькое светящееся «пламя», чтобы видеть, где источник</summary>
        private GameObject CreateFlame(string name, Transform parent, Vector3 position)
        {
            var flame = GameObject.CreatePrimitive(PrimitiveType.Sphere);
            flame.name = name;
            Destroy(flame.GetComponent<Collider>());
            flame.transform.SetParent(parent, false);
            flame.transform.localPosition = position;
            flame.transform.localScale = Vector3.one * 0.16f;
            var light = flame.AddComponent<Light>();
            light.type = LightType.Point;
            light.shadows = LightShadows.None;
            return flame;
        }

        private void SetFlameColor(GameObject flame, Color color)
        {
            var material = new Material(litMaterial);
            material.SetColor("_BaseColor", color);
            material.EnableKeyword("_EMISSION");
            material.SetColor("_EmissionColor", color * 3f);
            flame.GetComponent<Renderer>().sharedMaterial = material;
        }

        private void UpdateFlicker()
        {
            var l = profile.lighting;
            float t = Time.time * 9f;
            for (int i = 0; i < torchLights.Count; i++)
            {
                if (torchLights[i] == null) continue;
                float k = l.flicker ? 1f + 0.18f * (Mathf.PerlinNoise(t, i * 3.7f) - 0.5f) * 2f : 1f;
                torchLights[i].intensity = l.torchIntensity * k;
            }
            for (int i = 0; i < wallTorches.Count; i++)
            {
                var light = wallTorches[i] != null ? wallTorches[i].GetComponent<Light>() : null;
                if (light == null) continue;
                float k = l.flicker ? 1f + 0.18f * (Mathf.PerlinNoise(t, 50f + i * 3.7f) - 0.5f) * 2f : 1f;
                light.intensity = l.wallIntensity * k;
            }
        }

        private string NextClip(string current, int step)
        {
            if (clips.Count == 0) return current;
            int index = clips.FindIndex(c => c != null && c.name == current);
            index = ((index < 0 ? 0 : index + step) % clips.Count + clips.Count) % clips.Count;
            return clips[index].name;
        }

        private bool Slider(string label, ref float value, float min, float max, string format = "0.0#")
        {
            GUILayout.Label($"{label}: <b>{value.ToString(format)}</b>", labelStyle);
            float next = GUILayout.HorizontalSlider(value, min, max);
            next = Mathf.Round(next * 100f) / 100f;
            if (Mathf.Approximately(next, value)) return false;
            value = next;
            return true;
        }

#if UNITY_EDITOR
        private string Save()
        {
            const string path = "Assets/Prefabs/Isometric3D/Resources/CharacterVisualProfile3D.asset";
            var asset = UnityEditor.AssetDatabase.LoadAssetAtPath<CharacterVisualProfile3D>(path);
            if (asset == null)
            {
                asset = ScriptableObject.CreateInstance<CharacterVisualProfile3D>();
                UnityEditor.AssetDatabase.CreateAsset(asset, path);
            }
            JsonUtility.FromJsonOverwrite(JsonUtility.ToJson(profile), asset);
            UnityEditor.EditorUtility.SetDirty(asset);
            UnityEditor.AssetDatabase.SaveAssets();
            return "Сохранено: " + path;
        }
#endif

        private void EnsureStyles()
        {
            if (boxStyle != null) return;
            var background = new Texture2D(1, 1);
            background.SetPixel(0, 0, new Color(0f, 0f, 0f, 0.8f));
            background.Apply();
            boxStyle = new GUIStyle(GUI.skin.box) { padding = new RectOffset(10, 10, 8, 8) };
            boxStyle.normal.background = background;
            labelStyle = new GUIStyle(GUI.skin.label) { richText = true, fontSize = 13 };
            labelStyle.normal.textColor = Color.white;
        }
    }
}
