using System.Collections.Generic;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// S2: сцена «Дом и участок» — главный хаб. Монстров нет, время суток идёт (GameSession3D), камера ближе.
    /// Участок — HomeLayout3D (та же раскладка, что увидит лес в S3), вокруг — опушка из декора автора.
    /// Инфраструктура (менеджер, героиня, камера, UI, F1/F8) копируется из сцены забега, генератор убирается.
    /// Сцена генерируется целиком: правки руками затрёт пересборка — облик меняем в HomeLayout3D и здесь
    /// </summary>
    public static class HomeScene3DBuilder
    {
        public const string ScenePath = "Assets/Scenes/Isometric3D_Home.unity";
        private const string GameScenePath = "Assets/Scenes/Isometric3D_Game.unity";
        private const string DataFolder = "Assets/Scenes/Isometric3D_Home";
        private static readonly Vector2 SceneSize = new Vector2(70f, 56f);
        private static readonly Vector2 YardOrigin = new Vector2(35f, 30f); // Центр участка в сцене; опушка вокруг

        [MenuItem("StealthCastle/3D/World/Build Home Scene")]
        public static void Build() => Build(true);

        [MenuItem("StealthCastle/3D/World/Open Home and Play")]
        public static void OpenAndPlay()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath) == null) Build(false);
            else EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            EditorApplication.isPlaying = true;
        }

        /// <summary>prompt = false — для автоматизации: без окна; несохранённая другая сцена — отмена</summary>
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
                        Debug.LogError($"[Home3D] Unsaved scene {open.path} — save it first, build cancelled");
                        return;
                    }
                }
            }

            var kit = LevelKit3D.Find();
            int wallLayer = PieceAuthoring3D.LayerOrDefault(kit.wallLayer);
            int groundLayer = PieceAuthoring3D.LayerOrDefault(kit.groundLayer);

            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath) != null) AssetDatabase.DeleteAsset(ScenePath);
            AssetDatabase.CopyAsset(GameScenePath, ScenePath);
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var generator = Object.FindFirstObjectByType<LevelGenerator3D>();
            if (generator != null) Object.DestroyImmediate(generator.gameObject);
            if (!AssetDatabase.IsValidFolder(DataFolder)) AssetDatabase.CreateFolder("Assets/Scenes", "Isometric3D_Home");

            var root = new GameObject("Home");
            var world = root.AddComponent<World3D>();
            var yardRoot = new GameObject("Homestead").transform;
            yardRoot.SetParent(root.transform, false);
            yardRoot.localPosition = new Vector3(YardOrigin.x, 0f, YardOrigin.y);
            var parts = HomeStump3D.Build(yardRoot); // L9.3: дом в пне (Ø 12); HomeCottage3D (v4), HomeManor3D (v3), HomeLayout3D — история и старый мир

            parts.bed.AddComponent<Bed3D>();
            parts.chest.AddComponent<Chest3D>();
            HomeDressing3D.Apply(yardRoot); // Мебель по концепту на местах блокинга (список — HomeDressing.asset)
            CellarHatchInstall3D.Install(yardRoot); // Крышка люка в погреб: E — открыть/закрыть
            if (parts.board != null) parts.board.AddComponent<QuestBoard3D>(); // В доме в пне доски заданий нет (решение автора 2026-11-26)

            // S3: калитка — переход в лес (героиня появится у метки GateOutside перед домом в лесу).
            // Триггер сразу за линией забора, снаружи: шагнула за калитку — ушла
            var gate = new GameObject("GateTrigger (в лес)");
            gate.layer = LayerMask.NameToLayer("Ignore Raycast");
            gate.transform.SetParent(parts.gate, false);
            gate.transform.localPosition = new Vector3(0f, 1f, -0.8f);
            gate.AddComponent<BoxCollider>().size = new Vector3(HomeStump3D.GateWidth, 2f, 1.2f);
            gate.AddComponent<SceneGate3D>().Configure("Isometric3D_Z1", "GateOutside"); // Срез: из дома — в зону 1 «Опушка»
            // Дальше тропы за калиткой в сцене дома идти некуда: невидимая стена по краю опушки не нужна —
            // триггер срабатывает раньше

            BuildGround(root.transform, groundLayer);
            BuildDecor(root.transform);

            var so = new SerializedObject(world);
            so.FindProperty("playerSpawn").objectReferenceValue = parts.gateInside;
            so.FindProperty("wakePoint").objectReferenceValue = parts.wake;
            so.FindProperty("wallMask").intValue = 1 << wallLayer;
            // Вся сцена — дом: монстров нет, мана восстанавливается как дома
            so.FindProperty("safeZone").boundsValue = new Bounds(new Vector3(SceneSize.x * 0.5f, 0f, SceneSize.y * 0.5f), new Vector3(400f, 20f, 400f));
            so.ApplyModifiedPropertiesWithoutUndo();

            var dayNight = root.AddComponent<DayNight3D>();
            var sunGo = GameObject.Find("Directional Light");
            var dnSo = new SerializedObject(dayNight);
            dnSo.FindProperty("sun").objectReferenceValue = sunGo != null ? sunGo.GetComponent<Light>() : null;
            dnSo.ApplyModifiedPropertiesWithoutUndo();
            root.AddComponent<Inventory3D>();
            root.AddComponent<Mana3D>();
            root.AddComponent<Firefly3D>();
            if (WorldVillage3D.Available) root.AddComponent<WindowGlow3D>(); // Окна светятся ночью

            // Камера ближе, чем в лесу: дом — место, где хочется разглядывать
            var cameraSystem = Object.FindFirstObjectByType<Core.CameraSystem3D>();
            if (cameraSystem != null)
            {
                var camSo = new SerializedObject(cameraSystem);
                // Т5: наклон, дистанция и сдвиг кадра — из профиля камеры (Resources/CameraProfile3D, вид «Дом»)
                camSo.FindProperty("place").enumValueIndex = (int)Core.CameraProfile3D.Place.Home;
                camSo.ApplyModifiedPropertiesWithoutUndo();
            }

            EditorSceneManager.SaveScene(scene);
            LevelPieces3DBuilder.AddSceneToBuildSettings(ScenePath);
            Debug.Log($"[Home3D] Scene built: {ScenePath}");
        }

        private static Vector2 Local(Vector2 p) => p - YardOrigin;

        private static void BuildGround(Transform root, int groundLayer)
        {
            var gate = YardOrigin + HomeStump3D.GateCenter;
            // Тропа: дверь → калитка → вправо-вниз в лес (как на арте)
            var path = new[]
            {
                YardOrigin + HomeStump3D.DoorCenter + new Vector2(0f, -0.5f),
                YardOrigin + HomeStump3D.PathSegments[1].Item1,
                YardOrigin + HomeStump3D.PathSegments[1].Item2,
                gate + new Vector2(0f, 0.5f),
                gate + new Vector2(2.5f, -6f),
                gate + new Vector2(5f, -12f),
            };
            if (WorldGround3D.Available)
            {
                var areas = new List<Rect>
                {
                    Offset(HomeStump3D.GardenRect, 0.6f),
                    new Rect(YardOrigin.x + HomeStump3D.SpringCenter.x - 2f, YardOrigin.y + HomeStump3D.SpringCenter.y - 2f, 4f, 4f),
                };
                var terrainGo = WorldGround3D.Build(root, SceneSize, p =>
                {
                    var local = Local(p);
                    if (HomeStump3D.InsideYard(local)) return WorldGround3D.Yard;
                    float outside = HomeStump3D.OutsideDistance(local);
                    return outside < 5f ? WorldGround3D.Meadow : WorldGround3D.Forest;
                }, new List<Vector2[]> { path }, areas, DataFolder + "/Terrain.asset", groundLayer);
                CutHouseHole(terrainGo.GetComponent<Terrain>());
            }
            else
            {
                var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
                ground.name = "Ground";
                ground.transform.SetParent(root, false);
                ground.transform.position = new Vector3(SceneSize.x * 0.5f, -0.1f, SceneSize.y * 0.5f);
                ground.transform.localScale = new Vector3(SceneSize.x, 0.2f, SceneSize.y);
                ground.GetComponent<Renderer>().sharedMaterial = LevelPieces3DBuilder.BuildAssets.Lit("World_Yard", new Color(0.42f, 0.55f, 0.32f));
                ground.layer = groundLayer;
            }
            if (WorldNature3D.Available) WorldNature3D.Path(root, path[0], path[1], 901);
        }

        /// <summary>Дыра в земле под домом: пол дома — свои перекрытия (слой Ground), под ним погреб (L9)</summary>
        private static void CutHouseHole(Terrain terrain)
        {
            var data = terrain.terrainData;
            int res = data.holesResolution;
            var holes = new bool[res, res]; // true — земля есть
            for (int z = 0; z < res; z++)
            for (int x = 0; x < res; x++)
            {
                var p = new Vector2((x + 0.5f) / res * data.size.x, (z + 0.5f) / res * data.size.z);
                holes[z, x] = !HomeStump3D.InHole(Local(p)); // Дом в пне: под всей комнатой (погреб виден, когда пол скрыт)
            }
            data.SetHoles(0, 0, holes);
            EditorUtility.SetDirty(data);
            AssetDatabase.SaveAssets();
        }

        private static Rect Offset(Rect local, float margin) =>
            new Rect(YardOrigin.x + local.xMin - margin, YardOrigin.y + local.yMin - margin, local.width + 2f * margin, local.height + 2f * margin);

        /// <summary>Опушка вокруг участка и немного зелени во дворе; тропа от калитки и сам двор свободны</summary>
        private static void BuildDecor(Transform root)
        {
            if (!WorldNature3D.Available) return;
            var decor = new GameObject("Decor").transform;
            decor.SetParent(root, false);
            var gate = YardOrigin + HomeStump3D.GateCenter;
            int count = WorldNature3D.Scatter(decor, SceneSize, p =>
                {
                    var local = Local(p);
                    if (HomeStump3D.InsideYard(local)) return WorldNature3D.Zone.Yard;
                    float outside = HomeStump3D.OutsideDistance(local);
                    return outside < 5f ? WorldNature3D.Zone.Meadow : WorldNature3D.Zone.Forest;
                },
                p =>
                {
                    var local = Local(p);
                    // Полоса вдоль забора свободна (и снаружи, и внутри) — не прятать забор и калитку в кустах
                    float edge = HomeStump3D.OutsideDistance(local);
                    if (Mathf.Abs(edge) < 1.5f) return false;
                    if (HomeStump3D.InsideYard(local) && HomeStump3D.IsReserved(local)) return false;
                    // Тропа от калитки в лес
                    if (HomeLayout3D.DistToSegment(p, gate, gate + new Vector2(2.5f, -6f)) < 2.2f) return false;
                    if (HomeLayout3D.DistToSegment(p, gate + new Vector2(2.5f, -6f), gate + new Vector2(5f, -12f)) < 2.2f) return false;
                    return p.x > 1f && p.y > 1f && p.x < SceneSize.x - 1f && p.y < SceneSize.y - 1f;
                }, 902);
            Debug.Log($"[Home3D] Decor: {count}");
        }
    }
}
