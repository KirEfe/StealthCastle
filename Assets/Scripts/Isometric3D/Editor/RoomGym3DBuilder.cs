using StealthCastle.Isometric3D.World;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// L9: тестовая сцена метрик дома (Isometric3D_RoomGym) — подобрать размеры комнат, высоту стен, ширину проёмов,
    /// коридоров и лестниц с игровой камерой «Дом». Мебель — коробки в настоящих размерах, круг 2,5 м — сцена призрака.
    /// Отсеки слева направо (x), у каждого дверь на юг. Временная сцена: не для игры, в сборку не добавляется.
    /// </summary>
    public static class RoomGym3DBuilder
    {
        public const string ScenePath = "Assets/Scenes/Isometric3D_RoomGym.unity";
        private const string GameScenePath = "Assets/Scenes/Isometric3D_Game.unity";
        private static int wallLayer, groundLayer;
        private const float StairAngle = 28f; // С запасом к пределу склона 30° (ровно 30° героиня не проходит)

        // Точки для снимков (центр комнаты, у северной стены) — читает тест
        public static readonly (string name, Vector3 pos)[] Spots =
        {
            ("A_5x5_h3", new Vector3(2.5f, 0f, 2.5f)),
            ("B_7x7_h3", new Vector3(13.5f, 0f, 3.5f)),
            ("C_9x9_h3.5", new Vector3(28.5f, 0f, 4.5f)),
            ("D_12x10_h4_hall", new Vector3(46f, 0f, 3f)),
            ("E_old_house_11x8", new Vector3(65.5f, 0f, 4f)),
            ("F_corridors", new Vector3(84f, 0f, 1f)),
            ("G_stairs", new Vector3(104f, 0f, -1f)),
        };

        [MenuItem("StealthCastle/3D/World/Build Room Gym (metrics)")]
        public static void BuildMenu() => Debug.Log(Build());

        public static string Build()
        {
            for (int i = 0; i < UnityEngine.SceneManagement.SceneManager.sceneCount; i++)
            {
                var open = UnityEngine.SceneManagement.SceneManager.GetSceneAt(i);
                if (open.isDirty && open.path != ScenePath) return $"[RoomGym] Unsaved scene {open.path} — save it first";
            }
            var kit = LevelKit3D.Find();
            wallLayer = PieceAuthoring3D.LayerOrDefault(kit.wallLayer);
            groundLayer = PieceAuthoring3D.LayerOrDefault(kit.groundLayer);
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath) != null) AssetDatabase.DeleteAsset(ScenePath);
            AssetDatabase.CopyAsset(GameScenePath, ScenePath);
            var scene = EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            var generator = Object.FindFirstObjectByType<LevelGenerator3D>();
            if (generator != null) Object.DestroyImmediate(generator.gameObject);

            var root = new GameObject("RoomGym");
            var world = root.AddComponent<World3D>();
            var ground = GameObject.CreatePrimitive(PrimitiveType.Cube);
            ground.name = "Ground"; ground.layer = groundLayer;
            ground.transform.SetParent(root.transform, false);
            ground.transform.position = new Vector3(55f, -0.1f, 5f);
            ground.transform.localScale = new Vector3(140f, 0.2f, 50f);
            ground.GetComponent<Renderer>().sharedMaterial = Mat("Gym_Floor", new Color(0.42f, 0.5f, 0.33f));

            var spawn = new GameObject("Spawn").transform;
            spawn.SetParent(root.transform, false);
            spawn.position = new Vector3(2.5f, 0f, -4f);

            // A, B, C: комнаты-образцы одной мебели — как меняется ощущение с размером и высотой
            Room(root.transform, "A 5×5, стены 3 м", new Vector2(0f, 0f), 5f, 5f, 3f, 1.2f);
            Furnish(root.transform, new Vector2(0f, 0f), 5f, 5f, false);
            Room(root.transform, "B 7×7, стены 3 м", new Vector2(10f, 0f), 7f, 7f, 3f, 1.8f);
            Furnish(root.transform, new Vector2(10f, 0f), 7f, 7f, true);
            Room(root.transform, "C 9×9, стены 3,5 м", new Vector2(24f, 0f), 9f, 9f, 3.5f, 2.4f);
            Furnish(root.transform, new Vector2(24f, 0f), 9f, 9f, true);

            // D: сени 12×10, стены 4 м, центральная лестница 30° шириной 2,2 м на галерею 3,5 м
            Room(root.transform, "D сени 12×10, стены 4 м", new Vector2(40f, 0f), 12f, 10f, 4f, 2.4f);
            Stairs(root.transform, new Vector2(46f, 1.5f), 2.2f, 3.5f, 4f);

            // E: нынешний дом 11×8 одной комнатой — для сравнения
            Room(root.transform, "E нынешний дом 11×8", new Vector2(60f, 0f), 11f, 8f, 3f, 1.6f);
            Furnish(root.transform, new Vector2(60f, 0f), 11f, 8f, true);

            // F: коридоры 1,5 / 2,2 / 3 м длиной 8 м
            float x = 76f;
            foreach (float w in new[] { 1.5f, 2.2f, 3f })
            {
                Wall(root.transform, $"Corr{w}_W", new Vector3(x - 0.125f, 0f, 4f), new Vector3(0.25f, 3f, 8f));
                Wall(root.transform, $"Corr{w}_E", new Vector3(x + w + 0.125f, 0f, 4f), new Vector3(0.25f, 3f, 8f));
                Label(root.transform, $"коридор {w:0.0} м", new Vector3(x + w * 0.5f, 0.02f, -1.2f));
                x += w + 4f;
            }

            // G: лестницы 30° шириной 1,5 / 2,2 / 3 м на площадки 3 м
            x = 98f;
            foreach (float w in new[] { 1.5f, 2.2f, 3f })
            {
                Stairs(root.transform, new Vector2(x + w * 0.5f, 0f), w, 3f, 3f);
                Label(root.transform, $"лестница {w:0.0} м", new Vector3(x + w * 0.5f, 0.02f, -1.2f));
                x += w + 5f;
            }

            var so = new SerializedObject(world);
            so.FindProperty("playerSpawn").objectReferenceValue = spawn;
            so.FindProperty("wakePoint").objectReferenceValue = spawn;
            so.FindProperty("wallMask").intValue = 1 << wallLayer;
            so.FindProperty("safeZone").boundsValue = new Bounds(new Vector3(55f, 0f, 5f), new Vector3(400f, 20f, 400f));
            so.ApplyModifiedPropertiesWithoutUndo();
            var cameraSystem = Object.FindFirstObjectByType<Core.CameraSystem3D>();
            if (cameraSystem != null)
            {
                var camSo = new SerializedObject(cameraSystem);
                camSo.FindProperty("place").enumValueIndex = (int)Core.CameraProfile3D.Place.Home;
                camSo.ApplyModifiedPropertiesWithoutUndo();
            }
            EditorSceneManager.SaveScene(scene);
            return "[RoomGym] Built " + ScenePath;
        }

        /// <summary>Комната: юго-западный угол o, стены толщиной 0,25, дверь door по центру южной стены</summary>
        private static void Room(Transform parent, string label, Vector2 o, float w, float d, float h, float door)
        {
            const float t = 0.25f;
            Wall(parent, label + "_N", new Vector3(o.x + w * 0.5f, 0f, o.y + d + t * 0.5f), new Vector3(w + t * 2f, h, t));
            Wall(parent, label + "_W", new Vector3(o.x - t * 0.5f, 0f, o.y + d * 0.5f), new Vector3(t, h, d));
            Wall(parent, label + "_E", new Vector3(o.x + w + t * 0.5f, 0f, o.y + d * 0.5f), new Vector3(t, h, d));
            float side = (w - door) * 0.5f;
            Wall(parent, label + "_S1", new Vector3(o.x + side * 0.5f, 0f, o.y - t * 0.5f), new Vector3(side + t, h, t));
            Wall(parent, label + "_S2", new Vector3(o.x + w - side * 0.5f, 0f, o.y - t * 0.5f), new Vector3(side + t, h, t));
            Label(parent, label + $", дверь {door:0.0}", new Vector3(o.x + w * 0.5f, 0.02f, o.y - 1.6f));
        }

        /// <summary>Мебель в настоящих размерах у северной и восточной стен (Д13) + круг призрака 2,5 м</summary>
        private static void Furnish(Transform parent, Vector2 o, float w, float d, bool hearth)
        {
            var wood = Mat("Gym_Wood", new Color(0.55f, 0.38f, 0.22f));
            var cloth = Mat("Gym_Cloth", new Color(0.55f, 0.25f, 0.25f));
            var stone = Mat("Gym_Stone", new Color(0.5f, 0.5f, 0.52f));
            // Кровать 2×1, стол 1,8×0,9 со стулом, сундук, шкаф 1,8×0,4×2,2
            Box(parent, "Bed", new Vector3(o.x + 0.6f, 0.25f, o.y + d - 1.2f), new Vector3(1f, 0.5f, 2f), cloth);
            Box(parent, "Table", new Vector3(o.x + w * 0.5f, 0.39f, o.y + d * 0.45f), new Vector3(1.8f, 0.78f, 0.9f), wood);
            Box(parent, "Chair", new Vector3(o.x + w * 0.5f, 0.45f, o.y + d * 0.45f - 0.8f), new Vector3(0.45f, 0.9f, 0.45f), wood);
            Box(parent, "Chest", new Vector3(o.x + w - 0.5f, 0.3f, o.y + 0.8f), new Vector3(0.6f, 0.6f, 1f), wood);
            Box(parent, "Shelf", new Vector3(o.x + w - 0.25f, 1.1f, o.y + d * 0.6f), new Vector3(0.4f, 2.2f, 1.8f), wood);
            if (hearth)
            {
                Box(parent, "Hearth", new Vector3(o.x + w * 0.5f, 0.8f, o.y + d - 0.5f), new Vector3(2.4f, 1.6f, 1f), stone);
                Box(parent, "Chimney", new Vector3(o.x + w * 0.5f, 2.4f, o.y + d - 0.4f), new Vector3(1.4f, 1.6f, 0.8f), stone);
            }
            // Круг сцены призрака 2,5 м у северной стены (Д16)
            var disk = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            Object.DestroyImmediate(disk.GetComponent<Collider>());
            disk.name = "GhostCircle_2.5m";
            disk.transform.SetParent(parent, false);
            disk.transform.position = new Vector3(o.x + w * 0.5f, 0.01f, o.y + d - 2.4f);
            disk.transform.localScale = new Vector3(2.5f, 0.005f, 2.5f);
            disk.GetComponent<Renderer>().sharedMaterial = Mat("Gym_Ghost", new Color(0.75f, 0.85f, 1f));
        }

        /// <summary>Лестница-пандус 30° (слой Ground) шириной w от точки a на север до площадки высотой h</summary>
        private static void Stairs(Transform parent, Vector2 a, float w, float h, float landingDepth)
        {
            float run = h / Mathf.Tan(StairAngle * Mathf.Deg2Rad);
            float len = Mathf.Sqrt(run * run + h * h);
            var ramp = GameObject.CreatePrimitive(PrimitiveType.Cube);
            ramp.name = $"Stairs_{w:0.0}m"; ramp.layer = groundLayer;
            ramp.transform.SetParent(parent, false);
            ramp.transform.rotation = Quaternion.Euler(-StairAngle, 0f, 0f);
            ramp.transform.localScale = new Vector3(w, 0.2f, len);
            ramp.transform.position = new Vector3(a.x, h * 0.5f - 0.1f, a.y + run * 0.5f);
            ramp.GetComponent<Renderer>().sharedMaterial = Mat("Gym_Stairs", new Color(0.62f, 0.5f, 0.36f));
            var landing = GameObject.CreatePrimitive(PrimitiveType.Cube);
            landing.name = "Landing"; landing.layer = groundLayer;
            landing.transform.SetParent(parent, false);
            landing.transform.localScale = new Vector3(Mathf.Max(w, 4f), 0.2f, landingDepth);
            landing.transform.position = new Vector3(a.x, h - 0.1f, a.y + run + landingDepth * 0.5f);
            landing.GetComponent<Renderer>().sharedMaterial = Mat("Gym_Stairs", new Color(0.62f, 0.5f, 0.36f));
        }

        private static void Wall(Transform parent, string name, Vector3 floor, Vector3 size) =>
            WallBlocks3D.Create(parent, name, floor, size, WallBlock3D.Style.Stone, wallLayer, false);

        private static void Box(Transform parent, string name, Vector3 center, Vector3 size, Material m)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name; go.layer = wallLayer;
            go.transform.SetParent(parent, false);
            go.transform.position = center;
            go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = m;
        }

        private static void Label(Transform parent, string text, Vector3 position)
        {
            var go = new GameObject("Label_" + text);
            go.transform.SetParent(parent, false);
            go.transform.position = position;
            go.transform.rotation = Quaternion.Euler(90f, 45f, 0f); // Читается с камеры (смотрит на северо-восток)
            var tmp = go.AddComponent<TextMeshPro>();
            tmp.text = text; tmp.fontSize = 5; tmp.alignment = TextAlignmentOptions.Center;
            tmp.color = Color.white; tmp.rectTransform.sizeDelta = new Vector2(14f, 2f);
        }

        private static Material Mat(string name, Color color) => LevelPieces3DBuilder.BuildAssets.Lit(name, color);
    }
}
