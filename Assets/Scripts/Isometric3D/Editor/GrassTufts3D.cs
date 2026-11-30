using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// 3D-пучки травы для деталей террейна (вместо карточек-«наклеек», которые с камеры 38° выглядят бумажными веерами).
    /// Сетки — скриптом: травинки сужаются к кончику, альфа цвета вершины = высота (для ветра и градиента),
    /// красный = головка цветка. Нормали — вверх. Шейдер — StealthCastle/GrassTuft3D.
    /// Материалы создаются один раз (цвета — от средних цветов текстур земли) и дальше правятся в инспекторе;
    /// сетки и префабы пересоздаются.
    /// </summary>
    public static class GrassTufts3D
    {
        private const string Folder = "Assets/Art/Generated/Nature/Tufts";
        private const string GroundTex = "Assets/Art/Generated/Nature/Ground/";

        public enum Kind { Short, Tall, Dry, FlowersYellow, FlowersPurple, Fern }

        /// <summary>Прототипы деталей в порядке Kind</summary>
        public static DetailPrototype[] Prototypes()
        {
            if (!AssetDatabase.IsValidFolder(Folder)) AssetDatabase.CreateFolder("Assets/Art/Generated/Nature", "Tufts");
            var grass = AverageColor(GroundTex + "Ground_grass.jpg", new Color(0.4f, 0.48f, 0.28f));
            var shortMesh = Save(Tuft("Tuft_Short", 9, new Vector2(0.22f, 0.38f), 0.13f, 0.045f, new Vector2(8f, 28f), 11), "Tuft_Short");
            var tallMesh = Save(Tuft("Tuft_Tall", 13, new Vector2(0.55f, 0.85f), 0.2f, 0.05f, new Vector2(6f, 22f), 23), "Tuft_Tall");
            var flowerMesh = Save(Tuft("Tuft_Flowers", 7, new Vector2(0.2f, 0.32f), 0.14f, 0.04f, new Vector2(8f, 25f), 37, 4, new Vector2(0.35f, 0.5f)), "Tuft_Flowers");
            var fernMesh = Save(Fern("Tuft_Fern", 7, 0.75f, 41), "Tuft_Fern");

            var proto = new List<DetailPrototype>
            {
                Proto(Prefab("Tuft_Short", shortMesh, Mat("Grass_Short", grass * 0.95f, Lift(grass, 1.35f, 0.05f), Color.white))),
                Proto(Prefab("Tuft_Tall", tallMesh, Mat("Grass_Tall", grass * 0.9f, Lift(grass, 1.45f, 0.1f), Color.white))),
                Proto(Prefab("Tuft_Dry", tallMesh, Mat("Grass_Dry", grass * 0.85f, new Color(0.78f, 0.7f, 0.45f), Color.white))),
                Proto(Prefab("Tuft_FlowersYellow", flowerMesh, Mat("Flowers_Yellow", grass * 0.95f, Lift(grass, 1.3f, 0.05f), new Color(1f, 0.86f, 0.36f)))),
                Proto(Prefab("Tuft_FlowersPurple", flowerMesh, Mat("Flowers_Purple", grass * 0.95f, Lift(grass, 1.3f, 0.05f), new Color(0.66f, 0.48f, 0.88f)))),
                Proto(Prefab("Tuft_Fern", fernMesh, Mat("Fern", grass * 0.7f, new Color(0.42f, 0.58f, 0.3f), Color.white))),
            };
            AssetDatabase.SaveAssets();
            return proto.ToArray();
        }

        private static Color Lift(Color c, float k, float yellow) =>
            new Color(Mathf.Clamp01(c.r * k + yellow), Mathf.Clamp01(c.g * k + yellow), Mathf.Clamp01(c.b * k * 0.85f), 1f);

        private static DetailPrototype Proto(GameObject prefab) => new DetailPrototype
        {
            usePrototypeMesh = true,
            prototype = prefab,
            renderMode = DetailRenderMode.VertexLit,
            useInstancing = true,
            minWidth = 0.8f, maxWidth = 1.25f, minHeight = 0.8f, maxHeight = 1.25f,
            noiseSpread = 0.5f,
            healthyColor = Color.white, dryColor = Color.white,
        };

        // --- Ассеты --------------------------------------------------------------------------

        private static Color AverageColor(string path, Color fallback)
        {
            string full = Path.Combine(Directory.GetParent(Application.dataPath).FullName, path);
            if (!File.Exists(full)) return fallback;
            var tex = new Texture2D(2, 2);
            if (!tex.LoadImage(File.ReadAllBytes(full))) return fallback;
            var px = tex.GetPixels32();
            double r = 0, g = 0, b = 0;
            for (int i = 0; i < px.Length; i += 7) { r += px[i].r; g += px[i].g; b += px[i].b; }
            double n = px.Length / 7.0 * 255.0;
            Object.DestroyImmediate(tex);
            return new Color((float)(r / n), (float)(g / n), (float)(b / n), 1f);
        }

        private static Material Mat(string name, Color baseColor, Color tip, Color accent)
        {
            string path = $"{Folder}/{name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m; // Создаётся один раз — дальше правки в инспекторе
            m = new Material(Shader.Find("StealthCastle/GrassTuft3D")) { enableInstancing = true };
            m.SetColor("_BaseColor", baseColor);
            m.SetColor("_TipColor", tip);
            m.SetColor("_AccentColor", accent);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        private static Mesh Save(Mesh mesh, string name)
        {
            string path = $"{Folder}/{name}.asset";
            var old = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            if (old != null) { old.Clear(); EditorUtility.CopySerialized(mesh, old); EditorUtility.SetDirty(old); return old; }
            AssetDatabase.CreateAsset(mesh, path);
            return mesh;
        }

        private static GameObject Prefab(string name, Mesh mesh, Material mat)
        {
            var go = new GameObject(name);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var r = go.AddComponent<MeshRenderer>();
            r.sharedMaterial = mat;
            r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; // Мелочь: тени дороги и шумят
            var prefab = PrefabUtility.SaveAsPrefabAsset(go, $"{Folder}/{name}.prefab");
            Object.DestroyImmediate(go);
            return prefab;
        }

        // --- Сетки ----------------------------------------------------------------------------

        private class Builder
        {
            public readonly List<Vector3> v = new(); public readonly List<Color> c = new(); public readonly List<int> t = new();
            public int Add(Vector3 p, float h, bool accent) { v.Add(p); c.Add(new Color(accent ? 1f : 0f, 0f, 0f, h)); return v.Count - 1; }
            public Mesh Build(string name)
            {
                var m = new Mesh { name = name };
                m.SetVertices(v); m.SetColors(c); m.SetTriangles(t, 0);
                var n = new Vector3[v.Count];
                for (int i = 0; i < n.Length; i++) n[i] = Vector3.up; // Нормали — вверх, как у земли
                m.normals = n;
                m.RecalculateBounds();
                return m;
            }
        }

        /// <summary>Пучок: травинки из основания в круге radius, наклон наружу, сужение к кончику; flowers — стебли с головками</summary>
        private static Mesh Tuft(string name, int blades, Vector2 height, float radius, float width, Vector2 leanDeg, int seed,
            int flowers = 0, Vector2 flowerHeight = default)
        {
            var rng = new System.Random(seed);
            float R(float a, float b) => a + (float)rng.NextDouble() * (b - a);
            var b = new Builder();
            float maxH = Mathf.Max(height.y, flowerHeight.y);
            for (int i = 0; i < blades + flowers; i++)
            {
                bool flower = i >= blades;
                float ang = R(0f, Mathf.PI * 2f), rr = Mathf.Sqrt(R(0f, 1f)) * radius;
                var basePos = new Vector3(Mathf.Cos(ang) * rr, 0f, Mathf.Sin(ang) * rr);
                var dir = rr > 0.02f ? new Vector3(basePos.x, 0f, basePos.z).normalized : new Vector3(Mathf.Cos(ang), 0f, Mathf.Sin(ang));
                var side = Vector3.Cross(Vector3.up, dir);
                float h = flower ? R(flowerHeight.x, flowerHeight.y) : R(height.x, height.y);
                float lean = R(leanDeg.x, leanDeg.y) * Mathf.Deg2Rad * (flower ? 0.4f : 1f);
                float w = flower ? width * 0.35f : width * R(0.8f, 1.2f);
                const int seg = 3;
                int prevL = -1, prevR = -1;
                Vector3 tip = Vector3.zero;
                for (int k = 0; k <= seg; k++)
                {
                    float s = k / (float)seg;
                    var p = basePos + dir * (Mathf.Sin(lean) * s * h + 0.25f * s * s * h * Mathf.Sin(lean)) + Vector3.up * (Mathf.Cos(lean) * s * h);
                    if (k == seg)
                    {
                        int ti = b.Add(p, p.y / maxH, false);
                        b.t.AddRange(new[] { prevL, prevR, ti });
                        tip = p;
                        break;
                    }
                    float ww = w * (1f - s);
                    int l = b.Add(p - side * ww * 0.5f, p.y / maxH, false), r = b.Add(p + side * ww * 0.5f, p.y / maxH, false);
                    if (prevL >= 0) b.t.AddRange(new[] { prevL, prevR, r, prevL, r, l });
                    prevL = l; prevR = r;
                }
                if (flower) // Головка — ромб, смотрит вверх (камера сверху)
                {
                    float hs = 0.045f;
                    int c0 = b.Add(tip + Vector3.up * 0.01f, 1f, true);
                    int n0 = b.Add(tip + new Vector3(hs, 0f, 0f), 1f, true), n1 = b.Add(tip + new Vector3(0f, 0f, hs), 1f, true);
                    int n2 = b.Add(tip + new Vector3(-hs, 0f, 0f), 1f, true), n3 = b.Add(tip + new Vector3(0f, 0f, -hs), 1f, true);
                    b.t.AddRange(new[] { c0, n1, n0, c0, n2, n1, c0, n3, n2, c0, n0, n3 });
                }
            }
            return b.Build(name);
        }

        /// <summary>Папоротник: вайи дугой — вверх и наружу, лист шире в середине</summary>
        private static Mesh Fern(string name, int fronds, float length, int seed)
        {
            var rng = new System.Random(seed);
            var b = new Builder();
            float maxH = length * 0.5f;
            for (int i = 0; i < fronds; i++)
            {
                float ang = i / (float)fronds * Mathf.PI * 2f + (float)rng.NextDouble() * 0.5f;
                var dir = new Vector3(Mathf.Cos(ang), 0f, Mathf.Sin(ang));
                var side = Vector3.Cross(Vector3.up, dir);
                float L = length * (0.8f + 0.4f * (float)rng.NextDouble());
                const int seg = 6;
                int prevL = -1, prevR = -1;
                for (int k = 0; k <= seg; k++)
                {
                    float s = k / (float)seg;
                    var p = dir * (s * L) + Vector3.up * (Mathf.Sin(s * Mathf.PI * 0.85f) * L * 0.45f);
                    float ww = 0.13f * Mathf.Sin(Mathf.Max(0.15f, s) * Mathf.PI);
                    int l = b.Add(p - side * ww * 0.5f, Mathf.Clamp01(p.y / maxH), false), r = b.Add(p + side * ww * 0.5f, Mathf.Clamp01(p.y / maxH), false);
                    if (prevL >= 0) b.t.AddRange(new[] { prevL, prevR, r, prevL, r, l });
                    prevL = l; prevR = r;
                }
            }
            return b.Build(name);
        }
    }
}
