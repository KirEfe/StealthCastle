using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Пропы из генератора 3D (Tripo / Meshy), вычищенные Tools/Blender/clean_generated_prop.py.
    /// Папка Assets/Art/Generated/Props/&lt;Имя&gt;/ с &lt;Имя&gt;.fbx и &lt;Имя&gt;_BaseColor.png → префаб в Prefabs/Isometric3D/Props.
    /// Материал и коллайдер создаются один раз: дальше их крутят в инспекторе, пересборка меняет только сетку.
    /// Каждая сборка проверяет сетку на складки (FlippedShare): после грубого упрощения мелкие треугольники загнуты
    /// от камеры — в игре тёмные щербинки и светлые искры. Больше FlippedWarn — предупреждение в консоли:
    /// пересобрать Tools/Blender/rebuild_generated_props.py (крупнее воксель + сглаживание до упрощения).
    /// </summary>
    public static class GeneratedProps3D
    {
        private const string SourceRoot = "Assets/Art/Generated/Props";
        public const string PrefabFolder = "Assets/Prefabs/Isometric3D/Props";
        /// <summary>Доля граней против нормалей вершин, с которой модель считается смятой (у чистых — меньше 1 %)</summary>
        private const float FlippedWarn = 0.02f;

        [MenuItem("StealthCastle/3D/Props/Check Generated Models (folds)")]
        public static void CheckFromMenu()
        {
            var lines = new System.Collections.Generic.List<string>();
            int bad = 0;
            foreach (var dir in AssetDatabase.GetSubFolders(SourceRoot))
            {
                string name = System.IO.Path.GetFileName(dir);
                var mesh = AssetDatabase.LoadAssetAtPath<Mesh>($"{dir}/{name}.fbx");
                if (mesh == null) continue;
                float share = FlippedShare(mesh);
                if (share > FlippedWarn) bad++;
                lines.Add($"{name} {share:P1}{(share > FlippedWarn ? " — СМЯТА" : "")}");
            }
            var text = $"[GeneratedProps3D] Складки (грани против нормалей), порог {FlippedWarn:P0}: {bad} смятых\n" + string.Join("\n", lines);
            if (bad > 0) Debug.LogWarning(text); else Debug.Log(text);
        }

        /// <summary>Доля граней, чья нормаль (по порядку вершин) смотрит против сглаженных нормалей вершин — складки сетки</summary>
        public static float FlippedShare(Mesh mesh)
        {
            var v = mesh.vertices; var n = mesh.normals; var t = mesh.triangles;
            if (n.Length != v.Length || t.Length == 0) return 0f;
            int flipped = 0;
            for (int i = 0; i < t.Length; i += 3)
            {
                var face = Vector3.Cross(v[t[i + 1]] - v[t[i]], v[t[i + 2]] - v[t[i]]);
                if (Vector3.Dot(face, n[t[i]] + n[t[i + 1]] + n[t[i + 2]]) < 0f) flipped++;
            }
            return flipped / (t.Length / 3f);
        }

        [MenuItem("StealthCastle/3D/Props/Build Generated Props")]
        public static void BuildFromMenu() => Debug.Log("[GeneratedProps3D] " + BuildAll());

        public static string BuildAll()
        {
            PieceAuthoring3D.EnsureFolder(PrefabFolder);
            var log = new System.Collections.Generic.List<string>();
            foreach (var dir in AssetDatabase.GetSubFolders(SourceRoot))
                log.Add(Build(System.IO.Path.GetFileName(dir), dir));
            AssetDatabase.SaveAssets();
            return string.Join("; ", log);
        }

        private static string Build(string name, string dir)
        {
            string fbx = $"{dir}/{name}.fbx";
            var importer = AssetImporter.GetAtPath(fbx) as ModelImporter;
            if (importer == null) return name + ": no fbx";
            if (importer.materialImportMode != ModelImporterMaterialImportMode.None || importer.animationType != ModelImporterAnimationType.None)
            {
                importer.materialImportMode = ModelImporterMaterialImportMode.None;
                importer.animationType = ModelImporterAnimationType.None;
                importer.SaveAndReimport();
            }
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(fbx);
            if (mesh == null) return name + ": no mesh";
            float folds = FlippedShare(mesh);
            if (folds > FlippedWarn)
                Debug.LogWarning($"[GeneratedProps3D] {name}: смятая сетка — {folds:P1} граней загнуто от нормалей (порог {FlippedWarn:P0}). " +
                                 "В игре — тёмные щербинки/светлые искры. Пересобрать: Tools/Blender/rebuild_generated_props.py");

            string matPath = $"{dir}/{name}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
            if (mat == null)
            {
                mat = new Material(OccluderMaterials3D.ShaderFor(name)); // Деревья — OccluderLit (растворение кроны)
                mat.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>($"{dir}/{name}_BaseColor.png"));
                mat.SetColor("_BaseColor", Color.white);
                mat.SetFloat("_Smoothness", 0.15f); // Гуашь — матовая
                AssetDatabase.CreateAsset(mat, matPath);
            }

            string prefabPath = $"{PrefabFolder}/{name}.prefab";
            var existing = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            if (existing != null)
            {
                // Уже есть: обновить только сетку (коллайдер, материал, масштаб — правки автора)
                using var scope = new PrefabUtility.EditPrefabContentsScope(prefabPath);
                var mf = scope.prefabContentsRoot.GetComponentInChildren<MeshFilter>();
                if (mf != null) mf.sharedMesh = mesh;
                return name + ": mesh updated";
            }

            var root = new GameObject(name);
            var model = new GameObject("Model");
            model.transform.SetParent(root.transform, false);
            model.AddComponent<MeshFilter>().sharedMesh = mesh;
            model.AddComponent<MeshRenderer>().sharedMaterial = mat;
            // Коллайдер: круглые — цилиндр по центральной части (ствол пня без корней, тело котла), героиня обходит,
            // а корни и ручка не цепляют; вытянутые — коробка. Подправить можно в префабе
            var b = mesh.bounds;
            float longSide = Mathf.Max(b.size.x, b.size.z), shortSide = Mathf.Min(b.size.x, b.size.z);
            if (longSide > shortSide * 1.6f)
            {
                // Вытянутые (плетень, калитка, лавка) — коробка по габариту, чуть уже: цилиндр закрыл бы только середину
                var box = root.AddComponent<BoxCollider>();
                box.center = b.center;
                box.size = new Vector3(b.size.x * (b.size.x < b.size.z ? 0.8f : 0.95f), b.size.y, b.size.z * (b.size.z < b.size.x ? 0.8f : 0.95f));
            }
            else
            {
                // Радиус — по сетке на высоте ног (полоса 0,3–1,2 м над низом): у дерева это ствол, а не крона,
                // у пня — ствол над корнями, у камня и куста — тело
                var col = root.AddComponent<CapsuleCollider>();
                var (bandCenter, bandRadius) = FootBand(mesh, b);
                col.radius = bandRadius;
                col.height = Mathf.Max(b.size.y, col.radius * 2f);
                col.center = new Vector3(bandCenter.x, b.size.y * 0.5f + b.min.y, bandCenter.y);
            }
            var saved = PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
            Object.DestroyImmediate(root);
            return $"{saved.name}: {mesh.triangles.Length / 3} tris, size {b.size.x:0.00}×{b.size.y:0.00}×{b.size.z:0.00}";
        }

        /// <summary>Центр (XZ) и радиус сетки в полосе высот ног; радиус — 80-й процентиль расстояний (выступы не раздувают)</summary>
        private static (Vector2 center, float radius) FootBand(Mesh mesh, Bounds b)
        {
            float lo = b.min.y + Mathf.Min(0.3f, b.size.y * 0.25f), hi = b.min.y + Mathf.Min(1.2f, b.size.y * 0.6f);
            var pts = new System.Collections.Generic.List<Vector2>();
            foreach (var v in mesh.vertices)
                if (v.y >= lo && v.y <= hi) pts.Add(new Vector2(v.x, v.z));
            if (pts.Count < 8) return (new Vector2(b.center.x, b.center.z), Mathf.Min(b.extents.x, b.extents.z) * 0.9f);
            var c = Vector2.zero;
            foreach (var q in pts) c += q;
            c /= pts.Count;
            var d = new float[pts.Count];
            for (int i = 0; i < d.Length; i++) d[i] = Vector2.Distance(pts[i], c);
            System.Array.Sort(d);
            return (c, Mathf.Max(0.05f, d[(int)(d.Length * 0.8f)]));
        }
    }
}
