using System.Collections.Generic;
using StealthCastle.Isometric3D.Enemies;
using StealthCastle.Isometric3D.World;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// W1: сцена постоянного мира серыми коробками. Карта 9×8 клеток по 12 м (108×96 м):
    /// юг — дом с участком (безопасный хаб), за калиткой луг; запад — лес; восток — деревня;
    /// север — руины замка из готовых кусков P12–P20 со своими стражами.
    /// Инфраструктура (менеджер, героиня, камера, UI, F1/F8) копируется из сцены забега, генератор убирается.
    /// Сцена генерируется целиком: правки руками затрёт пересборка.
    /// </summary>
    public static class WorldScene3DBuilder
    {
        public const string ScenePath = "Assets/Scenes/Isometric3D_World.unity";
        private const string GameScenePath = "Assets/Scenes/Isometric3D_Game.unity";
        private const string DataFolder = "Assets/Scenes/Isometric3D_World";
        private const float Cell = LevelPiece3D.Size;
        private const int MapW = 9, MapH = 8;

        private enum Region { Yard, Meadow, Forest, Village, Ruins }

        // Руины: клетка → кусок и открытые проёмы
        private static readonly (int x, int z, string piece, string open)[] RuinPieces =
        {
            (4, 5, "P20_Pass_NS", "NS"),
            (4, 6, "P12_Courtyard", "NESW"),
            (3, 6, "P14_Kitchen", "EW"),
            (5, 6, "P15_Vault", "EW"),
            (4, 7, "P13_Barracks", "S"),
        };

        // S3: дом в лесу — вид снаружи той же раскладки, что в сцене дома (HomeLayout3D), на месте бывшей деревни.
        // Ориентация та же, что в сцене дома: калитка на юг, к камере. Перенести дом = поменять HomeOrigin
        private static readonly Vector2 HomeOrigin = new Vector2(88f, 50f);
        private static Vector2 HomeGate => HomeOrigin + HomeLayout3D.GateCenter;
        private static readonly Vector2 GateOutsideLocal = new Vector2(2f, -13.8f);
        private static bool InHomeYard(Vector2 p, float margin = 0f) =>
            Mathf.Abs(p.x - HomeOrigin.x) < HomeLayout3D.HalfW + margin && Mathf.Abs(p.y - HomeOrigin.y) < HomeLayout3D.HalfD + margin;
        // Тропа: калитка дома → луг → вход в руины
        private static readonly Vector2[] HomePath =
            { new Vector2(90f, 38.5f), new Vector2(86f, 31f), new Vector2(70f, 33f), new Vector2(57f, 41f), new Vector2(54f, 59f) };

        private static readonly Vector2[] VillageHouses =
            { new(80, 32), new(97, 34), new(82, 50), new(99, 52), new(89, 65) };

        private static readonly Vector2[][] Routes =
        {
            new Vector2[] { new(8, 30), new(28, 30), new(28, 50), new(8, 50) },  // Лес, юг
            new Vector2[] { new(8, 62), new(28, 64), new(26, 88), new(8, 86) },  // Лес, север
            new Vector2[] { new(78, 12), new(102, 12), new(102, 26), new(80, 26) }, // Восточный лес у дома (бывшая деревня)
            new Vector2[] { new(44, 34), new(64, 34), new(64, 46), new(44, 46) },  // Луг у калитки (W3)
        };

        private static readonly List<(Vector2 p, float r)> clear = new();
        private static LevelKit3D kit;
        private static int wallLayer, groundLayer;

        [MenuItem("StealthCastle/3D/World/Build World Scene")]
        public static void Build() => Build(true);

        /// <summary>
        /// prompt = false — для автоматизации (eval): без модального окна. Несохранённые правки самой сцены мира
        /// отбрасываются (она всё равно пересобирается), другой несохранённой сцены — сборка отменяется
        /// </summary>
        public static void Build(bool prompt)
        {
            if (prompt)
            {
                if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            }
            else
            {
                for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
                {
                    var open = UnityEngine.SceneManagement.SceneManager.GetSceneAt(i);
                    if (open.isDirty && open.path != ScenePath)
                    {
                        Debug.LogError($"[World3D] Unsaved scene {open.path} — save it first, build cancelled");
                        return;
                    }
                }
            }
            kit = LevelKit3D.Find();
            wallLayer = PieceAuthoring3D.LayerOrDefault(kit.wallLayer);
            groundLayer = PieceAuthoring3D.LayerOrDefault(kit.groundLayer);

            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath) != null) AssetDatabase.DeleteAsset(ScenePath);
            AssetDatabase.CopyAsset(GameScenePath, ScenePath);
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var generator = Object.FindFirstObjectByType<LevelGenerator3D>();
            if (generator != null) Object.DestroyImmediate(generator.gameObject);

            var root = new GameObject("World");
            var world = root.AddComponent<World3D>();
            FillClearPoints();

            if (!AssetDatabase.IsValidFolder(DataFolder)) AssetDatabase.CreateFolder("Assets/Scenes", "Isometric3D_World");
            BuildGround(root.transform);
            BuildBorder(Group(root, "Border"));
            var spawn = BuildHomeFacade(Group(root, "Home"));
            BuildRuins(Group(root, "Ruins"));
            BuildTrees(Group(root, "Trees"));
            BuildDecor(Group(root, "Decor"));
            BuildResources(Group(root, "Resources")); // W5
            root.AddComponent<Inventory3D>();
            root.AddComponent<Mana3D>();      // Мана — ресурс вылазки
            root.AddComponent<Firefly3D>();   // Светлячок вместо фонаря
            // Сохранение мира — в GameSession3D (живёт между сценами, создаётся сам)
            if (WorldVillage3D.Available) root.AddComponent<WindowGlow3D>(); // Окна светятся ночью
            BuildGuards(Group(root, "Monsters"));
            BuildLabels(Group(root, "Labels"));

            var so = new SerializedObject(world);
            so.FindProperty("playerSpawn").objectReferenceValue = spawn;
            so.FindProperty("wakePoint").objectReferenceValue = spawn; // До S4: поимка в лесу — утро у калитки дома
            so.FindProperty("safeZone").boundsValue = new Bounds(new Vector3(HomeOrigin.x, 0f, HomeOrigin.y),
                new Vector3(HomeLayout3D.HalfW * 2f, 10f, HomeLayout3D.HalfD * 2f)); // Монстры не заходят во двор дома
            so.FindProperty("wallMask").intValue = 1 << wallLayer;
            so.ApplyModifiedPropertiesWithoutUndo();

            // W2: сутки. Дневной свет — Directional Light из сцены забега, ночь считается от него
            var dayNight = root.AddComponent<DayNight3D>();
            var sunGo = GameObject.Find("Directional Light");
            var dnSo = new SerializedObject(dayNight);
            dnSo.FindProperty("sun").objectReferenceValue = sunGo != null ? sunGo.GetComponent<Light>() : null;
            dnSo.ApplyModifiedPropertiesWithoutUndo();

            // Камера ближе и ниже, чем в забеге (22 м, 50°): видны и героиня, и дух целиком, читаются силуэты и окружение,
            // и остаётся обзор, чтобы заметить угрозу заранее (сравнения 22/14/8 м и 50/42/35°; автор выбрал 15 м, 38°)
            var cameraSystem = Object.FindFirstObjectByType<Core.CameraSystem3D>();
            if (cameraSystem != null)
            {
                var camSo = new SerializedObject(cameraSystem);
                // Т5: наклон, дистанция и сдвиг кадра — из профиля камеры (Resources/CameraProfile3D, вид «Лес»)
                camSo.FindProperty("place").enumValueIndex = (int)Core.CameraProfile3D.Place.Forest;
                camSo.ApplyModifiedPropertiesWithoutUndo();
            }

            BakeNavMesh(root);
            EditorSceneManager.SaveScene(scene);
            LevelPieces3DBuilder.AddSceneToBuildSettings(ScenePath);
            Debug.Log($"[World3D] Scene built: {ScenePath}");
        }

        [MenuItem("StealthCastle/3D/World/Open and Play")]
        public static void OpenAndPlay()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath) == null) Build();
            else EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            EditorApplication.isPlaying = true;
        }

        // --- Карта ---------------------------------------------------------------------------

        private static Region RegionOf(int x, int z)
        {
            foreach (var r in RuinPieces) if (r.x == x && r.z == z) return Region.Ruins;
            if (x >= 3 && x <= 5 && z <= 5) return Region.Meadow;   // Бывший двор и луг
            if (x >= 6 && z >= 2 && z <= 5) return Region.Meadow;   // Луг вокруг дома (бывшая деревня)
            return Region.Forest;
        }

        private static Region RegionAt(Vector2 p) =>
            InHomeYard(p) ? Region.Yard : RegionOf(Mathf.FloorToInt(p.x / Cell), Mathf.FloorToInt(p.y / Cell));

        private static void FillClearPoints()
        {
            clear.Clear();
            clear.Add((HomeOrigin + GateOutsideLocal, 4f)); // Перед калиткой дома
            for (int i = 0; i + 1 < HomePath.Length; i++)
                for (float k = 0f; k <= 1f; k += 0.1f) clear.Add((Vector2.Lerp(HomePath[i], HomePath[i + 1], k), 1.6f)); // Тропа
            clear.Add((new Vector2(54, 60), 3f));   // Вход в руины
            clear.Add((new Vector2(36, 78), 3f));   // Руины → лес (запад)
            clear.Add((new Vector2(72, 78), 3f));   // Руины → лес (восток)
            foreach (var route in Routes) foreach (var p in route) clear.Add((p, 1.8f));
        }

        private static bool IsClear(Vector2 p, float extra)
        {
            foreach (var (c, r) in clear) if ((p - c).sqrMagnitude < (r + extra) * (r + extra)) return false;
            return true;
        }

        private static void BuildGround(Transform root)
        {
            if (WorldGround3D.Available)
            {
                // Terrain: зоны с мягкими краями, тропинки; под руинами опущен (у кусков свой пол)
                var paths = new List<Vector2[]>
                {
                    new[] { HomeOrigin + HomeLayout3D.DoorCenter + new Vector2(0f, -0.5f), HomeGate + new Vector2(0f, 0.5f) }, // Дверь → калитка
                    HomePath, // Калитка → луг → руины
                };
                var areas = new List<Rect>
                {
                    new Rect(HomeOrigin.x + HomeLayout3D.GardenRect.xMin - 0.6f, HomeOrigin.y + HomeLayout3D.GardenRect.yMin - 0.6f,
                        HomeLayout3D.GardenRect.width + 1.2f, HomeLayout3D.GardenRect.height + 1.2f), // Грядки
                    new Rect(HomeOrigin.x + HomeLayout3D.WellCenter.x - 2f, HomeOrigin.y + HomeLayout3D.WellCenter.y - 2f, 4f, 4f), // У колодца
                };
                WorldGround3D.Build(root, new Vector2(MapW * Cell, MapH * Cell), p => RegionAt(p) switch
                {
                    Region.Ruins => WorldGround3D.Ruins,
                    Region.Forest => WorldGround3D.Forest,
                    Region.Village => WorldGround3D.Dirt,
                    Region.Yard => WorldGround3D.Yard,
                    _ => WorldGround3D.Meadow,
                }, paths, areas, DataFolder + "/Ground.asset", groundLayer);
                return;
            }

            var group = Group(root.gameObject, "Ground");
            var materials = new Dictionary<Region, Material>
            {
                [Region.Yard] = Mat("World_Yard", new Color(0.42f, 0.55f, 0.32f)),
                [Region.Meadow] = Mat("World_Meadow", new Color(0.36f, 0.48f, 0.28f)),
                [Region.Forest] = Mat("World_Forest", new Color(0.2f, 0.3f, 0.18f)),
                [Region.Village] = Mat("World_Village", new Color(0.45f, 0.4f, 0.3f)),
            };
            for (int x = 0; x < MapW; x++)
            for (int z = 0; z < MapH; z++)
            {
                var region = RegionOf(x, z);
                if (region == Region.Ruins) continue; // У кусков свой пол
                var tile = Box(group, $"Ground_{x}_{z}_{region}", new Vector3(x * Cell + 6f, -0.1f, z * Cell + 6f),
                    new Vector3(Cell, 0.2f, Cell), materials[region]);
                tile.layer = groundLayer;
            }
        }

        private static void BuildBorder(Transform parent)
        {
            // Край мира: каменная стена по периметру, сегменты по 12 м (один размер — один меш в WallMeshes)
            for (int i = 0; i < MapW; i++)
            {
                Wall(parent, $"Border_S{i}", new Vector2(i * Cell + 6f, -0.5f), new Vector3(Cell, 3f, 1f), WallBlock3D.Style.Stone);
                Wall(parent, $"Border_N{i}", new Vector2(i * Cell + 6f, MapH * Cell + 0.5f), new Vector3(Cell, 3f, 1f), WallBlock3D.Style.Stone);
            }
            for (int i = 0; i < MapH; i++)
            {
                Wall(parent, $"Border_W{i}", new Vector2(-0.5f, i * Cell + 6f), new Vector3(1f, 3f, Cell), WallBlock3D.Style.Stone);
                Wall(parent, $"Border_E{i}", new Vector2(MapW * Cell + 0.5f, i * Cell + 6f), new Vector3(1f, 3f, Cell), WallBlock3D.Style.Stone);
            }
        }

        /// <summary>Дом 16×10 м с дверью на север, участок 36×24 м за низким забором, калитка напротив двери</summary>
        /// <summary>
        /// S3: дом снаружи — та же раскладка HomeLayout3D, что в сцене дома, без интерьера. В калитке — переход
        /// в сцену дома; перед калиткой — метка GateOutside, где героиня появляется, выходя из дома
        /// </summary>
        private static Transform BuildHomeFacade(Transform parent)
        {
            parent.localPosition = new Vector3(HomeOrigin.x, 0f, HomeOrigin.y);
            var parts = HomeLayout3D.Build(parent, interior: false);

            var gate = new GameObject("GateTrigger (в дом)");
            gate.layer = LayerMask.NameToLayer("Ignore Raycast"); // Не мешает зрению стражей и проходимости
            gate.transform.SetParent(parts.gate, false);
            gate.transform.localPosition = new Vector3(0f, 1f, 0.6f); // Сразу за линией забора, внутри двора
            var box = gate.AddComponent<BoxCollider>();
            box.size = new Vector3(HomeLayout3D.GateWidth, 2f, 1.2f);
            gate.AddComponent<SceneGate3D>().Configure("Isometric3D_Home", "GateInside");

            var outside = new GameObject("GateOutside").transform;
            outside.SetParent(parent, false);
            outside.localPosition = new Vector3(GateOutsideLocal.x, 0f, GateOutsideLocal.y);
            return outside;
        }

        /// <summary>Декор у дома: двор только на свободных местах, полоса вдоль забора свободна</summary>
        private static bool HomeDecorAllowed(Vector2 p)
        {
            if (!InHomeYard(p, 1.5f)) return true;
            if (!InHomeYard(p)) return false;
            var local = p - HomeOrigin;
            float edge = Mathf.Max(Mathf.Abs(local.x) - HomeLayout3D.HalfW, Mathf.Abs(local.y) - HomeLayout3D.HalfD);
            return edge < -1.5f && !HomeLayout3D.IsReserved(local);
        }

        private static void BuildRuins(Transform parent)
        {
            foreach (var r in RuinPieces)
            {
                var prefab = FindPiece(r.piece);
                if (prefab == null) { Debug.LogError($"[World3D] Piece not found: {r.piece}"); continue; }
                var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
                go.transform.position = new Vector3(r.x * Cell + 6f, 0f, r.z * Cell + 6f);
                var open = new HashSet<ConnectionPoint3D.Dir>();
                foreach (char c in r.open)
                {
                    open.Add(c switch
                    {
                        'N' => ConnectionPoint3D.Dir.North,
                        'E' => ConnectionPoint3D.Dir.East,
                        'S' => ConnectionPoint3D.Dir.South,
                        _ => ConnectionPoint3D.Dir.West,
                    });
                }
                LevelGenerator3D.ApplyDoorways(go, open);
                // W3: стража руин — монстры. Двор (P12) стерегут и днём: опасное место; остальные выходят ночью
                foreach (var guard in go.GetComponentsInChildren<EnemyAI3D>(true))
                {
                    var monster = guard.gameObject.AddComponent<Monster3D>();
                    if (r.piece == "P12_Courtyard") monster.SetSchedule(Monster3D.Schedule.Always);
                }
            }
        }

        private static void BuildVillage(Transform parent)
        {
            for (int i = 0; i < VillageHouses.Length; i++)
            {
                if (WorldVillage3D.Available)
                {
                    WorldVillage3D.House(parent, $"VillageHouse_{i}", VillageHouses[i], new Vector3(8f, 3f, 6f), new Vector2(90f, 44f), 100 + i, wallLayer);
                }
                else Wall(parent, $"VillageHouse_{i}", VillageHouses[i], new Vector3(8f, 3f, 6f), WallBlock3D.Style.Stone);
            }
            Cylinder(parent, "Well (колодец)", new Vector3(90f, 0f, 44f), 1.6f, 1f, Mat("World_Rock", Color.gray));
            var props = new[] { kit.barrelPrefab, kit.cratePrefab, kit.sackPrefab, kit.kegPrefab };
            var spots = new Vector2[] { new(85.5f, 30f), new(92.5f, 36f), new(77f, 46f), new(95f, 48.5f), new(86.5f, 55f), new(104f, 50f), new(84f, 66f), new(94f, 61f) };
            for (int i = 0; i < spots.Length; i++)
            {
                var prefab = props[i % props.Length] != null ? props[i % props.Length] : kit.barrelPrefab;
                Prop(parent, prefab, new Vector3(spots[i].x, 0f, spots[i].y));
            }
        }

        /// <summary>Деревья по сетке 4 м с разбросом: просветы ≥ 1,3 м, проходимо. На лугу редко, в лесу густо</summary>
        private static void BuildTrees(Transform parent)
        {
            var rng = new System.Random(1234);
            var trunk = Mat("World_Trunk", new Color(0.35f, 0.25f, 0.17f));
            var crown = Mat("World_Crown", new Color(0.16f, 0.36f, 0.16f));
            var bushes = new[] { kit.sackPrefab, kit.kegPrefab, kit.barrelPrefab };
            int trees = 0, props = 0;
            bool nature = WorldNature3D.Available;
            var look = new System.Random(4321); // Выбор моделей — отдельно, чтобы места деревьев не сдвинулись
            for (float x = 2f; x < MapW * Cell; x += 4f)
            for (float z = 2f; z < MapH * Cell; z += 4f)
            {
                var p = new Vector2(x + (float)(rng.NextDouble() * 2 - 1), z + (float)(rng.NextDouble() * 2 - 1));
                var region = RegionAt(p);
                double roll = rng.NextDouble();
                float treeChance = region == Region.Forest ? 0.55f : region == Region.Meadow ? 0.08f : 0f;
                if (!IsClear(p, 0.5f) || p.x < 1.5f || p.y < 1.5f || p.x > MapW * Cell - 1.5f || p.y > MapH * Cell - 1.5f) continue;
                if (roll < treeChance && nature)
                {
                    WorldNature3D.Tree(parent, $"Tree_{trees++}", p, ZoneOf(region), look, wallLayer);
                }
                else if (roll < treeChance)
                {
                    var t = Cylinder(parent, $"Tree_{trees++}", new Vector3(p.x, 0f, p.y), 0.7f, 3f, trunk);
                    t.layer = wallLayer;
                    var c = GameObject.CreatePrimitive(PrimitiveType.Sphere);
                    c.name = "Crown";
                    Object.DestroyImmediate(c.GetComponent<Collider>());
                    c.transform.SetParent(t.transform, false);
                    c.transform.localPosition = new Vector3(0f, 1.1f, 0f); // Цилиндр: высота 2 в локальных
                    c.transform.localScale = new Vector3(3.4f, 0.8f, 3.4f);
                    c.GetComponent<Renderer>().sharedMaterial = crown;
                    t.AddComponent<CutawayOccluder3D>(); // Дыра вокруг героини режет ствол и крону
                }
                else if (region != Region.Yard && region != Region.Village && roll < treeChance + 0.08f)
                {
                    // Укрытие и форма для маскировки; позже заменим на кусты и пни
                    var prefab = bushes[props % bushes.Length] ?? kit.barrelPrefab;
                    Prop(parent, prefab, new Vector3(p.x, 0f, p.y));
                    props++;
                }
                else if (region == Region.Meadow && roll > 0.96 && nature)
                {
                    WorldNature3D.Rock(parent, "Rock (укрытие)", p, new Vector3(2f, 1.2f, 1.6f), look, wallLayer);
                }
                else if (region == Region.Meadow && roll > 0.96)
                {
                    var r = Wall(parent, "Rock", p, new Vector3(2f, 1.2f, 1.6f), WallBlock3D.Style.Stone);
                    r.name = "Rock (укрытие)";
                }
            }
        }

        /// <summary>Трава, цветы, грибы (без коллайдеров) и тропинка от калитки к руинам. Нет пака природы — пропуск</summary>
        // --- Ресурсы (W5) ---------------------------------------------------------------------

        /// <summary>
        /// Точки сбора: дневные (травы — луг и опушки, грибы — лес) и ночные, светящиеся
        /// (лунник — луг, поляны, руины; светлячки — глубокий лес, деревня, руины). Ночные чаще там, где монстры
        /// </summary>
        private static void BuildResources(Transform parent)
        {
            Physics.SyncTransforms();
            var rng = new System.Random(4242);
            int mask = WalkabilityGrid3D.DefaultObstacleMask() & ~(1 << groundLayer);
            var placed = new List<Vector2>();
            var plan = new (ResourceKind3D kind, int count, Region[] regions)[]
            {
                (ResourceKind3D.Herb, 14, new[] { Region.Meadow, Region.Meadow, Region.Forest }),
                (ResourceKind3D.Mushroom, 12, new[] { Region.Forest }),
                (ResourceKind3D.Moonflower, 10, new[] { Region.Meadow, Region.Forest, Region.Ruins }),
                (ResourceKind3D.Firefly, 10, new[] { Region.Forest, Region.Meadow, Region.Ruins }),
            };
            int total = 0;
            foreach (var (kind, count, regions) in plan)
            {
                int made = 0;
                for (int attempt = 0; attempt < 4000 && made < count; attempt++)
                {
                    var p = new Vector2((float)rng.NextDouble() * MapW * Cell, (float)rng.NextDouble() * MapH * Cell);
                    var region = RegionAt(p);
                    if (System.Array.IndexOf(regions, region) < 0) continue;
                    if (region != regions[made % regions.Length] && rng.NextDouble() < 0.6) continue; // Поровну по регионам
                    if (p.x < 3f || p.y < 3f || p.x > MapW * Cell - 3f || p.y > MapH * Cell - 3f) continue;
                    if (region != Region.Ruins && !IsClear(p, 1f)) continue;
                    bool crowded = false;
                    foreach (var q in placed) if ((q - p).sqrMagnitude < 25f) { crowded = true; break; }
                    if (crowded) continue;
                    if (Physics.CheckSphere(new Vector3(p.x, 1f, p.y), 0.7f, mask, QueryTriggerInteraction.Ignore)) continue; // Выше пола кусков (их пол не на слое Ground)
                    placed.Add(p);
                    ResourceVisual(parent, kind, new Vector3(p.x, 0f, p.y), made);
                    made++;
                }
                total += made;
            }
            Debug.Log($"[World3D] Resource nodes: {total}");
        }

        private static void ResourceVisual(Transform parent, ResourceKind3D kind, Vector3 floor, int index)
        {
            var go = new GameObject($"{kind}_{index}");
            go.transform.SetParent(parent, false);
            go.transform.position = floor;
            go.AddComponent<ResourceNode3D>().SetKind(kind);
            var material = ResourceMaterial(kind);
            switch (kind)
            {
                case ResourceKind3D.Herb:
                    Piece(go, PrimitiveType.Sphere, new Vector3(0f, 0.15f, 0f), new Vector3(0.7f, 0.3f, 0.7f), material);
                    Piece(go, PrimitiveType.Sphere, new Vector3(0.25f, 0.2f, 0.1f), new Vector3(0.35f, 0.4f, 0.35f), material);
                    break;
                case ResourceKind3D.Mushroom:
                    Piece(go, PrimitiveType.Cylinder, new Vector3(0f, 0.15f, 0f), new Vector3(0.12f, 0.15f, 0.12f), Mat("World_Res_Stem", new Color(0.9f, 0.85f, 0.75f)));
                    Piece(go, PrimitiveType.Sphere, new Vector3(0f, 0.32f, 0f), new Vector3(0.45f, 0.2f, 0.45f), material);
                    break;
                case ResourceKind3D.Moonflower:
                    Piece(go, PrimitiveType.Cylinder, new Vector3(0f, 0.55f, 0f), new Vector3(0.07f, 0.55f, 0.07f), Mat("World_Res_Stalk", new Color(0.2f, 0.35f, 0.3f)));
                    Piece(go, PrimitiveType.Sphere, new Vector3(0f, 1.15f, 0f), new Vector3(0.9f, 0.45f, 0.9f), material);
                    break;
                default:
                    Piece(go, PrimitiveType.Sphere, new Vector3(0f, 0.9f, 0f), Vector3.one * 0.26f, material);
                    Piece(go, PrimitiveType.Sphere, new Vector3(0.45f, 1.15f, 0.25f), Vector3.one * 0.22f, material);
                    Piece(go, PrimitiveType.Sphere, new Vector3(-0.35f, 1.35f, -0.2f), Vector3.one * 0.2f, material);
                    Piece(go, PrimitiveType.Sphere, new Vector3(0.1f, 1.5f, 0.4f), Vector3.one * 0.18f, material);
                    break;
            }
        }

        private static void Piece(GameObject parent, PrimitiveType type, Vector3 local, Vector3 scale, Material material)
        {
            var go = GameObject.CreatePrimitive(type);
            Object.DestroyImmediate(go.GetComponent<Collider>());
            go.transform.SetParent(parent.transform, false);
            go.transform.localPosition = local;
            go.transform.localScale = scale;
            var r = go.GetComponent<Renderer>();
            r.sharedMaterial = material;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        }

        /// <summary>Ночные светятся (эмиссия): в темноте их видно издалека — приманка и риск</summary>
        private static Material ResourceMaterial(ResourceKind3D kind)
        {
            var color = Resources3D.Tint(kind);
            if (!Resources3D.IsNight(kind)) return Mat("World_Res_" + kind, color);
            // Unlit: светится в любой темноте без эмиссии и пост-обработки
            var path = "Assets/Prefabs/Isometric3D/Materials/World_Res_" + kind + "_Glow.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Unlit"));
                material.SetColor("_BaseColor", color);
                AssetDatabase.CreateAsset(material, path);
            }
            return material;
        }

        private static void BuildDecor(Transform parent)
        {
            if (!WorldNature3D.Available) return;
            int decor = WorldNature3D.Scatter(parent, new Vector2(MapW * Cell, MapH * Cell),
                p => RegionAt(p) == Region.Ruins ? (WorldNature3D.Zone?)null : ZoneOf(RegionAt(p)),
                p => p.x > 1f && p.y > 1f && p.x < MapW * Cell - 1f && p.y < MapH * Cell - 1f
                     && IsClear(p, 0f) && HomeDecorAllowed(p),
                777);
            int path = 0;
            for (int i = 0; i + 1 < HomePath.Length; i++) path += WorldNature3D.Path(parent, HomePath[i], HomePath[i + 1], 778 + i);
            Debug.Log($"[World3D] Nature decor: {decor}, path stones: {path}");
        }

        private static WorldNature3D.Zone ZoneOf(Region region) => region switch
        {
            Region.Yard => WorldNature3D.Zone.Yard,
            Region.Meadow => WorldNature3D.Zone.Meadow,
            Region.Village => WorldNature3D.Zone.Village,
            _ => WorldNature3D.Zone.Forest,
        };

        private static void BuildGuards(Transform parent)
        {
            // Заготовка монстров (W3 сделает их ночными): стражи с петлёй патруля
            string[] names = { "Monster_ForestSouth", "Monster_ForestNorth", "Monster_ForestEast", "Monster_Meadow" };
            for (int i = 0; i < Routes.Length; i++)
            {
                var start = Routes[i][0];
                var go = (GameObject)PrefabUtility.InstantiatePrefab(kit.guardPrefab, parent);
                go.transform.localPosition = new Vector3(start.x, PieceAuthoring3D.BodyHeight, start.y);
                go.name = names[i];
                var guard = go.GetComponent<EnemyAI3D>();
                var route = PieceAuthoring3D.CreateRoute(guard, PatrolRoute3D.RouteMode.Loop, Routes[i]);
                route.name = "Route_" + names[i];
                go.AddComponent<Monster3D>(); // Ночной (по умолчанию)
                CharacterModels3D.AttachSpirit(go); // Дух леса вместо модели стража (если собран)
            }
        }

        private static void BuildLabels(Transform parent)
        {
            Label(parent, "ДОМ", new Vector3(HomeOrigin.x + 2f, 0.05f, HomeOrigin.y - 17f));
            Label(parent, "ЛУГ", new Vector3(54f, 0.05f, 40f));
            Label(parent, "ЛЕС", new Vector3(18f, 0.05f, 56f));
            Label(parent, "РУИНЫ", new Vector3(54f, 0.05f, 57f));
        }

        // --- NavMesh -------------------------------------------------------------------------

        private static void BakeNavMesh(GameObject root)
        {
            // W3: участок у дома монстрам недоступен — NavMesh там «не для ходьбы» (героиня по NavMesh не ходит)
            var safe = new GameObject("SafeZone_NavBlock");
            safe.transform.SetParent(root.transform, false);
            var volume = safe.AddComponent<Unity.AI.Navigation.NavMeshModifierVolume>();
            volume.center = new Vector3(HomeOrigin.x, 1f, HomeOrigin.y - 0.3f);
            volume.size = new Vector3(HomeLayout3D.HalfW * 2f + 0.6f, 4f, HomeLayout3D.HalfD * 2f + 1.2f);
            volume.area = 1; // Not Walkable
            var surface = LevelGenerator3D.CreateSurface(root);
            Physics.SyncTransforms();
            surface.BuildNavMesh();
            if (!AssetDatabase.IsValidFolder(DataFolder)) AssetDatabase.CreateFolder("Assets/Scenes", "Isometric3D_World");
            var path = DataFolder + "/NavMesh.asset";
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(surface.navMeshData, path);
            EditorUtility.SetDirty(surface);
        }

        // --- Детали --------------------------------------------------------------------------

        private static Transform Group(GameObject parent, string name)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent.transform, false);
            return go.transform;
        }

        private static Transform Group(Transform parent, string name) => Group(parent.gameObject, name);

        private static GameObject Wall(Transform parent, string name, Vector2 p, Vector3 size, WallBlock3D.Style style)
        {
            return WallBlocks3D.Create(parent, name, new Vector3(p.x, 0f, p.y), size, style, wallLayer, false).gameObject;
        }

        private static GameObject Box(Transform parent, string name, Vector3 center, Vector3 size, Material material)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.position = center;
            go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = material;
            return go;
        }

        private static GameObject Cylinder(Transform parent, string name, Vector3 floor, float diameter, float height, Material material)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = name;
            go.layer = wallLayer;
            go.transform.SetParent(parent, false);
            go.transform.position = floor + Vector3.up * (height * 0.5f);
            go.transform.localScale = new Vector3(diameter, height * 0.5f, diameter);
            go.GetComponent<Renderer>().sharedMaterial = material;
            return go;
        }

        private static void Prop(Transform parent, GameObject prefab, Vector3 floor)
        {
            if (prefab == null) return;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            go.transform.position = floor;
        }

        private static void Label(Transform parent, string text, Vector3 position)
        {
            var go = new GameObject("Label_" + text);
            go.transform.SetParent(parent, false);
            go.transform.position = position;
            go.transform.rotation = Quaternion.Euler(90f, 0f, 0f);
            var tmp = go.AddComponent<TextMeshPro>();
            tmp.text = text;
            tmp.fontSize = 24;
            tmp.alignment = TextAlignmentOptions.Center;
            tmp.color = new Color(1f, 1f, 1f, 0.35f);
            tmp.rectTransform.sizeDelta = new Vector2(30f, 6f);
        }

        private static Material Mat(string name, Color color) => LevelPieces3DBuilder.BuildAssets.Lit(name, color);

        private static GameObject FindPiece(string name)
        {
            foreach (var guid in AssetDatabase.FindAssets(name + " t:Prefab"))
            {
                var go = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
                if (go != null && go.name == name) return go;
            }
            return null;
        }
    }
}
