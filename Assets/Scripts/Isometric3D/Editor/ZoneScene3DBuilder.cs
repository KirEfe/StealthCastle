using System.Collections.Generic;
using System.IO;
using StealthCastle.Isometric3D.Enemies;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using static StealthCastle.Isometric3D.EditorTools.MiniJson3D;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// L10: серая заготовка (блокинг) зоны Z1 «Опушка» по раскладке Tools/LevelDesign/zones/z1_opushka.json
    /// (+ *.placed.json — деревья и кусты, те же, что на плане сверху Concepts/LevelDesign/Z1_plan.svg).
    /// Паспорт зоны и правила — LEVEL_DESIGN_RULES.md. Сцена — Assets/Scenes/Isometric3D_Z1.unity.
    /// Дальше сцена правится руками (решение автора 2026-11-22): пересборка создаёт её заново и затирает правки —
    /// собирать повторно только до начала ручной работы. Деревья и кусты — модели пака Quaternius (временно,
    /// для блокинга), препятствия и места — простые формы с метками LevelMarker3D (их потом заменят модели).
    /// </summary>
    public static class ZoneScene3DBuilder
    {
        public const string ScenePath = "Assets/Scenes/Isometric3D_Z1.unity";
        private const string GameScenePath = "Assets/Scenes/Isometric3D_Game.unity";
        // Куда собирать: по умолчанию — рабочая Z1; тестовые варианты раскладки — в свои сцены (BuildVariant)
        private static string scenePath = ScenePath;
        private static string DataFolder = "Assets/Scenes/Isometric3D_Z1";
        private static string LayoutFile = "Tools/LevelDesign/zones/z1_opushka.json";
        public const string V2TestScenePath = "Assets/Scenes/Isometric3D_Z1_v2test.unity";
        public const string V2TestLayout = "Tools/LevelDesign/zones/z1_opushka_v2test.json";
        private const float Margin = 24f;               // Земля за краем зоны: чаща, холмы, вид за овраг и реку
        private const float MinH = -4f, MaxH = 6f;

        private static Dictionary<string, object> L;
        private static Vector2 size;
        private static int wallLayer, groundLayer, ignoreLayer;
        private static LevelKit3D kit;
        private static Terrain terrain;
        private static readonly List<(Vector2[] line, string kind)> paths = new();
        private static Vector2[] ravine, river;
        private static float ravineW, riverW, hollowR, riseR, riseH = 2f, risePlateau;
        private static Vector2 hollowC, riseC, homeOrigin;
        private static Rect plot;
        private static bool relief;
        private static readonly List<Vector2[]> forestPolys = new(), bushPolys = new();
        private static readonly List<Vector2> treeSpots = new();
        private static readonly List<(Vector2 p, float r)> pois = new();
        private static Vector2[] bounds;
        // Дом на участке по home.style: "stump" — дом в пне (HomeStump3D, v5), "cottage" — изба с башней (HomeCottage3D, v4), иначе старый HomeLayout3D
        private static string homeStyle = "";
        private static bool cottage => homeStyle == "cottage";
        private static bool stump => homeStyle == "stump";
        private static float HomeHalfW => stump ? HomeStump3D.HalfW : cottage ? HomeCottage3D.HalfW : HomeLayout3D.HalfW;
        private static float HomeHalfD => stump ? HomeStump3D.HalfD : cottage ? HomeCottage3D.HalfD : HomeLayout3D.HalfD;
        private static Vector2 HomeDoor => stump ? HomeStump3D.DoorCenter : cottage ? HomeCottage3D.DoorCenter : HomeLayout3D.DoorCenter;
        private static Vector2 HomeGate => stump ? HomeStump3D.GateCenter : cottage ? HomeCottage3D.GateCenter : HomeLayout3D.GateCenter;
        private static float HomeGateWidth => stump ? HomeStump3D.GateWidth : cottage ? HomeCottage3D.GateWidth : HomeLayout3D.GateWidth;
        private static Rect HomeGarden => stump ? HomeStump3D.GardenRect : cottage ? HomeCottage3D.GardenRect : HomeLayout3D.GardenRect;
        private static Vector2 HomeWell => stump ? HomeStump3D.SpringCenter : cottage ? HomeCottage3D.SpringCenter : HomeLayout3D.WellCenter; // Контур проходимой части из раскладки ("bounds"); нет — старые края Z1 (овраг и река на севере)
        private static System.Random rng;

        [MenuItem("StealthCastle/3D/World/Build Zone Z1 (blockout)")]
        public static void BuildMenu() => Debug.Log(Build(true));

        [MenuItem("StealthCastle/3D/World/Open Zone Z1 and Play")]
        public static void OpenAndPlay()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath) == null) Build(false);
            else EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            EditorApplication.isPlaying = true;
        }

        [MenuItem("StealthCastle/3D/World/Build Zone Z1 v2 (test: 110 x 110, home in center)")]
        public static void BuildV2TestMenu() => Debug.Log(BuildVariant(V2TestLayout, V2TestScenePath));

        /// <summary>Тестовый вариант раскладки — в свою сцену, рабочая Z1 не трогается</summary>
        public static string BuildVariant(string layoutFile, string targetScene)
        {
            string prevScene = scenePath, prevData = DataFolder, prevLayout = LayoutFile;
            scenePath = targetScene;
            DataFolder = targetScene.Substring(0, targetScene.Length - ".unity".Length);
            LayoutFile = layoutFile;
            try { return Build(false); }
            finally { scenePath = prevScene; DataFolder = prevData; LayoutFile = prevLayout; }
        }

        /// <summary>
        /// Только дом с участком — в уже открытой сцене зоны, без пересборки (ручные правки зоны — гнёзда мороков и т. п. — целы):
        /// старая группа Home заменяется новой по раскладке, точка входа и безопасная зона мира обновляются, NavMesh перепекается
        /// </summary>
        public static string RebuildHomeInOpenScene(string layoutFile)
        {
            if (EditorApplication.isPlaying) return "[Z1] Play mode — skip";
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            string prevScene = scenePath, prevData = DataFolder, prevLayout = LayoutFile;
            scenePath = scene.path;
            DataFolder = scene.path.Substring(0, scene.path.Length - ".unity".Length);
            LayoutFile = layoutFile;
            try
            {
                L = Obj(Parse(File.ReadAllText(Path.Combine(Directory.GetParent(Application.dataPath).FullName, LayoutFile))));
                ReadLayout();
                kit = LevelKit3D.Find();
                wallLayer = PieceAuthoring3D.LayerOrDefault(kit.wallLayer);
                groundLayer = PieceAuthoring3D.LayerOrDefault(kit.groundLayer);
                ignoreLayer = LayerMask.NameToLayer("Ignore Raycast");
                rng = new System.Random(20261124);
                var root = GameObject.Find("Z1_Opushka");
                if (root == null) return "[Z1] Нет корня Z1_Opushka";
                terrain = root.GetComponentInChildren<Terrain>();
                var old = root.transform.Find("Home");
                int index = old != null ? old.GetSiblingIndex() : root.transform.childCount;
                if (old != null) Object.DestroyImmediate(old.gameObject);
                var group = Group(root.transform, "Home");
                group.SetSiblingIndex(index);
                var entry = BuildHome(group);
                var world = root.GetComponent<World3D>();
                if (world != null)
                {
                    var so = new SerializedObject(world);
                    so.FindProperty("playerSpawn").objectReferenceValue = entry;
                    so.FindProperty("wakePoint").objectReferenceValue = entry;
                    so.FindProperty("safeZone").boundsValue = new Bounds(new Vector3(homeOrigin.x, 0f, homeOrigin.y), new Vector3(HomeHalfW * 2f, 10f, HomeHalfD * 2f));
                    so.ApplyModifiedPropertiesWithoutUndo();
                }
                var oldBlock = root.transform.Find("SafeZone_NavBlock");
                if (oldBlock != null) Object.DestroyImmediate(oldBlock.gameObject);
                foreach (var srf in root.GetComponents<Unity.AI.Navigation.NavMeshSurface>()) { srf.RemoveData(); Object.DestroyImmediate(srf); }
                BakeNavMesh(root);
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                return $"[Z1] Home rebuilt in {scene.name} ({homeStyle})";
            }
            finally { scenePath = prevScene; DataFolder = prevData; LayoutFile = prevLayout; }
        }

        /// <summary>prompt = false — для eval (без окон). Возвращает сводку</summary>
        public static string Build(bool prompt)
        {
            if (prompt)
            {
                if (!EditorUtility.DisplayDialog("Блокинг Z1",
                        "Сцена Isometric3D_Z1 будет собрана заново — ручные правки в ней пропадут. Продолжить?", "Собрать", "Отмена"))
                    return "cancelled";
                if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return "cancelled";
            }
            else
            {
                for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
                {
                    var open = UnityEngine.SceneManagement.SceneManager.GetSceneAt(i);
                    if (open.isDirty && open.path != scenePath) return $"[Z1] Unsaved scene {open.path} — save it first";
                }
            }

            string projectRoot = Directory.GetParent(Application.dataPath).FullName;
            string layoutPath = Path.Combine(projectRoot, LayoutFile);
            string placedPath = layoutPath.Substring(0, layoutPath.Length - 5) + ".placed.json";
            if (!File.Exists(placedPath)) return "[Z1] No " + placedPath + " — run Tools/LevelDesign/zone_plan.py first";
            L = Obj(Parse(File.ReadAllText(layoutPath)));
            var placed = Obj(Parse(File.ReadAllText(placedPath)));
            ReadLayout();

            kit = LevelKit3D.Find();
            wallLayer = PieceAuthoring3D.LayerOrDefault(kit.wallLayer);
            groundLayer = PieceAuthoring3D.LayerOrDefault(kit.groundLayer);
            ignoreLayer = LayerMask.NameToLayer("Ignore Raycast");
            rng = new System.Random(20261124);

            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(scenePath) != null) AssetDatabase.DeleteAsset(scenePath);
            AssetDatabase.CopyAsset(GameScenePath, scenePath);
            var scene = EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            var generator = Object.FindFirstObjectByType<LevelGenerator3D>();
            if (generator != null) Object.DestroyImmediate(generator.gameObject);
            if (!AssetDatabase.IsValidFolder(DataFolder)) AssetDatabase.CreateFolder("Assets/Scenes", Path.GetFileName(DataFolder));

            var root = new GameObject("Z1_Opushka");
            var world = root.AddComponent<World3D>();

            BuildGround(root.transform);
            BuildWater(Group(root.transform, "Water"));
            BuildBounds(Group(root.transform, "Bounds (невидимые края)"));
            var entry = BuildHome(Group(root.transform, "Home"));
            BuildPlaces(Group(root.transform, "Places"));
            BuildMinorLandmarks(Group(root.transform, "MinorLandmarks"));
            int trees = BuildPlacedTrees(Group(root.transform, "Trees"), placed);
            int edge = BuildEdgeThicket(Group(root.transform, "EdgeThicket (за краем)"));
            int decor = 0; // Трава объектами заменена деталями террейна (ZoneArt3D)
            int res = BuildResources(Group(root.transform, "Resources"));
            int spirits = BuildSpirits(Group(root.transform, "Monsters"));
            Debug.Log(ZoneArt3D.Apply(root.transform, L, false)); // Природа Hunyuan, слои земли, трава, туман в низинах

            root.AddComponent<Inventory3D>();
            root.AddComponent<Mana3D>();
            root.AddComponent<Firefly3D>();
            if (WorldVillage3D.Available) root.AddComponent<WindowGlow3D>();

            var so = new SerializedObject(world);
            so.FindProperty("playerSpawn").objectReferenceValue = entry;
            so.FindProperty("wakePoint").objectReferenceValue = entry;
            so.FindProperty("safeZone").boundsValue = new Bounds(new Vector3(homeOrigin.x, 0f, homeOrigin.y),
                new Vector3(HomeHalfW * 2f, 10f, HomeHalfD * 2f));
            so.FindProperty("wallMask").intValue = 1 << wallLayer;
            so.ApplyModifiedPropertiesWithoutUndo();

            var dayNight = root.AddComponent<DayNight3D>();
            var sunGo = GameObject.Find("Directional Light");
            var dnSo = new SerializedObject(dayNight);
            dnSo.FindProperty("sun").objectReferenceValue = sunGo != null ? sunGo.GetComponent<Light>() : null;
            dnSo.ApplyModifiedPropertiesWithoutUndo();

            var cameraSystem = Object.FindFirstObjectByType<Core.CameraSystem3D>();
            if (cameraSystem != null)
            {
                var camSo = new SerializedObject(cameraSystem);
                camSo.FindProperty("place").enumValueIndex = (int)Core.CameraProfile3D.Place.Forest;
                camSo.ApplyModifiedPropertiesWithoutUndo();
            }

            BakeNavMesh(root);
            EditorSceneManager.SaveScene(scene);
            LevelPieces3DBuilder.AddSceneToBuildSettings(scenePath);
            return $"[Z1] Built {scenePath}: trees {trees}, edge {edge}, decor {decor}, resources {res}, spirits {spirits}, relief {relief}";
        }

        // --- Раскладка ------------------------------------------------------------------------

        private static void ReadLayout()
        {
            size = V2(Get(L, "size"));
            var home = Obj(Get(L, "home"));
            var pl = Arr(Get(home, "plot"));
            plot = new Rect(F(pl[0]), F(pl[1]), F(pl[2]), F(pl[3]));
            homeOrigin = plot.center;
            homeStyle = Get(home, "style") != null ? S(Get(home, "style")) : "";
            relief = Get(L, "walkable_relief") is bool b && b;
            var rv = Obj(Get(L, "ravine")); ravine = Line(Get(rv, "pts")); ravineW = F(Get(rv, "width"));
            var ri = Obj(Get(L, "river")); river = Line(Get(ri, "pts")); riverW = F(Get(ri, "width"));
            var rise = Obj(Arr(Get(L, "rises"))[0]); riseC = V2(Get(rise, "center")); riseR = F(Get(rise, "r")); riseH = Get(rise, "h") != null ? F(Get(rise, "h")) : 2f;
            risePlateau = Get(rise, "plateau") != null ? F(Get(rise, "plateau")) : 0f;
            var hol = Obj(Arr(Get(L, "hollows"))[0]); hollowC = V2(Get(hol, "center")); hollowR = F(Get(hol, "r"));
            paths.Clear();
            foreach (var o in Arr(Get(L, "paths"))) paths.Add((Line(Get(Obj(o), "pts")), S(Get(Obj(o), "kind"))));
            forestPolys.Clear(); bushPolys.Clear();
            foreach (var o in Arr(Get(L, "forest")))
            {
                var area = Obj(o);
                string kind = S(Get(area, "kind"));
                if (kind == "forest") forestPolys.Add(Line(Get(area, "poly")));
                else if (kind == "bushes") bushPolys.Add(Line(Get(area, "poly")));
            }
            pois.Clear();
            foreach (var o in Arr(Get(L, "pois"))) pois.Add((V2(Get(Obj(o), "pos")), 6f));
            treeSpots.Clear();
            bounds = Get(L, "bounds") != null ? Line(Get(L, "bounds")) : null;
        }

        private static float PathHalf(string kind) => kind == "main" ? 1.5f : kind == "side" ? 0.9f : 0.5f;
        private static bool InZone(Vector2 p) => p.x >= 0f && p.y >= 0f && p.x <= size.x && p.y <= size.y;
        private static float Dist(Vector2 p, Vector2[] line) => WorldGround3D.DistanceToPolyline(p, line);

        private static float NearPath(Vector2 p)
        {
            float best = 1e9f;
            foreach (var (line, kind) in paths) best = Mathf.Min(best, Dist(p, line) - PathHalf(kind));
            return best;
        }

        private static bool Inside(Vector2 p, Vector2[] poly)
        {
            bool c = false;
            for (int i = 0, j = poly.Length - 1; i < poly.Length; j = i++)
            {
                if ((poly[i].y > p.y) != (poly[j].y > p.y) &&
                    p.x < (poly[j].x - poly[i].x) * (p.y - poly[i].y) / (poly[j].y - poly[i].y) + poly[i].x) c = !c;
            }
            return c;
        }

        private static bool InForest(Vector2 p)
        {
            foreach (var poly in forestPolys) if (Inside(p, poly)) return true;
            return false;
        }

        private static float DistToRect(Vector2 p, Rect r)
        {
            float dx = Mathf.Max(r.xMin - p.x, 0f, p.x - r.xMax), dz = Mathf.Max(r.yMin - p.y, 0f, p.y - r.yMax);
            return Mathf.Sqrt(dx * dx + dz * dz);
        }

        // --- Земля ----------------------------------------------------------------------------

        /// <summary>Высота рельефа, м. Проходимые склоны ≤ ~12° (правило К3 — до 30°), овраг — обрыв ~70°</summary>
        private static float HeightAt(Vector2 p)
        {
            float h = 0f;
            if (relief)
            {
                h += (Mathf.PerlinNoise(p.x * 0.035f + 3f, p.y * 0.035f + 7f) - 0.5f) * 1.6f; // Бугры луга ±0,8 м
                float dr = Vector2.Distance(p, riseC);
                h += ZoneArt3D.RiseProfile(dr, riseR, riseH, risePlateau); // Бугор дуба (+3 м, плоская вершина)
                h += ZoneArt3D.RidgeHeight(L, p); // Гривки — укрытия для крадущейся
            }
            // Участок дома ровный (сцена дома и фасад собраны на y = 0), к краю — плавно
            h *= Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(1f, 8f, DistToRect(p, plot)));
            // За краем зоны: на север (за оврагом — бор Z2) и на восток — подъём; на юг и запад — ровно (К1)
            if (p.y > size.y + 6f) h += Mathf.SmoothStep(0f, 3.5f, (p.y - size.y - 6f) / 14f);
            if (p.x > size.x) h += Mathf.SmoothStep(0f, 2.5f, (p.x - size.x) / 12f);
            // Ложбина −2 м (за стеной тумана)
            float dh = Vector2.Distance(p, hollowC);
            if (dh < hollowR) h = Mathf.Lerp(h, -2f, Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(hollowR, hollowR * 0.4f, dh)));
            // Овраг 3,5 м с крутыми краями, русло реки 2,2 м
            float dv = Dist(p, ravine);
            h = Mathf.Lerp(h, -3.5f, Mathf.InverseLerp(ravineW * 0.5f + 0.6f, ravineW * 0.5f - 0.4f, dv));
            float dw = Dist(p, river);
            h = Mathf.Lerp(h, -2.2f, Mathf.InverseLerp(riverW * 0.5f + 1.2f, riverW * 0.5f - 0.8f, dw));
            return h;
        }

        private static int LayerAt(Vector2 p)
        {
            if (plot.Contains(p)) return WorldGround3D.Yard;
            if (Dist(p, ravine) < ravineW * 0.5f + 0.3f || Dist(p, river) < riverW * 0.5f + 0.5f) return WorldGround3D.Dirt;
            if (!InZone(p) || InForest(p)) return WorldGround3D.Forest;
            foreach (var poly in bushPolys) if (Inside(p, poly)) return WorldGround3D.Forest;
            return WorldGround3D.Meadow;
        }

        private static void BuildGround(Transform root)
        {
            var lines = new List<(Vector2[], float, float)>();
            foreach (var (line, kind) in paths)
            {
                float half = PathHalf(kind);
                lines.Add((line, half - 0.4f, half + 0.4f));
            }
            var door = homeOrigin + HomeDoor + new Vector2(0f, -0.5f);
            var gate = homeOrigin + HomeGate + new Vector2(0f, 0.5f);
            lines.Add((new[] { door, gate }, 0.6f, 1.2f));
            var areas = new List<Rect>
            {
                new Rect(homeOrigin.x + HomeGarden.xMin - 0.6f, homeOrigin.y + HomeGarden.yMin - 0.6f,
                    HomeGarden.width + 1.2f, HomeGarden.height + 1.2f),
                new Rect(homeOrigin.x + HomeWell.x - 2f, homeOrigin.y + HomeWell.y - 2f, 4f, 4f),
            };
            var go = WorldGround3D.BuildRelief(root, new Vector2(-Margin, -Margin), size + Vector2.one * (Margin * 2f), MinH, MaxH,
                HeightAt, LayerAt, lines, areas, DataFolder + "/Ground.asset", groundLayer);
            terrain = go.GetComponent<Terrain>();
            terrain.Flush();
        }

        private static float GY(Vector2 p) => terrain.SampleHeight(new Vector3(p.x, 0f, p.y)) + terrain.transform.position.y;
        private static Vector3 G(Vector2 p, float up = 0f) => new Vector3(p.x, GY(p) + up, p.y);

        private static void BuildWater(Transform parent)
        {
            var water = Mat("Z1_Water", new Color(0.22f, 0.42f, 0.6f));
            for (int i = 0; i + 1 < river.Length; i++)
            {
                var a = river[i]; var b = river[i + 1];
                var d = b - a;
                var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
                Object.DestroyImmediate(go.GetComponent<Collider>());
                go.name = "River_" + i;
                go.transform.SetParent(parent, false);
                go.transform.position = new Vector3((a.x + b.x) * 0.5f, -1.35f, (a.y + b.y) * 0.5f);
                go.transform.rotation = Quaternion.LookRotation(new Vector3(d.x, 0f, d.y));
                go.transform.localScale = new Vector3(riverW - 0.4f, 0.1f, d.magnitude + riverW * 0.6f);
                go.GetComponent<Renderer>().sharedMaterial = water;
            }
        }

        // --- Невидимые края (Ignore Raycast: держат героиню и духов, не мешают зрению) -------

        private static void BuildBounds(Transform parent)
        {
            if (bounds != null) // Замкнутый контур из раскладки: все выходы закрыты, пока нет даров
            {
                for (int i = 0; i < bounds.Length; i++) Edge(parent, "Bound_" + i, bounds[i], bounds[(i + 1) % bounds.Length]);
                return;
            }
            Edge(parent, "West", new Vector2(-0.5f, 0f), new Vector2(-0.5f, ravine[0].y));
            Edge(parent, "South", new Vector2(0f, -0.5f), new Vector2(size.x, -0.5f));
            Edge(parent, "East", new Vector2(size.x + 0.5f, 0f), new Vector2(size.x + 0.5f, river[river.Length - 1].y + 2f));
            var ravineEdge = Offset(ravine, ravineW * 0.5f + 0.5f);
            var riverEdge = Offset(river, riverW * 0.5f + 1.3f);
            for (int i = 0; i + 1 < ravineEdge.Length; i++) Edge(parent, "Ravine_" + i, ravineEdge[i], ravineEdge[i + 1]);
            for (int i = 0; i + 1 < riverEdge.Length; i++) Edge(parent, "River_" + i, riverEdge[i], riverEdge[i + 1]);
            Edge(parent, "RavineToRiver", ravineEdge[ravineEdge.Length - 1], riverEdge[0]);
        }

        /// <summary>Ломаная, сдвинутая на d к югу (в сторону зоны)</summary>
        private static Vector2[] Offset(Vector2[] line, float d)
        {
            var r = new Vector2[line.Length];
            for (int i = 0; i < line.Length; i++)
            {
                var a = line[Mathf.Max(0, i - 1)]; var b = line[Mathf.Min(line.Length - 1, i + 1)];
                var dir = (b - a).normalized;
                var n = new Vector2(-dir.y, dir.x);
                if (n.y > 0f) n = -n;
                r[i] = line[i] + n * d;
            }
            return r;
        }

        private static void Edge(Transform parent, string name, Vector2 a, Vector2 b)
        {
            var go = new GameObject("Edge_" + name) { layer = ignoreLayer };
            go.transform.SetParent(parent, false);
            var mid = (a + b) * 0.5f;
            var d = b - a;
            go.transform.position = new Vector3(mid.x, Mathf.Max(GY(a), GY(b)) + 1.5f, mid.y);
            go.transform.rotation = Quaternion.LookRotation(new Vector3(d.x, 0f, d.y));
            var box = go.AddComponent<BoxCollider>();
            box.size = new Vector3(1f, 8f, d.magnitude + 1f);
        }

        // --- Дом снаружи ----------------------------------------------------------------------

        private static Transform BuildHome(Transform parent)
        {
            parent.localPosition = new Vector3(homeOrigin.x, 0f, homeOrigin.y);
            Transform partsGate;
            if (stump) partsGate = HomeStump3D.Build(parent, interior: false).gate;            // Только наружность: внутрь — через калитку, в сцену дома
            else if (cottage) partsGate = HomeCottage3D.Build(parent, interior: false).gate;
            else partsGate = HomeLayout3D.Build(parent, interior: false).gate;
            var gate = new GameObject("GateTrigger (в дом)") { layer = ignoreLayer };
            gate.transform.SetParent(partsGate, false);
            gate.transform.localPosition = new Vector3(0f, 1f, 0.6f);
            var box = gate.AddComponent<BoxCollider>();
            box.size = new Vector3(HomeGateWidth, 2f, 1.2f);
            gate.AddComponent<SceneGate3D>().Configure("Isometric3D_Home", "GateInside");

            var outside = new GameObject("GateOutside").transform; // Точка входа в зону из дома
            outside.SetParent(parent, false);
            outside.localPosition = new Vector3(HomeGate.x, 0f, HomeGate.y - 2.8f);
            Mark(outside.gameObject, LevelMarker3D.Kind.Entry, 0, "Вход в зону из дома (калитка). Сюда ставит переход из сцены дома", true);
            return outside;
        }

        // --- Места паспорта -------------------------------------------------------------------

        private static void BuildPlaces(Transform parent)
        {
            var stone = Mat("Z1_Stone", new Color(0.45f, 0.45f, 0.47f));
            var dark = Mat("Z1_StoneDark", new Color(0.22f, 0.22f, 0.25f));
            var bark = Mat("Z1_Bark", new Color(0.33f, 0.24f, 0.16f));
            foreach (var o in Arr(Get(L, "pois")))
            {
                var poi = Obj(o);
                int id = (int)F(Get(poi, "id"));
                string kind = S(Get(poi, "kind")), label = S(Get(poi, "label"));
                var p = V2(Get(poi, "pos"));
                var go = new GameObject($"{id:00}_{kind}");
                go.transform.SetParent(parent, false);
                go.transform.position = G(p);
                switch (kind)
                {
                    case "landmark": // Старый дуб
                    {
                        go.layer = wallLayer;
                        var col = go.AddComponent<CapsuleCollider>();
                        col.radius = 0.9f; col.height = 6f; col.center = new Vector3(0f, 3f, 0f);
                        WorldNature3D.Place(go.transform, "CommonTree_1", Vector3.zero, rng, 0.72f * 2.4f);
                        go.AddComponent<CutawayOccluder3D>();
                        var ribbon = new[] { Mat("Z1_RibbonRed", new Color(0.75f, 0.15f, 0.12f)), Mat("Z1_RibbonWhite", new Color(0.92f, 0.9f, 0.85f)), Mat("Z1_RibbonAmber", new Color(0.9f, 0.6f, 0.15f)) };
                        for (int i = 0; i < 7; i++)
                        {
                            float a = i * 51f * Mathf.Deg2Rad, r = 1.6f + (i % 3);
                            Piece(go.transform, PrimitiveType.Cube, new Vector3(Mathf.Cos(a) * r, 3.2f + (i % 2), Mathf.Sin(a) * r),
                                new Vector3(0.08f, 0.6f, 0.02f), ribbon[i % 3]);
                        }
                        break;
                    }
                    case "altar":
                    {
                        go.layer = wallLayer;
                        var bowl = Cyl(go.transform, "Base", Vector3.zero, 1.6f, 0.8f, stone, true);
                        bowl.layer = wallLayer;
                        Cyl(go.transform, "Bowl", new Vector3(0f, 0.8f, 0f), 1.3f, 0.12f, dark, false);
                        Piece(go.transform, PrimitiveType.Sphere, new Vector3(0f, 1.05f, 0f), Vector3.one * 0.55f, Unlit("Z1_Fire", new Color(1f, 0.55f, 0.15f)));
                        var light = new GameObject("Fire Light").AddComponent<Light>();
                        light.transform.SetParent(go.transform, false);
                        light.transform.localPosition = new Vector3(0f, 1.6f, 0f);
                        light.type = LightType.Point; light.color = new Color(1f, 0.65f, 0.3f); light.range = 8f; light.intensity = 3f;
                        break;
                    }
                    case "spirit": // Ведьмин круг: грибы и камни
                        for (int i = 0; i < 12; i++)
                        {
                            float a = i * 30f * Mathf.Deg2Rad;
                            var q = p + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * 3.2f;
                            WorldNature3D.Place(go.transform, i % 3 == 0 ? "Pebble_Round_3" : "Mushroom_Common", G(q) - go.transform.position, rng, i % 3 == 0 ? 1.2f : 0.9f);
                        }
                        break;
                    case "grave":
                    {
                        var slab = Box(go.transform, "Slab", new Vector3(0f, 0.55f, 0f), new Vector3(0.9f, 1.1f, 0.25f), dark, true);
                        slab.layer = wallLayer;
                        Piece(go.transform, PrimitiveType.Cube, new Vector3(0f, 0.75f, -0.14f), new Vector3(0.3f, 0.3f, 0.02f), Unlit("Z1_KinSign", new Color(0.85f, 0.95f, 0.8f)));
                        if (id == 4) // Упавшая ель у оврага
                        {
                            var log = new GameObject("FallenSpruce") { layer = wallLayer };
                            log.transform.SetParent(go.transform, false);
                            log.transform.localPosition = new Vector3(1.5f, 0f, 0.8f);
                            log.transform.localRotation = Quaternion.Euler(0f, 20f, 0f);
                            var model = WorldNature3D.Place(log.transform, "Pine_2", Vector3.zero, rng, 0.72f, false);
                            if (model != null) model.transform.localRotation = Quaternion.Euler(0f, 0f, -90f) * model.transform.localRotation;
                            var c = log.AddComponent<BoxCollider>();
                            c.center = new Vector3(3f, 0.5f, 0f); c.size = new Vector3(6f, 1f, 1f);
                        }
                        break;
                    }
                    case "gate": // Овраг: корни свисают с дальнего края и не достают (С4). Сторона — к середине зоны
                    {
                        float half = ravineW * 0.5f;
                        var c = Closest(ravine, p);
                        var n = (size * 0.5f - c).normalized;               // С оврага — в зону
                        var t = new Vector2(-n.y, n.x);
                        go.transform.position = G(c + n * (half + 1.5f));
                        var face = Quaternion.LookRotation(new Vector3(-n.x, 0f, -n.y));
                        for (int i = 0; i < 6; i++)
                        {
                            var top = c - n * (half + 0.3f) + t * (-3f + i * 1.2f);
                            var root = Cyl(parent, $"Root_{i}", G(top) + Vector3.down * 0.2f, 0.18f, 3.2f, bark, false);
                            root.transform.rotation = face * Quaternion.Euler(-140f + i * 4f, 0f, (i - 2.5f) * 5f);
                        }
                        break;
                    }
                    case "ford": // Брод (Вода): камни от нашего берега обрываются на середине — течение не пускает
                    {
                        var c = Closest(river, p);
                        var n = (size * 0.5f - c).normalized;
                        go.transform.position = G(c + n * (riverW * 0.5f + 1.8f));
                        for (int i = 0; i < 3; i++)
                        {
                            var q = c + n * (riverW * 0.5f - 0.6f - i * 1.3f) + new Vector2(-n.y, n.x) * ((i % 2) * 0.6f - 0.3f);
                            Piece(parent, PrimitiveType.Sphere, new Vector3(q.x, -1.25f, q.y), new Vector3(1.1f, 0.5f, 0.9f), stone);
                        }
                        break;
                    }
                    case "boulder": // Валун (Психокинез): поперёк тропы, выше роста — не перелезть
                    {
                        var rock = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Isometric3D/Props/RockTall.prefab");
                        if (rock != null)
                        {
                            var r = (GameObject)PrefabUtility.InstantiatePrefab(rock, go.transform);
                            r.transform.localPosition = Vector3.zero;
                            r.transform.localScale = rock.transform.localScale * 2.2f;
                            foreach (var t in r.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = wallLayer;
                        }
                        else Piece(go.transform, PrimitiveType.Sphere, new Vector3(0f, 1.3f, 0f), new Vector3(3.6f, 2.8f, 3.2f), stone);
                        var col = go.AddComponent<CapsuleCollider>();
                        col.radius = 1.8f; col.height = 4f; col.center = new Vector3(0f, 2f, 0f);
                        go.layer = wallLayer;
                        break;
                    }
                    case "fogwall": // Стена тумана (Воздух) на выходе: держит и закрывает обзор
                    {
                        var wall = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
                        wall.name = $"FogWall_{id:00} (Воздух)";
                        wall.layer = wallLayer;
                        wall.transform.SetParent(parent, false);
                        wall.transform.position = new Vector3(p.x, 1f, p.y);
                        wall.transform.localScale = new Vector3(14f, 2f, 7f);
                        Object.DestroyImmediate(wall.GetComponent<Collider>());
                        wall.AddComponent<MeshCollider>().sharedMesh = wall.GetComponent<MeshFilter>().sharedMesh;
                        wall.GetComponent<Renderer>().sharedMaterial = FogMaterial();
                        DressFogWall(wall, 7f);
                        break;
                    }
                    case "deadwall": // Засохшая стена (Исцеление): ряд сухих деревьев поперёк, серая — видна издалека
                    {
                        var dead = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Isometric3D/Props/DeadTree.prefab");
                        var dir = (p - size * 0.5f).normalized;
                        var t = new Vector2(-dir.y, dir.x);
                        for (int i = -3; i <= 3; i++)
                        {
                            var q = p + t * (i * 2.2f) + dir * ((i & 1) * 0.8f);
                            var cell = new GameObject($"Dead_{i + 3}") { layer = wallLayer };
                            cell.transform.SetParent(go.transform, false);
                            cell.transform.position = G(q);
                            if (dead != null)
                            {
                                var d = (GameObject)PrefabUtility.InstantiatePrefab(dead, cell.transform);
                                d.transform.localPosition = Vector3.zero;
                                d.transform.localRotation = Quaternion.Euler(0f, (float)rng.NextDouble() * 360f, 0f);
                                d.transform.localScale = dead.transform.localScale * (1.1f + 0.3f * (float)rng.NextDouble());
                                foreach (var tr in d.GetComponentsInChildren<Transform>(true)) tr.gameObject.layer = wallLayer;
                                foreach (var c in d.GetComponentsInChildren<Collider>()) Object.DestroyImmediate(c);
                                d.AddComponent<CutawayOccluder3D>();
                            }
                            var box = cell.AddComponent<BoxCollider>();
                            box.size = new Vector3(2.4f, 4f, 1.2f); box.center = new Vector3(0f, 2f, 0f);
                            cell.transform.rotation = Quaternion.LookRotation(new Vector3(dir.x, 0f, dir.y));
                        }
                        break;
                    }
                    case "shortcut": // Мост из Z3: поднят на том берегу
                    {
                        var c = Closest(river, p);
                        var bank = c + new Vector2(0f, riverW * 0.5f + 1.2f);
                        var lowBank = c - new Vector2(0f, riverW * 0.5f + 1.8f);
                        go.transform.position = G(lowBank);
                        var postL = Cyl(parent, "Bridge_PostL", G(bank + new Vector2(-2f, 0f)), 0.3f, 4.4f, bark, true);
                        var postR = Cyl(parent, "Bridge_PostR", G(bank + new Vector2(2f, 0f)), 0.3f, 4.4f, bark, true);
                        postL.layer = postR.layer = wallLayer;
                        var deck = Box(parent, "Bridge_Deck (поднят)", G(bank + new Vector2(0f, 0.4f), 3.1f), new Vector3(3.6f, 6f, 0.25f), Mat("Z1_Planks", new Color(0.5f, 0.36f, 0.22f)), true);
                        deck.transform.rotation = Quaternion.Euler(-35f, 0f, 0f); // Наклон к камере: сверху виден настил, а не ребро
                        deck.layer = wallLayer;
                        break;
                    }
                    case "laz": // Нора под корнями, ~0,7 м — героине не пролезть
                    {
                        Piece(go.transform, PrimitiveType.Sphere, new Vector3(0.6f, 0.05f, 0f), new Vector3(1.4f, 1.4f, 1.6f), Unlit("Z1_Hole", new Color(0.03f, 0.03f, 0.03f)));
                        for (int i = 0; i < 3; i++)
                        {
                            var root = Cyl(go.transform, $"Root_{i}", new Vector3(0.2f, 0f, -1.2f + i * 1.2f), 0.25f, 2.6f, bark, false);
                            root.transform.localRotation = Quaternion.Euler(0f, 0f, 35f + i * 5f);
                        }
                        break;
                    }
                }
                bool safe = kind == "altar" || kind == "gate" || kind == "shortcut" || kind == "laz"
                            || kind == "ford" || kind == "boulder" || kind == "fogwall" || kind == "deadwall";
                Mark(go, KindOf(kind), id, label, safe);
            }

            // Стена тумана в ложбине (Воздух): плотная, с краем, держит и закрывает обзор (Т6)
            var fog = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            fog.name = "FogWall_Hollow (Воздух)";
            fog.layer = wallLayer;
            fog.transform.SetParent(parent, false);
            fog.transform.position = new Vector3(hollowC.x, 1f, hollowC.y);
            fog.transform.localScale = new Vector3(hollowR * 2f, 2f, hollowR * 2f);
            Object.DestroyImmediate(fog.GetComponent<Collider>());
            fog.AddComponent<MeshCollider>().sharedMesh = fog.GetComponent<MeshFilter>().sharedMesh;
            fog.GetComponent<Renderer>().sharedMaterial = FogMaterial();
            Mark(fog, LevelMarker3D.Kind.Gate, 0, "Стена тумана — препятствие Воздуха (словарь, Т6). Внутри — могила Превращения", false);
            DressFogWall(fog, hollowR);
        }

        /// <summary>
        /// Вид стены тумана — клочья (префаб FogPatch из M1b) гуще поля, а цилиндр-заглушка остаётся только
        /// невидимой преградой: держит героиню и духов и закрывает обзор, пока дар Воздуха не развеет стену (Т6)
        /// </summary>
        public static GameObject DressFogWall(GameObject wall, float radius)
        {
            var r = wall.GetComponent<Renderer>();
            if (r != null) r.enabled = false;
            var old = wall.transform.parent.Find(wall.name + " — клочья");
            if (old != null) Object.DestroyImmediate(old.gameObject);
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Isometric3D/World/FogPatch.prefab");
            if (prefab == null) { if (r != null) r.enabled = true; return null; } // Нет префаба — оставляем видимую заглушку
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, wall.transform.parent);
            go.name = wall.name + " — клочья";
            var p = wall.transform.position;
            go.transform.position = new Vector3(p.x, 0f, p.z);
            var patch = go.GetComponent<FogPatch3D>();
            if (patch != null)
            {
                var so = new SerializedObject(patch);
                so.FindProperty("size").vector2Value = Vector2.one * (radius * 2f - 1f);
                so.FindProperty("density").floatValue = 45f;      // Гуще обычного пятна (24): стена, а не дымка
                so.FindProperty("alphaScale").floatValue = 2.2f;
                so.FindProperty("height").vector2Value = new Vector2(0.05f, 2.4f); // Выше роста героини — стена
                so.FindProperty("puffSize").vector2Value = new Vector2(4f, 7f);
                so.FindProperty("maxParticles").intValue = 320;
                so.ApplyModifiedPropertiesWithoutUndo();
            }
            return go;
        }

        private static LevelMarker3D.Kind KindOf(string kind) => kind switch
        {
            "landmark" => LevelMarker3D.Kind.Landmark,
            "altar" => LevelMarker3D.Kind.Altar,
            "spirit" => LevelMarker3D.Kind.SpiritPlace,
            "grave" => LevelMarker3D.Kind.Grave,
            "gate" or "ford" or "boulder" or "fogwall" or "deadwall" => LevelMarker3D.Kind.Gate,
            "shortcut" => LevelMarker3D.Kind.Shortcut,
            "laz" => LevelMarker3D.Kind.Laz,
            "clearing" => LevelMarker3D.Kind.Clearing,
            _ => LevelMarker3D.Kind.ViewPoint,
        };

        private static Vector2 Closest(Vector2[] line, Vector2 p)
        {
            Vector2 best = line[0]; float bd = 1e9f;
            for (int i = 0; i + 1 < line.Length; i++)
            {
                var a = line[i]; var ab = line[i + 1] - a;
                float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / ab.sqrMagnitude);
                var c = a + ab * t;
                float d = (c - p).sqrMagnitude;
                if (d < bd) { bd = d; best = c; }
            }
            return best;
        }

        /// <summary>Н3: мелкие приметы вдоль главной тропы через ~22 м, выше тропы по экрану (К1)</summary>
        private static void BuildMinorLandmarks(Transform parent)
        {
            string[] names = { "Межевой камень", "Сломанная телега", "Сухое дерево", "Кострище", "Вешка с лентой", "Поваленная берёза" };
            var wood = Mat("Z1_Wood", new Color(0.45f, 0.33f, 0.2f));
            var birch = Mat("Z1_Birch", new Color(0.85f, 0.83f, 0.78f));
            var ash = Mat("Z1_Ash", new Color(0.15f, 0.14f, 0.13f));
            int n = 0;
            foreach (var (line, kind) in paths)
            {
                if (kind != "main") continue;
                float walked = 0f, next = 15f;
                for (int i = 0; i + 1 < line.Length; i++)
                {
                    var a = line[i]; var b = line[i + 1];
                    float len = Vector2.Distance(a, b);
                    var dir = (b - a) / len;
                    var side = new Vector2(-dir.y, dir.x);
                    if (side.x + side.y < 0f) side = -side; // К северо-востоку — выше по экрану
                    while (next <= walked + len)
                    {
                        var p = a + dir * (next - walked) + side * 3.8f;
                        next += 22f;
                        bool near = DistToRect(p, plot) < 5f || Vector2.Distance(p, hollowC) < hollowR + 3f;
                        foreach (var (q, _) in pois) near |= Vector2.Distance(p, q) < 9f;
                        if (near) continue;
                        int t = n % names.Length;
                        var go = new GameObject($"Minor_{n}_{names[t]}") { layer = wallLayer };
                        go.transform.SetParent(parent, false);
                        go.transform.position = G(p);
                        switch (t)
                        {
                            case 0: WorldNature3D.Rock(go.transform, "Stone", Vector2.zero, new Vector3(0.7f, 1.1f, 0.5f), rng, wallLayer).transform.localPosition = Vector3.zero; break;
                            case 1:
                                Box(go.transform, "Cart", new Vector3(0f, 0.5f, 0f), new Vector3(2.2f, 0.6f, 1.2f), wood, true).layer = wallLayer;
                                var wheel = Cyl(go.transform, "Wheel", new Vector3(1.2f, 0f, 0.7f), 1f, 0.08f, wood, false);
                                wheel.transform.localRotation = Quaternion.Euler(70f, 0f, 0f);
                                break;
                            case 2:
                                var col = go.AddComponent<CapsuleCollider>(); col.radius = 0.3f; col.height = 3f; col.center = Vector3.up * 1.5f;
                                WorldNature3D.Place(go.transform, "DeadTree_2", Vector3.zero, rng, 0.42f);
                                go.AddComponent<CutawayOccluder3D>();
                                break;
                            case 3:
                                Cyl(go.transform, "Ash", Vector3.zero, 1.2f, 0.03f, ash, false);
                                for (int k = 0; k < 7; k++)
                                {
                                    float ang = k * 51f * Mathf.Deg2Rad;
                                    WorldNature3D.Place(go.transform, "Pebble_Round_2", new Vector3(Mathf.Cos(ang) * 0.75f, 0f, Mathf.Sin(ang) * 0.75f), rng, 0.8f);
                                }
                                break;
                            case 4:
                                Cyl(go.transform, "Pole", Vector3.zero, 0.1f, 2.2f, wood, true);
                                Piece(go.transform, PrimitiveType.Cube, new Vector3(0.25f, 2f, 0f), new Vector3(0.5f, 0.22f, 0.02f), Mat("Z1_RibbonRed", new Color(0.75f, 0.15f, 0.12f)));
                                break;
                            default:
                                var log = Cyl(go.transform, "Log", new Vector3(0f, 0.3f, 0f), 0.5f, 4f, birch, true);
                                log.transform.localRotation = Quaternion.Euler(0f, n * 37f, 90f);
                                log.transform.localPosition = new Vector3(0f, 0.25f, 0f);
                                log.layer = wallLayer;
                                break;
                        }
                        Mark(go, LevelMarker3D.Kind.MinorLandmark, 0, names[t] + " — примета на главной тропе (Н3)", false);
                        n++;
                    }
                    walked += len;
                }
            }
        }

        // --- Растительность -------------------------------------------------------------------

        private static int BuildPlacedTrees(Transform parent, Dictionary<string, object> placed)
        {
            int count = 0;
            var bark = Mat("Z1_Bark", new Color(0.33f, 0.24f, 0.16f));
            foreach (var o in Arr(Get(placed, "trees")))
            {
                var t = Obj(o);
                var p = new Vector2(F(Get(t, "x")), F(Get(t, "y")));
                string kind = S(Get(t, "kind"));
                float yaw = F(Get(t, "yaw"));
                var zone = p.y > 150f ? WorldNature3D.Zone.Forest : WorldNature3D.Zone.Meadow;
                GameObject go;
                if (kind == "fallen")
                {
                    go = Cyl(parent, $"Fallen_{count}", G(p, 0.4f), 0.8f, 5f, bark, true);
                    go.transform.rotation = Quaternion.Euler(0f, yaw, 90f);
                    go.transform.position = G(p, 0.4f); // Цилиндр лежит: центр — на высоте радиуса
                    go.layer = wallLayer;
                }
                else if (kind == "dead")
                {
                    go = new GameObject($"Dead_{count}") { layer = wallLayer };
                    go.transform.SetParent(parent, false);
                    go.transform.position = G(p);
                    var col = go.AddComponent<CapsuleCollider>(); col.radius = 0.3f; col.height = 3f; col.center = Vector3.up * 1.5f;
                    WorldNature3D.Place(go.transform, "DeadTree_" + (1 + count % 5), Vector3.zero, rng, 0.42f);
                    go.AddComponent<CutawayOccluder3D>();
                }
                else
                {
                    go = WorldNature3D.Tree(parent, $"Tree_{count}", p, zone, rng, wallLayer);
                    go.transform.position = G(p);
                    if (kind == "young") go.transform.localScale = Vector3.one * 0.62f;
                }
                treeSpots.Add(p);
                count++;
            }
            foreach (var o in Arr(Get(placed, "bushes")))
            {
                var b = Obj(o);
                var p = new Vector2(F(Get(b, "x")), F(Get(b, "y")));
                Bush(parent, $"Bush_{count++}", p, F(Get(b, "r")));
            }
            return count;
        }

        /// <summary>Куст: модель под высоту ~1,2 м и коллайдер — укрытие для крадущейся (Т2: силуэт ~0,9 м)</summary>
        private static void Bush(Transform parent, string name, Vector2 p, float r)
        {
            var go = new GameObject(name) { layer = wallLayer };
            go.transform.SetParent(parent, false);
            go.transform.position = G(p);
            var model = WorldNature3D.Place(go.transform, rng.Next(4) == 0 ? "Bush_Common_Flowers" : "Bush_Common", Vector3.zero, rng, 1f);
            if (model != null)
            {
                var bounds = Bounds(model);
                float k = (1.05f + r * 0.25f) / Mathf.Max(0.05f, bounds.size.y);
                model.transform.localScale *= k;
            }
            var col = go.AddComponent<CapsuleCollider>();
            col.radius = Mathf.Clamp(r * 0.55f, 0.4f, 0.8f); col.height = 1.3f; col.center = Vector3.up * 0.65f;
        }

        /// <summary>Л2: за краем зоны — чаща. Вверху экрана (север, восток) деревья, внизу (юг, запад) — кусты (К1)</summary>
        private static int BuildEdgeThicket(Transform parent)
        {
            int count = 0;
            for (float x = -Margin + 2f; x < size.x + Margin - 2f; x += 4.5f)
            for (float z = -Margin + 2f; z < size.y + Margin - 2f; z += 4.5f)
            {
                var p = new Vector2(x + (float)(rng.NextDouble() * 3 - 1.5), z + (float)(rng.NextDouble() * 3 - 1.5));
                if (p.x > -1f && p.y > -1f && p.x < size.x + 1f && p.y < size.y + 1f) continue; // Зона
                if (Dist(p, ravine) < ravineW * 0.5f + 2f || Dist(p, river) < riverW * 0.5f + 2f) continue;
                if (bounds == null && p.y > ravine[0].y && p.y < size.y + 1f && p.x < size.x) continue; // v1: полоса над зоной до оврага — в зоне
                bool low = p.y < 0f || p.x < 0f;
                if (low)
                {
                    if (rng.NextDouble() < 0.75) { Bush(parent, $"EdgeBush_{count++}", p, 1.2f); }
                }
                else if (rng.NextDouble() < 0.75)
                {
                    var zone = p.y > size.y ? WorldNature3D.Zone.Forest : WorldNature3D.Zone.Meadow;
                    var go = WorldNature3D.Tree(parent, $"EdgeTree_{count++}", p, zone, rng, wallLayer);
                    go.transform.position = G(p);
                }
            }
            return count;
        }

        private static int BuildDecor(Transform parent)
        {
            int before = parent.childCount;
            int n = WorldNature3D.Scatter(parent, size, p =>
                {
                    if (plot.Contains(p)) return WorldNature3D.Zone.Yard;
                    return InForest(p) ? WorldNature3D.Zone.Forest : WorldNature3D.Zone.Meadow;
                },
                p => NearPath(p) > 0.3f && Dist(p, ravine) > ravineW * 0.5f + 0.8f && Dist(p, river) > riverW * 0.5f + 1f
                     && Vector2.Distance(p, hollowC) > hollowR + 0.5f && DistToRect(p, plot) > 1f && NotNearPoi(p, 2.5f),
                1124);
            for (int i = before; i < parent.childCount; i++)
            {
                var t = parent.GetChild(i);
                t.position = new Vector3(t.position.x, GY(new Vector2(t.position.x, t.position.z)), t.position.z);
            }
            return n;
        }

        private static bool NotNearPoi(Vector2 p, float r)
        {
            foreach (var (q, _) in pois) if (Vector2.Distance(p, q) < r) return false;
            return true;
        }

        // --- Ресурсы (паспорт, п. 13) ---------------------------------------------------------

        private static int BuildResources(Transform parent)
        {
            var plan = new (ResourceKind3D kind, int count, System.Func<Vector2> spot)[]
            {
                (ResourceKind3D.Herb, 8, () => new Vector2(Rf(30f, 215f), Rf(15f, 150f))),
                (ResourceKind3D.Mushroom, 5, () => new Vector2(Rf(18f, 32f), Rf(20f, 150f))),
                (ResourceKind3D.Moonflower, 6, () => hollowC + Rot(Rf(0f, 360f)) * Rf(hollowR + 3f, hollowR + 8f)),
            };
            var placed = new List<Vector2>();
            int total = 0;
            foreach (var (kind, count, spot) in plan)
            {
                int made = 0;
                for (int attempt = 0; attempt < 2000 && made < count; attempt++)
                {
                    var p = spot();
                    if (!InZone(p) || NearPath(p) < 1.5f || DistToRect(p, plot) < 4f || !NotNearPoi(p, 6f)) continue;
                    if (Vector2.Distance(p, hollowC) < hollowR + 1f || Dist(p, ravine) < ravineW * 0.5f + 2f) continue;
                    bool crowded = false;
                    foreach (var q in placed) crowded |= Vector2.Distance(p, q) < 6f;
                    foreach (var q in treeSpots) crowded |= Vector2.Distance(p, q) < 2f;
                    if (crowded) continue;
                    placed.Add(p);
                    var go = new GameObject($"{kind}_{made}");
                    go.transform.SetParent(parent, false);
                    go.transform.position = G(p);
                    go.AddComponent<ResourceNode3D>().SetKind(kind);
                    var color = Resources3D.Tint(kind);
                    var mat = Resources3D.IsNight(kind) ? Unlit("World_Res_" + kind + "_Glow", color) : Mat("World_Res_" + kind, color);
                    Piece(go.transform, PrimitiveType.Sphere, new Vector3(0f, kind == ResourceKind3D.Moonflower ? 1.1f : 0.2f, 0f),
                        kind == ResourceKind3D.Moonflower ? new Vector3(0.9f, 0.45f, 0.9f) : new Vector3(0.7f, 0.35f, 0.7f), mat);
                    made++;
                }
                total += made;
            }
            return total;
        }

        private static float Rf(float a, float b) => a + (float)rng.NextDouble() * (b - a);
        private static Vector2 Rot(float deg) => new Vector2(Mathf.Cos(deg * Mathf.Deg2Rad), Mathf.Sin(deg * Mathf.Deg2Rad));

        // --- Духи (ночь) ----------------------------------------------------------------------

        private static int BuildSpirits(Transform parent)
        {
            int i = 0;
            foreach (var o in Arr(Get(L, "night_spirits")))
            {
                var loop = Line(Get(Obj(o), "loop"));
                var go = (GameObject)PrefabUtility.InstantiatePrefab(kit.guardPrefab, parent);
                go.transform.position = G(loop[0], PieceAuthoring3D.BodyHeight);
                go.name = i == 0 ? "Monster_Z1_Oak" : "Monster_Z1_Ravine";
                var guard = go.GetComponent<EnemyAI3D>();
                var route = PieceAuthoring3D.CreateRoute(guard, PatrolRoute3D.RouteMode.Loop, loop);
                route.name = "Route_" + go.name;
                for (int k = 0; k < route.transform.childCount; k++)
                {
                    var c = route.transform.GetChild(k);
                    c.position = G(new Vector2(c.position.x, c.position.z));
                }
                go.AddComponent<Monster3D>(); // Ночной
                CharacterModels3D.AttachSpirit(go);
                i++;
            }
            return i;
        }

        // --- NavMesh --------------------------------------------------------------------------

        private static void BakeNavMesh(GameObject root)
        {
            var safe = new GameObject("SafeZone_NavBlock");
            safe.transform.SetParent(root.transform, false);
            var volume = safe.AddComponent<Unity.AI.Navigation.NavMeshModifierVolume>();
            volume.center = new Vector3(homeOrigin.x, 1f, homeOrigin.y - 0.3f);
            volume.size = new Vector3(HomeHalfW * 2f + 0.6f, 4f, HomeHalfD * 2f + 1.2f);
            volume.area = 1;
            var surface = LevelGenerator3D.CreateSurface(root);
            Physics.SyncTransforms();
            surface.BuildNavMesh();
            var path = DataFolder + "/NavMesh.asset";
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(surface.navMeshData, path);
            EditorUtility.SetDirty(surface);
        }

        // --- Детали ---------------------------------------------------------------------------

        private static void Mark(GameObject go, LevelMarker3D.Kind kind, int id, string note, bool safe)
        {
            var m = go.AddComponent<LevelMarker3D>();
            m.kind = kind; m.id = id; m.note = note; m.protectedFromSpirits = safe;
        }

        private static Transform Group(Transform parent, string name)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            return go.transform;
        }

        private static GameObject Box(Transform parent, string name, Vector3 local, Vector3 scale, Material m, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            if (!collider) Object.DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = local;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = m;
            return go;
        }

        /// <summary>Цилиндр от точки основания floor (локально к parent) вверх на height</summary>
        private static GameObject Cyl(Transform parent, string name, Vector3 floor, float diameter, float height, Material m, bool collider)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = name;
            if (!collider) Object.DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = floor + Vector3.up * (height * 0.5f);
            go.transform.localScale = new Vector3(diameter, height * 0.5f, diameter);
            go.GetComponent<Renderer>().sharedMaterial = m;
            return go;
        }

        private static void Piece(Transform parent, PrimitiveType type, Vector3 local, Vector3 scale, Material m)
        {
            var go = GameObject.CreatePrimitive(type);
            Object.DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(parent, false);
            go.transform.localPosition = local;
            go.transform.localScale = scale;
            go.GetComponent<Renderer>().sharedMaterial = m;
        }

        private static Bounds Bounds(GameObject go)
        {
            var rs = go.GetComponentsInChildren<Renderer>();
            var b = rs[0].bounds;
            foreach (var r in rs) b.Encapsulate(r.bounds);
            return b;
        }

        private static Material Mat(string name, Color color) => LevelPieces3DBuilder.BuildAssets.Lit(name, color);

        private static Material Unlit(string name, Color color)
        {
            var path = "Assets/Prefabs/Isometric3D/Materials/" + name + ".mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
            m.SetColor("_BaseColor", color);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        /// <summary>Полупрозрачный светлый туман с лёгким свечением (создаётся один раз — правится в инспекторе)</summary>
        private static Material FogMaterial()
        {
            const string path = "Assets/Prefabs/Isometric3D/Materials/Z1_FogWall.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            m.SetFloat("_Surface", 1f);
            m.SetFloat("_Blend", 0f);
            m.SetOverrideTag("RenderType", "Transparent");
            m.SetInt("_SrcBlend", (int)UnityEngine.Rendering.BlendMode.SrcAlpha);
            m.SetInt("_DstBlend", (int)UnityEngine.Rendering.BlendMode.OneMinusSrcAlpha);
            m.SetInt("_ZWrite", 0);
            m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.renderQueue = (int)UnityEngine.Rendering.RenderQueue.Transparent;
            m.SetColor("_BaseColor", new Color(0.86f, 0.89f, 0.96f, 0.72f));
            m.EnableKeyword("_EMISSION");
            m.SetColor("_EmissionColor", new Color(0.3f, 0.32f, 0.38f));
            AssetDatabase.CreateAsset(m, path);
            return m;
        }
    }
}
