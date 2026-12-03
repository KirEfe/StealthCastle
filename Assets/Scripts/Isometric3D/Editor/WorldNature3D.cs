using System;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    // ЗАМОРОЖЕННЫЙ ЧЕРТЁЖ (решение автора 2026-11-30): числа не переносятся в ассеты — Home канон и правится руками, см. docs/08_TECH §6
    /// <summary>
    /// Природа мира из Quaternius Stylized Nature MegaKit (CC0): деревья, камни, трава, цветы, тропинка.
    /// Геймплей не меняется: у деревьев и камней коллайдер прежнего размера на слое стен (закрывают обзор),
    /// модели — только картинка. Мелочь без коллайдеров. Выбор моделей — свой генератор случайных чисел,
    /// поэтому места деревьев и NavMesh те же, что у серых коробок. Нет пака — сборщик ставит коробки, как раньше.
    /// </summary>
    public static class WorldNature3D
    {
        private const string Models = QuaterniusKit3D.Root + "/StylizedNatureMegaKit/Models";

        public enum Zone { Yard, Meadow, Forest, Village }

        // Масштаб: у пака деревья 7–9 м, трава 1–2 м; героиня 1,8 м
        private const float TreeScale = 0.72f;
        private const float DeadTreeScale = 0.42f;

        public static bool Available => Load("CommonTree_1") != null;

        public static GameObject Load(string name) => AssetDatabase.LoadAssetAtPath<GameObject>($"{Models}/{name}.fbx");

        private static string Pick(System.Random rng, params string[] names) => names[rng.Next(names.Length)];

        /// <summary>Дерево: невидимый ствол-коллайдер (как у коробки: Ø 0,7, высота 3) + модель. Режется дырой</summary>
        public static GameObject Tree(Transform parent, string name, Vector2 p, Zone zone, System.Random rng, int wallLayer)
        {
            string model;
            float scale = TreeScale;
            double roll = rng.NextDouble();
            if (zone == Zone.Forest && roll < 0.05) { model = Pick(rng, "DeadTree_1", "DeadTree_2", "DeadTree_3"); scale = DeadTreeScale; }
            else if (zone == Zone.Forest && roll < 0.45) model = Pick(rng, "Pine_1", "Pine_2", "Pine_3", "Pine_5");
            else model = Pick(rng, "CommonTree_1", "CommonTree_2", "CommonTree_3", "CommonTree_4", "CommonTree_5");

            var root = new GameObject(name) { layer = wallLayer };
            root.transform.SetParent(parent, false);
            root.transform.position = new Vector3(p.x, 0f, p.y);
            var collider = root.AddComponent<CapsuleCollider>();
            collider.radius = 0.35f;
            collider.height = 3f;
            collider.center = new Vector3(0f, 1.5f, 0f);
            Place(root.transform, model, Vector3.zero, rng, scale * Range(rng, 0.85f, 1.1f));
            root.AddComponent<CutawayOccluder3D>();
            return root;
        }

        /// <summary>Камень-укрытие: коллайдер size (как у прежней кладки) + модель под этот размер</summary>
        public static GameObject Rock(Transform parent, string name, Vector2 p, Vector3 size, System.Random rng, int wallLayer)
        {
            var root = new GameObject(name) { layer = wallLayer };
            root.transform.SetParent(parent, false);
            root.transform.position = new Vector3(p.x, 0f, p.y);
            var box = root.AddComponent<BoxCollider>();
            box.size = size;
            box.center = new Vector3(0f, size.y * 0.5f, 0f);
            var model = Place(root.transform, Pick(rng, "Rock_Medium_1", "Rock_Medium_2", "Rock_Medium_3"), Vector3.zero, rng, 1f, false);
            if (model != null)
            {
                // Подогнать габарит модели к коллайдеру (поворот только на 0/180 — оси совпадают)
                var b = Bounds(model);
                model.transform.localScale = new Vector3(size.x / b.size.x * 1.1f, size.y / b.size.y, size.z / b.size.z * 1.1f);
                model.transform.localRotation = Quaternion.Euler(0f, rng.Next(2) * 180f, 0f);
            }
            return root;
        }

        /// <summary>Трава, цветы, папоротники, грибы по сетке 2,5 м. allowed — точка свободна (не дом, не проём, не руины)</summary>
        public static int Scatter(Transform parent, Vector2 size, Func<Vector2, Zone?> zoneAt, Func<Vector2, bool> allowed, int seed)
        {
            var rng = new System.Random(seed);
            int count = 0;
            for (float x = 1.25f; x < size.x; x += 2.5f)
            for (float z = 1.25f; z < size.y; z += 2.5f)
            {
                var p = new Vector2(x + Range(rng, -1.1f, 1.1f), z + Range(rng, -1.1f, 1.1f));
                double roll = rng.NextDouble();
                var zone = zoneAt(p);
                if (zone == null || !allowed(p)) continue;
                var (model, scale) = DecorFor(zone.Value, roll, rng);
                if (model == null) continue;
                Place(parent, model, new Vector3(p.x, 0f, p.y), rng, scale * Range(rng, 0.8f, 1.2f));
                count++;
            }
            return count;
        }

        private static (string, float) DecorFor(Zone zone, double roll, System.Random rng)
        {
            switch (zone)
            {
                case Zone.Forest:
                    if (roll < 0.10) return (Pick(rng, "Fern_1"), 0.22f);
                    if (roll < 0.20) return (Pick(rng, "Plant_1", "Plant_7", "Plant_7_Big"), 0.6f);
                    if (roll < 0.33) return (Pick(rng, "Grass_Common_Tall", "Grass_Wispy_Tall"), 0.4f);
                    if (roll < 0.40) return (Pick(rng, "Mushroom_Common", "Mushroom_Laetiporus"), 0.6f);
                    if (roll < 0.47) return (Pick(rng, "Clover_1", "Clover_2"), 0.45f);
                    if (roll < 0.52) return (Pick(rng, "Bush_Common"), 0.45f);
                    return (null, 0f);
                case Zone.Meadow:
                    if (roll < 0.22) return (Pick(rng, "Grass_Common_Short", "Grass_Wispy_Short", "Grass_Common_Tall"), 0.4f);
                    if (roll < 0.34) return (Pick(rng, "Flower_3_Group", "Flower_4_Group", "Flower_3_Single", "Flower_4_Single"), 0.3f);
                    if (roll < 0.40) return (Pick(rng, "Petal_1", "Petal_2", "Petal_3", "Petal_5"), 0.45f);
                    if (roll < 0.44) return (Pick(rng, "Clover_1", "Clover_2"), 0.45f);
                    if (roll < 0.47) return (Pick(rng, "Pebble_Round_1", "Pebble_Round_3", "Pebble_Square_2"), 1f);
                    return (null, 0f);
                case Zone.Yard:
                    if (roll < 0.10) return (Pick(rng, "Grass_Common_Short", "Grass_Wispy_Short"), 0.4f);
                    if (roll < 0.16) return (Pick(rng, "Flower_3_Single", "Flower_4_Single", "Petal_2"), 0.3f);
                    return (null, 0f);
                case Zone.Village:
                    if (roll < 0.06) return (Pick(rng, "Pebble_Round_2", "Pebble_Square_1", "Pebble_Square_5"), 1f);
                    if (roll < 0.12) return (Pick(rng, "Grass_Common_Short"), 0.35f);
                    return (null, 0f);
            }
            return (null, 0f);
        }

        /// <summary>Тропинка из плоских камней от a к b, шаг ~1,5 м, с лёгким вилянием</summary>
        public static int Path(Transform parent, Vector2 a, Vector2 b, int seed)
        {
            var rng = new System.Random(seed);
            var dir = (b - a).normalized;
            var side = new Vector2(-dir.y, dir.x);
            float length = Vector2.Distance(a, b);
            int count = 0;
            for (float s = 0f; s <= length; s += Range(rng, 1.3f, 1.8f))
            {
                var p = a + dir * s + side * (Mathf.Sin(s * 0.35f) * 0.6f + Range(rng, -0.2f, 0.2f));
                Place(parent, Pick(rng, "RockPath_Round_Small_1", "RockPath_Round_Small_2", "RockPath_Round_Small_3", "RockPath_Round_Thin"),
                    new Vector3(p.x, 0.005f, p.y), rng, Range(rng, 0.55f, 0.7f));
                count++;
            }
            return count;
        }

        /// <summary>Модель пака: случайный поворот вокруг Y, масштаб, статика для пакетной отрисовки</summary>
        public static GameObject Place(Transform parent, string model, Vector3 position, System.Random rng, float scale, bool randomYaw = true)
        {
            var asset = Load(model);
            if (asset == null) return null;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(asset, parent);
            go.transform.localPosition = position;
            if (randomYaw) go.transform.localRotation = Quaternion.Euler(0f, Range(rng, 0f, 360f), 0f) * asset.transform.localRotation;
            go.transform.localScale = asset.transform.localScale * scale;
            foreach (var t in go.GetComponentsInChildren<Transform>(true))
            {
                GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticEditorFlags.BatchingStatic);
            }
            return go;
        }

        private static Bounds Bounds(GameObject go)
        {
            var renderers = go.GetComponentsInChildren<Renderer>();
            var b = renderers[0].bounds;
            foreach (var r in renderers) b.Encapsulate(r.bounds);
            return b;
        }

        private static float Range(System.Random rng, float min, float max) => min + (float)rng.NextDouble() * (max - min);
    }
}
