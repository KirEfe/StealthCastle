using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    // ЗАМОРОЖЕННЫЙ ЧЕРТЁЖ (решение автора 2026-11-30): числа не переносятся в ассеты — Home канон и правится руками, см. docs/08_TECH §6
    /// <summary>
    /// Земля мира — один Unity Terrain вместо плиток 12 м: плавные переходы зон, неровные края, тропинки.
    /// Слои: 0 луг, 1 лесная подстилка, 2 утоптанная земля (деревня, тропинки, грядки), 3 трава участка.
    /// Текстуры — Tools/Textures/ground_textures.py → Assets/Art/Generated/Textures/Ground.
    /// Рельеф плоский (y = 0); под руинами опущен на 5 см — у кусков свой пол на y = 0.
    /// Слои Terrain (TL_*.terrainlayer) создаются один раз: тайлинг и оттенок можно подстраивать в инспекторе.
    /// </summary>
    public static class WorldGround3D
    {
        public const int Meadow = 0, Forest = 1, Dirt = 2, Yard = 3, Ruins = -1;

        private const string TextureFolder = "Assets/Art/Generated/Textures/Ground";
        private const string LayerFolder = "Assets/Art/Generated/Terrain";
        private static readonly string[] LayerNames = { "Meadow", "Forest", "Dirt", "Yard" };
        private static readonly float[] TileSizes = { 7f, 6f, 5f, 6f };

        private const int AlphaResolution = 512;
        private const int HeightResolution = 257;
        private const float EdgeWarp = 2.2f;   // Насколько «гуляет» граница зон, м
        private const float EdgeBlur = 1.6f;   // Ширина мягкого перехода, м

        public static bool Available => AssetDatabase.LoadAssetAtPath<Texture2D>($"{TextureFolder}/T_Ground_Meadow.png") != null;

        /// <summary>
        /// Terrain size.x × size.y (м) под root. layerAt — слой зоны в точке (или Ruins), dirtPaths — ломаные тропинок,
        /// dirtAreas — прямоугольники утоптанной земли (грядки, двор у колодца). dataPath — куда сохранить TerrainData
        /// </summary>
        public static GameObject Build(Transform root, Vector2 size, Func<Vector2, int> layerAt,
            IList<Vector2[]> dirtPaths, IList<Rect> dirtAreas, string dataPath, int groundLayer)
        {
            var data = new TerrainData
            {
                heightmapResolution = HeightResolution,
                alphamapResolution = AlphaResolution,
            };
            data.size = new Vector3(size.x, 1f, size.y);
            // Сначала ассет, потом раскраска: иначе карты слоёв (скрытые текстуры) не сохраняются и после
            // перезагрузки сцены вся земля — первый слой
            AssetDatabase.DeleteAsset(dataPath);
            AssetDatabase.CreateAsset(data, dataPath);
            data.terrainLayers = LoadLayers();
            data.SetHeights(0, 0, Heights(size, layerAt));
            var lines = new List<(Vector2[], float, float)>();
            foreach (var line in dirtPaths) lines.Add((line, 0.9f, 1.7f));
            data.SetAlphamaps(0, 0, Splat(size, layerAt, lines, dirtAreas));
            EditorUtility.SetDirty(data);
            AssetDatabase.SaveAssets();

            var go = Terrain.CreateTerrainGameObject(data);
            go.name = "Ground (Terrain)";
            go.layer = groundLayer;
            go.transform.SetParent(root, false);
            go.transform.position = new Vector3(0f, -0.5f, 0f); // Высота 0,5 из 1 м → y = 0
            var terrain = go.GetComponent<Terrain>();
            terrain.basemapDistance = 1000f; // Без размытой «дальней» текстуры: карта целиком в кадре на общем плане
            terrain.drawInstanced = true;
            terrain.heightmapPixelError = 1f;
            var pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
            if (pipeline != null && pipeline.defaultTerrainMaterial != null) terrain.materialTemplate = pipeline.defaultTerrainMaterial;
            return go;
        }

        /// <summary>
        /// Зона с рельефом (L10): Terrain от origin размером size, высота heightAt (м, в мировых координатах XZ) в пределах
        /// minH…maxH, тропы — ломаные с полушириной (inner — сплошная земля, outer — край перехода)
        /// </summary>
        public static GameObject BuildRelief(Transform root, Vector2 origin, Vector2 size, float minH, float maxH,
            Func<Vector2, float> heightAt, Func<Vector2, int> layerAt,
            IList<(Vector2[] line, float inner, float outer)> paths, IList<Rect> areas, string dataPath, int groundLayer)
        {
            const int res = 513;
            var data = new TerrainData { heightmapResolution = res, alphamapResolution = AlphaResolution };
            data.size = new Vector3(size.x, maxH - minH, size.y);
            AssetDatabase.DeleteAsset(dataPath);
            AssetDatabase.CreateAsset(data, dataPath);
            data.terrainLayers = LoadLayers();
            var h = new float[res, res];
            for (int z = 0; z < res; z++)
            for (int x = 0; x < res; x++)
            {
                var p = origin + new Vector2(x / (float)(res - 1) * size.x, z / (float)(res - 1) * size.y);
                h[z, x] = Mathf.Clamp01((heightAt(p) - minH) / (maxH - minH));
            }
            data.SetHeights(0, 0, h);
            var local = new List<(Vector2[], float, float)>();
            foreach (var (line, inner, outer) in paths)
            {
                var shifted = new Vector2[line.Length];
                for (int i = 0; i < line.Length; i++) shifted[i] = line[i] - origin;
                local.Add((shifted, inner, outer));
            }
            var localAreas = new List<Rect>();
            foreach (var r in areas) localAreas.Add(new Rect(r.position - origin, r.size));
            data.SetAlphamaps(0, 0, Splat(size, q => layerAt(q + origin), local, localAreas));
            EditorUtility.SetDirty(data);
            AssetDatabase.SaveAssets();

            var go = Terrain.CreateTerrainGameObject(data);
            go.name = "Ground (Terrain)";
            go.layer = groundLayer;
            go.transform.SetParent(root, false);
            go.transform.position = new Vector3(origin.x, minH, origin.y);
            var terrain = go.GetComponent<Terrain>();
            terrain.basemapDistance = 1000f;
            terrain.drawInstanced = true;
            terrain.heightmapPixelError = 1f;
            var pipeline = UnityEngine.Rendering.GraphicsSettings.currentRenderPipeline;
            if (pipeline != null && pipeline.defaultTerrainMaterial != null) terrain.materialTemplate = pipeline.defaultTerrainMaterial;
            return go;
        }

        private static float[,] Heights(Vector2 size, Func<Vector2, int> layerAt)
        {
            var h = new float[HeightResolution, HeightResolution];
            for (int z = 0; z < HeightResolution; z++)
            for (int x = 0; x < HeightResolution; x++)
            {
                var p = new Vector2(x / (float)(HeightResolution - 1) * size.x, z / (float)(HeightResolution - 1) * size.y);
                // Под руинами — ниже пола кусков (склон на кромке — в пределах одной клетки сетки, ≤ 5 см)
                bool ruins = layerAt(p) == Ruins;
                h[z, x] = ruins ? 0.45f : 0.5f;
            }
            return h;
        }

        private static float[,,] Splat(Vector2 size, Func<Vector2, int> layerAt, IList<(Vector2[] line, float inner, float outer)> paths, IList<Rect> areas)
        {
            int n = AlphaResolution, layers = LayerNames.Length;
            var weights = new float[n, n, layers];
            float px = size.x / n, pz = size.y / n;

            // 1. Зона в точке со смещённой шумом координатой → неровные края
            for (int z = 0; z < n; z++)
            for (int x = 0; x < n; x++)
            {
                var p = new Vector2((x + 0.5f) * px, (z + 0.5f) * pz);
                var warp = new Vector2(Mathf.PerlinNoise(p.x * 0.09f, p.y * 0.09f) - 0.5f,
                                       Mathf.PerlinNoise(p.x * 0.09f + 37f, p.y * 0.09f + 11f) - 0.5f) * (EdgeWarp * 2f);
                int layer = layerAt(p + warp);
                if (layer == Ruins) layer = Dirt; // Под полом руин, не видно; у кромки — земля, а не трава
                weights[z, x, layer] = 1f;
            }

            // 2. Мягкий переход: размытие каждого слоя
            int radius = Mathf.Max(1, Mathf.RoundToInt(EdgeBlur / px));
            for (int l = 0; l < layers; l++) BoxBlur(weights, l, radius);

            // 3. Пятна внутри зон: проплешины травы в лесу, утоптанные пятна на лугу
            for (int z = 0; z < n; z++)
            for (int x = 0; x < n; x++)
            {
                var p = new Vector2((x + 0.5f) * px, (z + 0.5f) * pz);
                float patch = Mathf.PerlinNoise(p.x * 0.13f + 101f, p.y * 0.13f + 7f);
                float grassInForest = Mathf.InverseLerp(0.62f, 0.78f, patch) * weights[z, x, Forest];
                weights[z, x, Forest] -= grassInForest;
                weights[z, x, Meadow] += grassInForest;
                float bare = Mathf.InverseLerp(0.74f, 0.86f, Mathf.PerlinNoise(p.x * 0.21f + 55f, p.y * 0.21f + 91f)) * 0.7f * weights[z, x, Meadow];
                weights[z, x, Meadow] -= bare;
                weights[z, x, Dirt] += bare;
            }

            // 4. Тропинки и площадки утоптанной земли
            for (int z = 0; z < n; z++)
            for (int x = 0; x < n; x++)
            {
                var p = new Vector2((x + 0.5f) * px, (z + 0.5f) * pz);
                float jitter = (Mathf.PerlinNoise(p.x * 0.5f, p.y * 0.5f) - 0.5f) * 0.6f;
                float dirt = 0f;
                foreach (var path in paths)
                {
                    float d = DistanceToPolyline(p, path.line) + jitter;
                    dirt = Mathf.Max(dirt, 1f - Mathf.InverseLerp(path.inner, path.outer, d));
                }
                foreach (var r in areas)
                {
                    float d = DistanceToRect(p, r) + jitter;
                    dirt = Mathf.Max(dirt, 1f - Mathf.InverseLerp(0f, 0.8f, d));
                }
                if (dirt <= 0f) continue;
                for (int l = 0; l < layers; l++) weights[z, x, l] *= 1f - dirt;
                weights[z, x, Dirt] += dirt;
            }

            // 5. Сумма весов = 1
            for (int z = 0; z < n; z++)
            for (int x = 0; x < n; x++)
            {
                float sum = 0f;
                for (int l = 0; l < layers; l++) sum += weights[z, x, l] = Mathf.Max(0f, weights[z, x, l]);
                if (sum <= 0f) { weights[z, x, Meadow] = 1f; continue; }
                for (int l = 0; l < layers; l++) weights[z, x, l] /= sum;
            }
            return weights;
        }

        /// <summary>Размытие слоя l рамкой (2r+1)² — по строкам, затем по столбцам; края — повтор крайнего</summary>
        private static void BoxBlur(float[,,] w, int l, int r)
        {
            int n = w.GetLength(0);
            var tmp = new float[n, n];
            float k = 1f / (2 * r + 1);
            for (int z = 0; z < n; z++)
            {
                float acc = 0f;
                for (int i = -r; i <= r; i++) acc += w[z, Mathf.Clamp(i, 0, n - 1), l];
                for (int x = 0; x < n; x++)
                {
                    tmp[z, x] = acc * k;
                    acc += w[z, Mathf.Min(x + r + 1, n - 1), l] - w[z, Mathf.Max(x - r, 0), l];
                }
            }
            for (int x = 0; x < n; x++)
            {
                float acc = 0f;
                for (int i = -r; i <= r; i++) acc += tmp[Mathf.Clamp(i, 0, n - 1), x];
                for (int z = 0; z < n; z++)
                {
                    w[z, x, l] = acc * k;
                    acc += tmp[Mathf.Min(z + r + 1, n - 1), x] - tmp[Mathf.Max(z - r, 0), x];
                }
            }
        }

        public static float DistanceToPolyline(Vector2 p, Vector2[] line)
        {
            float best = float.MaxValue;
            for (int i = 0; i + 1 < line.Length; i++)
            {
                var a = line[i];
                var ab = line[i + 1] - a;
                float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-4f));
                best = Mathf.Min(best, Vector2.Distance(p, a + ab * t));
            }
            return best;
        }

        private static float DistanceToRect(Vector2 p, Rect r)
        {
            float dx = Mathf.Max(r.xMin - p.x, 0f, p.x - r.xMax);
            float dz = Mathf.Max(r.yMin - p.y, 0f, p.y - r.yMax);
            return Mathf.Sqrt(dx * dx + dz * dz);
        }

        /// <summary>TL_*.terrainlayer: создать, если нет (ручные правки тайлинга/оттенка сохраняются)</summary>
        private static TerrainLayer[] LoadLayers()
        {
            if (!AssetDatabase.IsValidFolder(LayerFolder)) AssetDatabase.CreateFolder("Assets/Art/Generated", "Terrain");
            var result = new TerrainLayer[LayerNames.Length];
            for (int i = 0; i < LayerNames.Length; i++)
            {
                var path = $"{LayerFolder}/TL_{LayerNames[i]}.terrainlayer";
                var layer = AssetDatabase.LoadAssetAtPath<TerrainLayer>(path);
                if (layer == null)
                {
                    layer = new TerrainLayer
                    {
                        diffuseTexture = AssetDatabase.LoadAssetAtPath<Texture2D>($"{TextureFolder}/T_Ground_{LayerNames[i]}.png"),
                        tileSize = new Vector2(TileSizes[i], TileSizes[i]),
                        smoothness = 0f,
                        metallic = 0f,
                    };
                    AssetDatabase.CreateAsset(layer, path);
                }
                result[i] = layer;
            }
            return result;
        }
    }
}
