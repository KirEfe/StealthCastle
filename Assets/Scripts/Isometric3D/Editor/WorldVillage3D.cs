using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Дома и заборы мира из Quaternius Medieval Village MegaKit (CC0). Геймплей прежний: коллайдеры и размеры
    /// те же, что у серых коробок, модули — только картинка. Модуль стены 2 × 3,12 м, лицо к +Z (ставни снаружи).
    /// Нет пака — сборщик ставит коробки, как раньше.
    /// </summary>
    public static class WorldVillage3D
    {
        private const string Models = QuaterniusKit3D.Root + "/MedievalVillageMegaKit/Models";
        private const float ModuleWidth = 2f;
        private const float FaceOffset = 0.09f; // Лицо модуля от его оси, м

        public static bool Available => Load("Wall_Plaster_Straight") != null;

        private static GameObject Load(string name) => AssetDatabase.LoadAssetAtPath<GameObject>($"{Models}/{name}.fbx");

        /// <summary>
        /// Дом деревни: коллайдер size (как у прежнего блока) + стены, углы, крыша с фронтонами, у части — труба.
        /// Дверь — на стороне к точке lookAt (колодец). Стиль (штукатурка / кирпич) и окна — от seed
        /// </summary>
        public static GameObject House(Transform parent, string name, Vector2 center, Vector3 size, Vector2 lookAt, int seed, int wallLayer)
        {
            var rng = new System.Random(seed);
            var root = new GameObject(name) { layer = wallLayer };
            root.transform.SetParent(parent, false);
            root.transform.position = new Vector3(center.x, 0f, center.y);
            var box = root.AddComponent<BoxCollider>();
            box.size = size;
            box.center = new Vector3(0f, size.y * 0.5f, 0f);
            root.AddComponent<CutawayOccluder3D>();

            bool brick = rng.Next(3) == 0;
            string plain = brick ? "Wall_UnevenBrick_Straight" : "Wall_Plaster_Straight";
            string window = brick ? "Wall_UnevenBrick_Window_Wide_Round" : "Wall_Plaster_Window_Wide_Round";
            string door = brick ? "Wall_UnevenBrick_Door_Round" : "Wall_Plaster_Door_Round";

            // Стороны: нормаль наружу, длина вдоль стены
            var sides = new[]
            {
                (n: Vector3.back, length: size.x, depth: size.z),
                (n: Vector3.forward, length: size.x, depth: size.z),
                (n: Vector3.left, length: size.z, depth: size.x),
                (n: Vector3.right, length: size.z, depth: size.x),
            };
            var toLook = new Vector3(lookAt.x - center.x, 0f, lookAt.y - center.y);
            int doorSide = 0;
            for (int i = 1; i < sides.Length; i++)
            {
                if (Vector3.Dot(sides[i].n, toLook) > Vector3.Dot(sides[doorSide].n, toLook)) doorSide = i;
            }

            for (int s = 0; s < sides.Length; s++)
            {
                var (n, length, depth) = sides[s];
                int count = Mathf.Max(1, Mathf.RoundToInt(length / ModuleWidth));
                int doorAt = s == doorSide ? count / 2 : -1;
                for (int i = 0; i < count; i++)
                {
                    string module = i == doorAt ? door : (rng.NextDouble() < 0.45 ? window : plain);
                    var t = ModuleTransform(n, length, depth, count, i);
                    Place(root.transform, module, t.pos, t.rot, new Vector3(t.scaleX, 1f, 1f));
                    // Окна, ставни, дверь — соседями модуля, не детьми: у корня FBX свой масштаб ×100
                    if (module == window)
                    {
                        Place(root.transform, "Window_Wide_Round1", t.pos, t.rot, Vector3.one);
                        string shutters = rng.Next(3) == 0 ? "WindowShutters_Wide_Round_Closed" : "WindowShutters_Wide_Round_Open";
                        Place(root.transform, shutters, t.pos, t.rot, Vector3.one);
                    }
                    else if (module == door)
                    {
                        Place(root.transform, "Door_1_Round", t.pos + t.rot * new Vector3(0.51f, 0f, -0.11f), t.rot, Vector3.one);
                    }
                }
            }

            // Углы — деревянные столбы
            float hx = size.x * 0.5f, hz = size.z * 0.5f;
            foreach (var c in new[] { new Vector3(-hx, 0, -hz), new Vector3(hx, 0, -hz), new Vector3(-hx, 0, hz), new Vector3(hx, 0, hz) })
            {
                Place(root.transform, "Corner_Exterior_Wood", c, Quaternion.identity, Vector3.one);
            }

            // Крыша: модуль «6x8» — фронтон 6 м по X, конёк 8 м по Z; повернуть, если длинная сторона дома по X
            bool alongX = size.x >= size.z;
            var roofRot = Quaternion.Euler(0f, alongX ? 90f : 0f, 0f);
            float top = 3.12f;
            Place(root.transform, "Roof_RoundTiles_6x8", new Vector3(0f, top, 0f), roofRot, Vector3.one);
            float half = (alongX ? size.x : size.z) * 0.5f;
            var axis = alongX ? Vector3.right : Vector3.forward;
            Place(root.transform, "Roof_Front_Brick6", axis * half + Vector3.up * top, Quaternion.LookRotation(axis), Vector3.one);
            Place(root.transform, "Roof_Front_Brick6", -axis * half + Vector3.up * top, Quaternion.LookRotation(-axis), Vector3.one);
            if (rng.Next(2) == 0)
            {
                var side = alongX ? Vector3.forward : Vector3.right;
                Place(root.transform, "Prop_Chimney", axis * (half - 1.6f) + side * 1f + Vector3.up * (top + 0.3f), Quaternion.identity, Vector3.one);
            }
            return root;
        }

        /// <summary>
        /// Обшить стену-коллайдер WallBlock3D модулями (своя кладка прячется). outward — нормаль лица наружу.
        /// Модули растянуты вдоль стены под её длину; высота родная (3,12 м)
        /// </summary>
        public static void SkinWall(GameObject wall, Vector3 size, Vector3 outward, string[] modules, System.Random rng)
        {
            foreach (Transform child in wall.transform) child.gameObject.SetActive(false); // Visual_Base / Visual_Upper
            bool alongX = size.x >= size.z;
            float length = alongX ? size.x : size.z;
            float depth = alongX ? size.z : size.x;
            int count = Mathf.Max(1, Mathf.RoundToInt(length / ModuleWidth));
            var n = outward.normalized;
            for (int i = 0; i < count; i++)
            {
                var t = ModuleTransform(n, length, depth, count, i);
                // Модуль толщиной 0,4 м (−0,31…+0,09 от оси): сдвиг на 0,11 — по центру стены-коллайдера
                var tangent = t.rot * Vector3.right;
                var pos = tangent * Vector3.Dot(t.pos, tangent) + n * 0.11f;
                string module = modules[rng.Next(modules.Length)];
                Place(wall.transform, module, pos, t.rot, new Vector3(t.scaleX, 1f, 1f));
                if (module.Contains("Window")) Place(wall.transform, "Window_Wide_Round1", pos, t.rot, Vector3.one);
            }
        }

        /// <summary>Забор-коллайдер WallBlock3D → деревянные пролёты по 2 м</summary>
        public static void SkinFence(GameObject wall, Vector3 size)
        {
            foreach (Transform child in wall.transform) child.gameObject.SetActive(false);
            bool alongX = size.x >= size.z;
            float length = alongX ? size.x : size.z;
            int count = Mathf.Max(1, Mathf.RoundToInt(length / ModuleWidth));
            var axis = alongX ? Vector3.right : Vector3.forward;
            for (int i = 0; i < count; i++)
            {
                float offset = -length * 0.5f + (i + 0.5f) * length / count;
                Place(wall.transform, i % 3 == 1 ? "Prop_WoodenFence_Extension1" : "Prop_WoodenFence_Single", axis * offset,
                    Quaternion.LookRotation(alongX ? Vector3.forward : Vector3.right), new Vector3(length / count / ModuleWidth, 1f, 1f));
            }
        }

        /// <summary>Позиция модуля i из count на стороне с нормалью n (локально к центру дома)</summary>
        private static (Vector3 pos, Quaternion rot, float scaleX) ModuleTransform(Vector3 n, float length, float depth, int count, int i)
        {
            var rot = Quaternion.LookRotation(n);
            var tangent = rot * Vector3.right;
            float scaleX = length / (count * ModuleWidth);
            float offset = -length * 0.5f + (i + 0.5f) * length / count;
            var pos = n * (depth * 0.5f - FaceOffset) + tangent * offset;
            return (pos, rot, scaleX);
        }

        private static GameObject Place(Transform parent, string model, Vector3 localPos, Quaternion localRot, Vector3 scale)
        {
            var asset = Load(model);
            if (asset == null) return null;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(asset, parent);
            go.transform.localPosition = localPos;
            // Корень FBX из Blender несёт свой поворот и масштаб (×100) — домножаем, а не затираем
            go.transform.localRotation = localRot * asset.transform.localRotation;
            go.transform.localScale = Vector3.Scale(scale, asset.transform.localScale);
            foreach (var t in go.GetComponentsInChildren<Transform>(true))
            {
                GameObjectUtility.SetStaticEditorFlags(t.gameObject, StaticEditorFlags.BatchingStatic);
            }
            return go;
        }
    }
}
