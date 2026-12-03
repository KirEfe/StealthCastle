using System.Linq;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Мебель, собранная в Blender из досок (Tools/Blender/furniture/*.py):
    /// Assets/Art/Generated/Furniture/&lt;Имя&gt;/ с &lt;Имя&gt;.fbx (сетки Frame + Contents) и &lt;Имя&gt;_BaseColor.png → префаб в Prefabs/Isometric3D/Props.
    /// Каркас (Frame) — контур M_outline_ink_furniture (дочерний объект «Outline (контур)», цвет — как чернила дома), содержимое (книги, свечи, листья) — тонкий
    /// M_outline_ink_furniture_fine: толстый контур поглощает мелочь. Толщины — в инспекторе материалов.
    /// У досок жёсткие грани — оболочка контура рвалась бы на углах: сглаженная нормаль запекается в тангенты
    /// (копия сетки &lt;Имя&gt;_&lt;Часть&gt;.asset рядом с FBX), у материалов контура включено _SmoothNormalsInTangents.
    /// Повторная сборка обновляет только сетки (коллайдер, материалы, масштаб — правки автора).
    /// </summary>
    public static class FurnitureProps3D
    {
        private const string SourceRoot = "Assets/Art/Generated/Furniture";
        public const string InkPrefix = "M_outline_ink_furniture";
        private const string InkFolder = "Assets/Art/Generated/Materials";
        private const string FramePart = "Frame";
        /// <summary>Метка материалов контура природы (M_outline_ink_furniture_nature*): цвет не перекрашивается в чернила дома</summary>
        private const string NatureInkTag = "_nature";
        /// <summary>Старые модели генератора: Prefabs/.../&lt;Имя&gt;_Hunyuan.prefab с дочерним «Model» (GeneratedProps3D)</summary>
        private const string LegacySuffix = "_Hunyuan";
        private const string LegacyModel = "Model";
        /// <summary>
        /// Старые модели генератора после замены: копия префаба (новый GUID — сцены его не видят) и его папка Art/Generated/Props/&lt;Имя&gt;_Hunyuan.
        /// Автор сам решает, что удалить; удаление папки ничего в сценах не ломает
        /// </summary>
        public const string LegacyFolder = "Assets/_OldModels_Hunyuan";
        private const string LegacyArtRoot = "Assets/Art/Generated/Props";

        [MenuItem("StealthCastle/3D/Props/Build Furniture (Blender)")]
        public static void Menu() => Debug.Log("[FurnitureProps3D] " + BuildAll());

        /// <summary>
        /// Коллайдер по всем частям предмета (не только по каркасу: у лестницы «каркас» — доски полатей наверху,
        /// у камина — труба). Обновляет BoxCollider существующих префабов мебели, не пересоздавая их (ссылки в сценах целы)
        /// </summary>
        [MenuItem("StealthCastle/3D/Props/Recalc Furniture Colliders")]
        public static void RecalcCollidersMenu() => Debug.Log("[FurnitureProps3D] colliders: " + RecalcColliders());

        public static string RecalcColliders()
        {
            var log = new System.Collections.Generic.List<string>();
            foreach (var dir in AssetDatabase.GetSubFolders(SourceRoot))
            {
                string name = System.IO.Path.GetFileName(dir);
                string path = $"{EditorUtil3D.PropsFolder}/{name}.prefab";
                if (AssetDatabase.LoadAssetAtPath<GameObject>(path) == null) continue;
                using var scope = new PrefabUtility.EditPrefabContentsScope(path);
                var box = scope.prefabContentsRoot.GetComponent<BoxCollider>();
                if (box == null) continue;
                box.center = AllBounds(scope.prefabContentsRoot).center;
                box.size = Vector3.Scale(AllBounds(scope.prefabContentsRoot).size, new Vector3(0.9f, 1f, 0.9f));
                log.Add($"{name} {box.size.x:0.00}×{box.size.y:0.00}×{box.size.z:0.00}");
            }
            return string.Join(", ", log);
        }

        /// <summary>Габарит всех сеток предмета в его локальных координатах</summary>
        private static Bounds AllBounds(GameObject root)
        {
            bool any = false;
            var b = new Bounds();
            foreach (var mf in root.GetComponentsInChildren<MeshFilter>())
            {
                if (mf.sharedMesh == null) continue;
                var mb = mf.sharedMesh.bounds;
                mb.center += mf.transform.localPosition;
                if (!any) { b = mb; any = true; } else b.Encapsulate(mb);
            }
            return b;
        }

        /// <summary>Цвет контура мебели = цвет чернил дома (тёмно-коричневый, как на концептах). Дальше — в инспекторе материалов</summary>
        [MenuItem("StealthCastle/3D/Props/Furniture Ink Color = House Ink")]
        public static void MatchInkColorMenu()
        {
            var c = HomeStump3D.InkMaterial().GetColor("_Color");
            foreach (var guid in AssetDatabase.FindAssets(InkPrefix + " t:Material", new[] { InkFolder }))
            {
                var m = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(guid));
                if (m == null || !m.name.StartsWith(InkPrefix) || m.name.Contains(NatureInkTag)) continue;   // контур природы — свой цвет
                m.SetColor("_Color", c);
                EditorUtility.SetDirty(m);
            }
            AssetDatabase.SaveAssets();
            Debug.Log("[FurnitureProps3D] ink color " + c);
        }

        /// <summary>Перенос контуров в дочерние объекты (тени; только префабы — сцены не трогает, T7), цвет чернил, снимки — одним проходом (batch)</summary>
        public static void FixShadowsAndInk() { MatchInkColorMenu(); Debug.Log("[Ink] " + WorldInk3D.MigratePrefabs()); PreviewMenu(); }

        /// <summary>Сборка и снимки одним проходом (для batch-режима)</summary>
        public static void BuildAndPreview() { Menu(); RecalcCollidersMenu(); PreviewMenu(); }

        public static string BuildAll()
        {
            EditorUtil3D.EnsureFolder(EditorUtil3D.PropsFolder);
            var log = new System.Collections.Generic.List<string>();
            foreach (var dir in AssetDatabase.GetSubFolders(SourceRoot))
                log.Add(Build(System.IO.Path.GetFileName(dir), dir));
            AssetDatabase.SaveAssets();
            return string.Join("; ", log);
        }

        /// <summary>
        /// Контур мебели: копия контура природы со сглаженными нормалями; width — начальное значение (дальше — инспектор).
        /// nature — цвет контура природы (тёмно-зелёный, M_outline_ink_nature) вместо чернил дома: деревья, камни, двор
        /// </summary>
        public static Material Ink(string suffix, float width, bool nature = false)
        {
            if (nature) suffix = NatureInkTag + suffix;
            string path = $"{InkFolder}/{InkPrefix}{suffix}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(WorldInk3D.NatureInk());
            // Тёмно-коричневые чернила, как на концептах предметов; природе — её цвет
            m.SetColor("_Color", nature ? WorldInk3D.NatureInk().GetColor("_Color") : HomeStump3D.InkMaterial().GetColor("_Color"));
            m.SetFloat("_Width", width);
            m.SetFloat("_SmoothNormalsInTangents", 1f);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        /// <summary>Копия сетки с усреднённой по совпадающим точкам нормалью в тангентах (для контура)</summary>
        private static Mesh SmoothTangentCopy(Mesh src, string path)
        {
            var mesh = AssetDatabase.LoadAssetAtPath<Mesh>(path);
            bool fresh = mesh == null;
            if (fresh) mesh = new Mesh();
            else mesh.Clear();
            mesh.name = src.name;
            mesh.indexFormat = src.indexFormat;
            mesh.vertices = src.vertices;
            mesh.normals = src.normals;
            mesh.uv = src.uv;
            mesh.subMeshCount = src.subMeshCount;
            for (int i = 0; i < src.subMeshCount; i++) mesh.SetTriangles(src.GetTriangles(i), i);
            var v = src.vertices;
            var n = src.normals;
            var sum = new System.Collections.Generic.Dictionary<Vector3Int, Vector3>();
            Vector3Int Key(Vector3 p) => new Vector3Int(Mathf.RoundToInt(p.x * 10000f), Mathf.RoundToInt(p.y * 10000f), Mathf.RoundToInt(p.z * 10000f));
            for (int i = 0; i < v.Length; i++)
            {
                var k = Key(v[i]);
                sum[k] = (sum.TryGetValue(k, out var acc) ? acc : Vector3.zero) + n[i];
            }
            var t = new Vector4[v.Length];
            for (int i = 0; i < v.Length; i++)
            {
                var s = sum[Key(v[i])];
                var d = s.sqrMagnitude > 1e-8f ? s.normalized : n[i];
                t[i] = new Vector4(d.x, d.y, d.z, 1f);
            }
            mesh.tangents = t;
            mesh.RecalculateBounds();
            if (fresh) AssetDatabase.CreateAsset(mesh, path);
            else EditorUtility.SetDirty(mesh);
            return mesh;
        }

        /// <summary>
        /// Снимок мебели в служебной сцене (открытые сцены не трогаются): рядом — старая версия &lt;Имя&gt;_Hunyuan, если есть.
        /// Два кадра: крупно и с расстояния игровой камеры. Картинки — в Concepts/Props/_previews/_furniture_&lt;Имя&gt;_*.png
        /// </summary>
        [MenuItem("StealthCastle/3D/Props/Preview Furniture (Blender)")]
        public static void PreviewMenu()
        {
            foreach (var dir in AssetDatabase.GetSubFolders(SourceRoot))
                Debug.Log("[FurnitureProps3D] " + Preview(System.IO.Path.GetFileName(dir)));
        }

        public static string Preview(string name, float pitch = 38f, float yaw = -20f, float fov = 30f, float gameDistance = 15f)
        {
            var sc = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
            GameObject Place(string prefabName, float x)
            {
                var pf = AssetDatabase.LoadAssetAtPath<GameObject>($"{EditorUtil3D.PropsFolder}/{prefabName}.prefab")
                         ?? AssetDatabase.LoadAssetAtPath<GameObject>($"{LegacyFolder}/{prefabName}.prefab");   // старая модель после замены
                if (pf == null) return null;
                var go = (GameObject)Object.Instantiate(pf);
                UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go, sc);
                go.transform.position = new Vector3(x, 0f, 0f);
                return go;
            }
            var item = Place(name, 0f);
            var ib = new Bounds(Vector3.zero, Vector3.zero);
            if (item != null)
                foreach (var r in item.GetComponentsInChildren<Renderer>()) ib.Encapsulate(r.bounds);
            if (item != null && ib.min.y < 0f)            // ручные предметы: начало — в хвате, поставить низом на пол
            {
                item.transform.position += Vector3.up * -ib.min.y;
                ib.center += Vector3.up * -ib.min.y;
            }
            float span = Mathf.Max(ib.size.x, Mathf.Max(ib.size.y, ib.size.z), 0.2f);
            bool old = Place(name + "_Hunyuan", span * 1.6f) != null;
            var floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(floor, sc);
            floor.transform.localScale = Vector3.one * 2f;
            var fm = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            fm.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Generated/Textures/House/T_floor_planks_warm.jpg"));
            fm.SetTextureScale("_BaseMap", new Vector2(10f, 10f));
            floor.GetComponent<Renderer>().sharedMaterial = fm;
            var lg = new GameObject("Sun");
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(lg, sc);
            var light = lg.AddComponent<Light>();
            light.type = LightType.Directional; light.intensity = 1.3f; light.shadows = LightShadows.Soft;
            light.color = new Color(1f, 0.95f, 0.86f);
            lg.transform.rotation = Quaternion.Euler(48f, -35f, 0f);
            var cg = new GameObject("Cam");
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(cg, sc);
            var cam = cg.AddComponent<Camera>();
            cam.scene = sc; cam.fieldOfView = fov; cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.32f, 0.36f, 0.34f);
            var target = new Vector3(old ? span * 0.8f : ib.center.x, ib.center.y, ib.center.z);
            var shots = new System.Collections.Generic.List<string>();
            foreach (var (tag, dist) in new[] { ("close", span * (old ? 3.6f : 2.4f)), ("game", gameDistance) })
            {
                var rot = Quaternion.Euler(pitch, yaw, 0f);
                cam.transform.SetPositionAndRotation(target - rot * Vector3.forward * dist, rot);
                const int W = 1600, H = 1200;
                var rt = new RenderTexture(W, H, 24) { antiAliasing = 4 };
                cam.targetTexture = rt; cam.Render();
                RenderTexture.active = rt;
                var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
                RenderTexture.active = null; cam.targetTexture = null; Object.DestroyImmediate(rt);
                string file = $"Concepts/Props/_previews/_furniture_{name}_{tag}.png"; // ArtSource/Generated удалён при чистке
                System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(file));
                System.IO.File.WriteAllBytes(file, tex.EncodeToPNG());
                Object.DestroyImmediate(tex);
                shots.Add(file);
            }
            UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(sc);
            Object.DestroyImmediate(fm);
            return name + ": " + string.Join(", ", shots);
        }

        private class Meta
        {
            public string collider = "box";
            /// <summary>"nature" — контур цвета природы</summary>
            public string ink = "";
            /// <summary>"frame" — сетка без деления на части (камень, бревно) получает толстый контур, а не тонкий</summary>
            public string single = "";
            /// <summary>Вариант существующего предмета (TreeLinden_B → "TreeLinden"): шейдер и радиус капсулы — как у него</summary>
            public string like = "";
            /// <summary>Радиус CapsuleCollider (collider: "capsule"), м; 0 — как у префаба like</summary>
            public float radius;
            public System.Collections.Generic.Dictionary<string, Vector3> sockets;
        }

        private static string JsonString(string json, string key)
        {
            var m = System.Text.RegularExpressions.Regex.Match(json, $@"""{key}""\s*:\s*""(\w*)""");
            return m.Success ? m.Groups[1].Value : "";
        }

        /// <summary>&lt;Имя&gt;.json рядом с FBX (пишет furn_lib.bake_to_atlas): {"collider": "box"|"none", "sockets": {"Flame": [x,y,z]}}</summary>
        private static Meta ReadMeta(string path)
        {
            var meta = new Meta();
            if (!System.IO.File.Exists(path)) return meta;
            string json = System.IO.File.ReadAllText(path);
            var c = System.Text.RegularExpressions.Regex.Match(json, @"""collider""\s*:\s*""(\w+)""");
            if (c.Success) meta.collider = c.Groups[1].Value;
            meta.ink = JsonString(json, "ink");
            meta.single = JsonString(json, "single");
            meta.like = JsonString(json, "like");
            var rm = System.Text.RegularExpressions.Regex.Match(json, @"""radius""\s*:\s*([-\d.eE]+)");
            if (rm.Success) meta.radius = float.Parse(rm.Groups[1].Value, System.Globalization.CultureInfo.InvariantCulture);
            var block = System.Text.RegularExpressions.Regex.Match(json, @"""sockets""\s*:\s*\{([^}]*)\}");
            if (block.Success)
            {
                meta.sockets = new System.Collections.Generic.Dictionary<string, Vector3>();
                var inv = System.Globalization.CultureInfo.InvariantCulture;
                foreach (System.Text.RegularExpressions.Match m in System.Text.RegularExpressions.Regex.Matches(block.Groups[1].Value,
                             @"""(\w+)""\s*:\s*\[\s*([-\d.eE]+)\s*,\s*([-\d.eE]+)\s*,\s*([-\d.eE]+)\s*\]"))
                    meta.sockets[m.Groups[1].Value] = new Vector3(float.Parse(m.Groups[2].Value, inv), float.Parse(m.Groups[3].Value, inv), float.Parse(m.Groups[4].Value, inv));
            }
            return meta;
        }

        /// <summary>Часть «Glow» (руна, варево в котле): светится цветом атласа, без контура — кайма легла бы чёрной рамкой вокруг свечения</summary>
        private static bool IsGlow(Mesh mesh) => mesh.name == "Glow" || mesh.name.EndsWith("_Glow");

        /// <summary>
        /// Материал свечения &lt;Имя&gt;_Glow.mat рядом с FBX: тот же атлас как цвет и как излучение. Создаётся один раз —
        /// яркость (_EmissionColor) и цвет дальше правятся в инспекторе
        /// </summary>
        private static Material GlowMaterial(string dir, string name, Material baseMat)
        {
            string path = $"{dir}/{name}_Glow.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            var tex = baseMat.GetTexture("_BaseMap");
            m.SetTexture("_BaseMap", tex);
            m.SetColor("_BaseColor", Color.white);
            m.SetFloat("_Smoothness", 0.3f);
            m.EnableKeyword("_EMISSION");
            m.SetTexture("_EmissionMap", tex);
            m.SetColor("_EmissionColor", Color.white * 1.6f);   // начальная яркость; дальше — инспектор
            m.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        private static bool IsFrame(Mesh mesh, Mesh[] meshes, Meta meta) =>
            mesh.name == FramePart || mesh.name.EndsWith("_" + FramePart)      // копия сетки — <Имя>_Frame
            || (meshes.Length == 1 && meta.single == "frame");

        /// <summary>Толстый и тонкий контур; мелочь меньше полуметра (свечи, книги) — самый тонкий: 1,2 см на 20-сантиметровой свече — жирный силуэт</summary>
        private static (Material frame, Material fine) Inks(Mesh[] meshes, Meta meta)
        {
            bool nature = meta.ink == "nature";
            float size = meshes.Max(x => Mathf.Max(x.bounds.size.x, Mathf.Max(x.bounds.size.y, x.bounds.size.z)));
            var frame = Ink("", 0.05f, nature);
            // Крона дерева в 1,2 см тонет на 15 м камеры — у природы тонкий контур толще (дальше — инспектор)
            var fine = size < 0.5f ? Ink("_tiny", nature ? 0.006f : 0.004f, nature) : Ink("_fine", nature ? 0.02f : 0.012f, nature);
            return (frame, fine);
        }

        /// <summary>
        /// Копия старого префаба и перенос его сетки/текстуры/материала в LegacyFolder (GUID ассетов сохраняются — копия цела).
        /// Сам файл префаба остаётся на месте: в нём будет новая модель, ссылки сцен не меняются
        /// </summary>
        private static void ArchiveLegacy(string name, string legacyPath)
        {
            if (!AssetDatabase.IsValidFolder(LegacyFolder)) AssetDatabase.CreateFolder("Assets", LegacyFolder.Substring("Assets/".Length));
            string copy = $"{LegacyFolder}/{name}{LegacySuffix}.prefab";
            if (AssetDatabase.LoadAssetAtPath<GameObject>(copy) == null && !AssetDatabase.CopyAsset(legacyPath, copy))
                Debug.LogWarning($"[FurnitureProps3D] {name}: copy of old prefab failed");
            string art = $"{LegacyArtRoot}/{name}{LegacySuffix}";
            if (AssetDatabase.IsValidFolder(art))
            {
                string err = AssetDatabase.MoveAsset(art, $"{LegacyFolder}/{name}{LegacySuffix}");
                if (!string.IsNullOrEmpty(err)) Debug.LogWarning($"[FurnitureProps3D] {name}: old art move failed — {err}");
            }
        }

        /// <summary>Шейдер материала старой модели генератора, если префаб ещё в старом виде (корень → «Model»); иначе null</summary>
        private static Shader LegacyShader(string prefabPath)
        {
            var pf = AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath);
            var model = pf != null ? pf.transform.Find(LegacyModel) : null;
            var mr = model != null ? model.GetComponent<MeshRenderer>() : null;
            if (mr == null) return null;
            var m = mr.sharedMaterial;
            return m != null && m.shader != null ? m.shader : OccluderMaterials3D.ShaderFor(pf.name);
        }

        /// <summary>
        /// Замена содержимого префаба модели генератора на месте (ссылки сцен — на корень, его Transform и «Model»: слой, материалы).
        /// «Model» остаётся тем же объектом (fileID) и получает каркас (или единственную сетку); прочие части — новые дочерние объекты
        /// с тем же слоем. Корень, его компоненты (CutawayOccluder в сценах), CapsuleCollider — не трогаются: на них завязана расстановка.
        /// BoxCollider подгоняется к новой сетке (у ящиков, плетня, мебели он по габариту)
        /// </summary>
        private static string ReplaceLegacy(string name, string prefabPath, Mesh[] meshes, Material mat, Meta meta)
        {
            using var scope = new PrefabUtility.EditPrefabContentsScope(prefabPath);
            var root = scope.prefabContentsRoot;
            var model = root.transform.Find(LegacyModel);
            var oldBounds = AllBounds(root);
            root.name = name;
            var (frameInk, fineInk) = Inks(meshes, meta);
            var frameMesh = meshes.FirstOrDefault(m => IsFrame(m, meshes, meta)) ?? meshes[0];
            int layer = model != null ? model.gameObject.layer : root.layer;
            int tris = 0;
            foreach (var mesh in meshes)
            {
                GameObject go;
                if (mesh == frameMesh && model != null) { go = model.gameObject; go.name = mesh.name; }
                else
                {
                    go = new GameObject(mesh.name) { layer = layer };
                    go.transform.SetParent(root.transform, false);
                }
                if (!go.TryGetComponent<MeshFilter>(out var mf)) mf = go.AddComponent<MeshFilter>();   // ?? не годится: «ложный null» Unity
                mf.sharedMesh = mesh;
                if (!go.TryGetComponent<MeshRenderer>(out var mr)) mr = go.AddComponent<MeshRenderer>();
                mr.sharedMaterials = new[] { mat };
                var ink = IsFrame(mesh, meshes, meta) ? frameInk : fineInk;
                var oc = go.transform.Find(WorldInk3D.OutlineChild);
                if (oc != null && oc.TryGetComponent<MeshRenderer>(out var ocr) && oc.TryGetComponent<MeshFilter>(out var ocf))
                {
                    ocf.sharedMesh = mesh;
                    ocr.sharedMaterial = ink;
                    ocr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                    ocr.receiveShadows = false;
                }
                else WorldInk3D.MakeChild(mr, mesh, ink);
                tris += mesh.triangles.Length / 3;
            }
            var newBounds = AllBounds(root);
            string col = "";
            if (meta.collider == "none")             // ручной предмет (медальон, книга) — без коллайдера, как у свечей
            {
                foreach (var c in root.GetComponents<Collider>()) Object.DestroyImmediate(c);
                col = "no collider";
            }
            else if (root.TryGetComponent<BoxCollider>(out var box))
            {
                box.center = newBounds.center;
                box.size = Vector3.Scale(newBounds.size, new Vector3(0.95f, 1f, 0.95f));
                col = $"box {box.size.x:0.00}×{box.size.y:0.00}×{box.size.z:0.00}";
            }
            else if (root.TryGetComponent<CapsuleCollider>(out var cap)) col = $"capsule r{cap.radius:0.00} h{cap.height:0.00} (kept)";
            else if (meta.collider != "none")
            {
                box = root.AddComponent<BoxCollider>();
                box.center = newBounds.center;
                box.size = Vector3.Scale(newBounds.size, new Vector3(0.95f, 1f, 0.95f));
                col = "box (new)";
            }
            if (meta.sockets != null)
                foreach (var kv in meta.sockets)
                {
                    var sock = root.transform.Find(kv.Key);
                    if (sock == null)
                    {
                        sock = new GameObject(kv.Key).transform;
                        sock.SetParent(root.transform, false);
                    }
                    sock.localPosition = kv.Value;
                }
            var o = oldBounds.size;
            var n = newBounds.size;
            return $"{name}: REPLACED {tris} tris, {meshes.Length} parts, old {o.x:0.00}×{o.y:0.00}×{o.z:0.00} → new {n.x:0.00}×{n.y:0.00}×{n.z:0.00}, {col}";
        }

        /// <summary>
        /// Batch: сборка/замена только перечисленных предметов и их снимки (мебель других сессий не трогается):
        /// Unity -batchmode -executeMethod StealthCastle.Isometric3D.EditorTools.FurnitureProps3D.BuildNamedBatch -furnitureNames A,B,C -quit
        /// </summary>
        public static void BuildNamedBatch()
        {
            var args = System.Environment.GetCommandLineArgs();
            int i = System.Array.IndexOf(args, "-furnitureNames");
            if (i < 0 || i + 1 >= args.Length) { Debug.LogError("[FurnitureProps3D] -furnitureNames A,B,C"); return; }
            EditorUtil3D.EnsureFolder(EditorUtil3D.PropsFolder);
            foreach (var name in args[i + 1].Split(','))
            {
                string dir = $"{SourceRoot}/{name.Trim()}";
                Debug.Log("[FurnitureProps3D] " + (AssetDatabase.IsValidFolder(dir) ? Build(name.Trim(), dir) : name + ": no folder"));
            }
            AssetDatabase.SaveAssets();
            foreach (var name in args[i + 1].Split(',')) Debug.Log("[FurnitureProps3D] " + Preview(name.Trim()));
        }

        /// <summary>
        /// Batch: «опушка» — перечисленные префабы вперемешку на поляне, игровая камера (проверка разнообразия вариантов):
        /// -executeMethod ...FurnitureProps3D.LineupBatch -furnitureNames A,B,C -lineupFile ArtSource/.../x.png
        /// </summary>
        public static void LineupBatch()
        {
            var args = System.Environment.GetCommandLineArgs();
            int i = System.Array.IndexOf(args, "-furnitureNames");
            int f = System.Array.IndexOf(args, "-lineupFile");
            if (i < 0 || f < 0 || i + 1 >= args.Length || f + 1 >= args.Length) { Debug.LogError("[FurnitureProps3D] -furnitureNames A,B -lineupFile path.png"); return; }
            Debug.Log("[FurnitureProps3D] " + Lineup(args[i + 1].Split(','), args[f + 1]));
        }

        public static string Lineup(string[] names, string file, float pitch = 38f, float yaw = -20f, float fov = 30f)
        {
            var sc = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
            var rnd = new System.Random(7);
            var placed = new System.Collections.Generic.List<(GameObject go, float r)>();
            foreach (var n in names)
            {
                var pf = AssetDatabase.LoadAssetAtPath<GameObject>($"{EditorUtil3D.PropsFolder}/{n.Trim()}.prefab");
                if (pf == null) continue;
                var go = (GameObject)Object.Instantiate(pf);
                UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go, sc);
                go.transform.rotation = Quaternion.Euler(0f, (float)rnd.NextDouble() * 360f, 0f);
                var b = new Bounds(go.transform.position, Vector3.zero);
                foreach (var r in go.GetComponentsInChildren<Renderer>()) b.Encapsulate(r.bounds);
                placed.Add((go, Mathf.Max(b.extents.x, b.extents.z)));
            }
            // Как лес: случайный порядок на сетке с разбросом — деревья, кусты и камни вперемешку, кроны соседей могут сходиться
            for (int k = placed.Count - 1; k > 0; k--) { int j = rnd.Next(k + 1); (placed[k], placed[j]) = (placed[j], placed[k]); }
            int cols = Mathf.CeilToInt(Mathf.Sqrt(placed.Count));
            const float cell = 4.2f;
            var all = new Bounds(Vector3.zero, Vector3.zero);
            for (int k = 0; k < placed.Count; k++)
            {
                var go = placed[k].go;
                float jx = ((float)rnd.NextDouble() - 0.5f) * cell * 0.7f, jz = ((float)rnd.NextDouble() - 0.5f) * cell * 0.7f;
                go.transform.position = new Vector3((k % cols) * cell + jx, 0f, (k / cols) * cell + jz);
                foreach (var rr in go.GetComponentsInChildren<Renderer>()) all.Encapsulate(rr.bounds);
            }
            var floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(floor, sc);
            floor.transform.position = new Vector3(all.center.x, 0f, all.center.z);
            float span = Mathf.Max(all.size.x, all.size.z);
            floor.transform.localScale = Vector3.one * span * 0.5f;
            var fm = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            fm.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Generated/Nature/Ground/Ground_grass.jpg"));
            fm.SetTextureScale("_BaseMap", Vector2.one * span * 0.25f);
            floor.GetComponent<Renderer>().sharedMaterial = fm;
            var lg = new GameObject("Sun");
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(lg, sc);
            var light = lg.AddComponent<Light>();
            light.type = LightType.Directional; light.intensity = 1.3f; light.shadows = LightShadows.Soft;
            light.color = new Color(1f, 0.95f, 0.86f);
            lg.transform.rotation = Quaternion.Euler(48f, -35f, 0f);
            var cg = new GameObject("Cam");
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(cg, sc);
            var cam = cg.AddComponent<Camera>();
            cam.scene = sc; cam.fieldOfView = fov; cam.clearFlags = CameraClearFlags.SolidColor;
            cam.backgroundColor = new Color(0.32f, 0.36f, 0.34f);
            cam.farClipPlane = 500f;
            var rot = Quaternion.Euler(pitch, yaw, 0f);
            // Два кадра: вся поляна (сфера габарита целиком в кадре) и с расстояния игровой камеры (15 м) на середину
            float fit = all.extents.magnitude / Mathf.Sin(fov * 0.5f * Mathf.Deg2Rad) * 0.55f;   // сфера с запасом: поляна в кадре без пустых краёв
            foreach (var (suffix, dist) in new[] { ("", fit), ("_game", 15f) })
            {
                cam.transform.SetPositionAndRotation(all.center - rot * Vector3.forward * dist, rot);
                const int W = 2400, H = 1350;
                var rt = new RenderTexture(W, H, 24) { antiAliasing = 4 };
                cam.targetTexture = rt; cam.Render();
                RenderTexture.active = rt;
                var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
                tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
                RenderTexture.active = null; cam.targetTexture = null; Object.DestroyImmediate(rt);
                string path = suffix == "" ? file : System.IO.Path.ChangeExtension(file, null) + suffix + ".png";
                System.IO.File.WriteAllBytes(path, tex.EncodeToPNG());
                Object.DestroyImmediate(tex);
            }
            UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(sc);
            Object.DestroyImmediate(fm);
            return $"lineup {placed.Count} → {file}";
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
            var meshes = AssetDatabase.LoadAllAssetsAtPath(fbx).OfType<Mesh>()
                .Select(m => SmoothTangentCopy(m, $"{dir}/{name}_{m.name}.asset")).ToArray();
            if (meshes.Length == 0) return name + ": no mesh";

            // Замена модели генератора: <Имя>_Hunyuan.prefab переименовывается в <Имя>.prefab (GUID тот же — ссылки сцен целы),
            // и его содержимое меняется на месте (ReplaceLegacy). Новый префаб рядом не создаётся
            string prefabPath = $"{EditorUtil3D.PropsFolder}/{name}.prefab";
            string legacyPath = $"{EditorUtil3D.PropsFolder}/{name}{LegacySuffix}.prefab";
            Shader legacyShader = null;
            if (AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath) == null && AssetDatabase.LoadAssetAtPath<GameObject>(legacyPath) != null)
            {
                legacyShader = LegacyShader(legacyPath);
                ArchiveLegacy(name, legacyPath);
                string err = AssetDatabase.MoveAsset(legacyPath, prefabPath);
                if (!string.IsNullOrEmpty(err)) return $"{name}: move failed — {err}";
            }
            else legacyShader = LegacyShader(prefabPath);

            var meta = ReadMeta($"{dir}/{name}.json");
            var like = string.IsNullOrEmpty(meta.like) ? null : AssetDatabase.LoadAssetAtPath<GameObject>($"{EditorUtil3D.PropsFolder}/{meta.like}.prefab");
            string matPath = $"{dir}/{name}.mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(matPath);
            if (mat == null)
            {
                // Шейдер — как у старой модели или у предмета-образца варианта (деревьям — OccluderLit: крона растворяется, когда закрывает героиню)
                var likeRenderer = like != null ? like.GetComponentInChildren<MeshRenderer>() : null;
                var likeMat = likeRenderer != null ? likeRenderer.sharedMaterial : null;
                var shader = legacyShader != null ? legacyShader : likeMat != null ? likeMat.shader : OccluderMaterials3D.ShaderFor(name);
                mat = new Material(shader);
                mat.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>($"{dir}/{name}_BaseColor.png"));
                mat.SetColor("_BaseColor", Color.white);
                mat.SetFloat("_Smoothness", 0.15f); // Как у остальных пропсов — матовое
                AssetDatabase.CreateAsset(mat, matPath);
            }

            if (legacyShader != null) return ReplaceLegacy(name, prefabPath, meshes, mat, meta);
            if (AssetDatabase.LoadAssetAtPath<GameObject>(prefabPath) != null)
            {
                using var scope = new PrefabUtility.EditPrefabContentsScope(prefabPath);
                var filters = scope.prefabContentsRoot.GetComponentsInChildren<MeshFilter>();
                int matched = 0;
                foreach (var mf in filters)
                {
                    var mesh = meshes.FirstOrDefault(x => x.name == mf.gameObject.name);
                    if (mesh != null) { mf.sharedMesh = mesh; matched++; }
                }
                int partCount = filters.Count(f => f.gameObject.name != WorldInk3D.OutlineChild && f.transform.parent == scope.prefabContentsRoot.transform);
                if (matched == 0 || matched != meshes.Length || partCount != meshes.Length)
                {
                    // Части модели сменились (зеркало: было Frame + Contents, стала одна сетка из генератора) —
                    // пересобрать части на месте: корень и GUID префаба те же, ссылки сцен и HomeDressing целы
                    var root0 = scope.prefabContentsRoot;
                    foreach (var mf in root0.GetComponentsInChildren<MeshFilter>(true))
                        if (mf != null && mf.transform.parent == root0.transform) Object.DestroyImmediate(mf.gameObject);
                    var meta0 = ReadMeta($"{dir}/{name}.json");
                    var (fInk, tInk) = Inks(meshes, meta0);
                    foreach (var mesh in meshes)
                    {
                        var go = new GameObject(mesh.name) { layer = root0.layer };
                        go.transform.SetParent(root0.transform, false);
                        go.AddComponent<MeshFilter>().sharedMesh = mesh;
                        var mr = go.AddComponent<MeshRenderer>();
                        mr.sharedMaterial = mat;
                        if (IsGlow(mesh)) { mr.sharedMaterial = GlowMaterial(dir, name, mat); continue; }   // свечение — без контура
                        WorldInk3D.MakeChild(mr, mesh, IsFrame(mesh, meshes, meta0) ? fInk : tInk);
                    }
                    if (meta0.sockets != null)
                        foreach (var kv in meta0.sockets)
                        {
                            var sock = root0.transform.Find(kv.Key) ?? new GameObject(kv.Key).transform;
                            sock.SetParent(root0.transform, false);
                            sock.localPosition = kv.Value;
                        }
                    // Предмет сменил назначение (котёл двора → станция зельевара 1,4 м): старая капсула мала — коробка по новой сетке
                    if (meta0.collider == "box" && root0.TryGetComponent<CapsuleCollider>(out var oldCap) && !root0.TryGetComponent<BoxCollider>(out _))
                    {
                        Object.DestroyImmediate(oldCap);
                        root0.AddComponent<BoxCollider>();
                    }
                    if (root0.TryGetComponent<BoxCollider>(out var bx))
                    {
                        var ab = AllBounds(root0);
                        bx.center = ab.center;
                        bx.size = Vector3.Scale(ab.size, new Vector3(0.9f, 1f, 0.9f));
                    }
                    return name + ": parts rebuilt in place";
                }
                // Контур — дочерний объект с той же сеткой
                foreach (var mf in filters)
                    if (mf.gameObject.name == WorldInk3D.OutlineChild && mf.transform.parent != null && mf.transform.parent.TryGetComponent<MeshFilter>(out var pmf))
                        mf.sharedMesh = pmf.sharedMesh;
                return name + ": meshes updated";
            }

            var root = new GameObject(name);
            var (frameInk, fineInk) = Inks(meshes, meta);
            Bounds frameBounds = meshes[0].bounds;
            int tris = 0;
            foreach (var mesh in meshes)
            {
                var go = new GameObject(mesh.name);
                go.transform.SetParent(root.transform, false);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                bool frame = IsFrame(mesh, meshes, meta);
                var mr = go.AddComponent<MeshRenderer>();
                mr.sharedMaterial = mat;
                tris += mesh.triangles.Length / 3;
                if (IsGlow(mesh)) { mr.sharedMaterial = GlowMaterial(dir, name, mat); continue; }   // свечение — без контура
                tris -= mesh.triangles.Length / 3;
                // Контур — дочерним объектом без тени (вторым материалом объект терял тень)
                WorldInk3D.MakeChild(mr, mesh, frame ? frameInk : fineInk);
                if (frame) frameBounds = mesh.bounds;
                tris += mesh.triangles.Length / 3;
            }
            // Коллайдер — по каркасу, чуть уже: героиня подходит вплотную, а книги и лиана не цепляют.
            // Ручные предметы (свеча, фонарь) — без коллайдера: их держит героиня
            if (meta.collider == "capsule")
            {
                // Деревья, кусты, камни: капсула по стволу у земли (не по кроне), как у исходных моделей; ствол — в начале координат
                var all = AllBounds(root);
                var cap = root.AddComponent<CapsuleCollider>();
                float rad = meta.radius > 0f ? meta.radius
                    : like != null && like.TryGetComponent<CapsuleCollider>(out var lc) ? lc.radius : 0.3f;
                cap.radius = rad;
                cap.height = Mathf.Max(all.size.y, 2f * rad);
                cap.center = new Vector3(0f, cap.height * 0.5f, 0f);
            }
            else if (meta.collider != "none")
            {
                var box = root.AddComponent<BoxCollider>();
                box.center = frameBounds.center;
                box.size = Vector3.Scale(frameBounds.size, new Vector3(0.95f, 1f, 0.95f));
            }
            // Точки крепления из Blender (огонь свечи/алтаря, хват) — пустые дочерние объекты: к ним цепляются эффекты и рука
            if (meta.sockets != null)
                foreach (var kv in meta.sockets)
                {
                    var sock = new GameObject(kv.Key);
                    sock.transform.SetParent(root.transform, false);
                    sock.transform.localPosition = kv.Value;
                }
            var saved = PrefabUtility.SaveAsPrefabAsset(root, prefabPath);
            Object.DestroyImmediate(root);
            var s = frameBounds.size;
            return $"{saved.name}: {tris} tris, {meshes.Length} parts, frame {s.x:0.00}×{s.y:0.00}×{s.z:0.00}";
        }
    }
}
