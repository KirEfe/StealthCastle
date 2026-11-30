using System.Collections.Generic;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Кит дома из Tools/Blender/build_house_kit.py: Assets/Art/Generated/House/Kit/HouseKit.fbx (+ HouseKit.json — слоты
    /// материалов каждого модуля по порядку) → префабы Assets/Prefabs/Isometric3D/HouseKit/&lt;Модуль&gt;.prefab.
    /// Модуль 2 м, развёртка «1 UV = 1 м»; материалы M_* (Materials/House) — тайлинг 0,5 = повтор 2 м, совпадает на стыках.
    /// Стены — слой Wall и «дыра» вокруг героини (CutawayOccluder3D, шейдер OccluderLit), полы — слой Ground.
    /// Префаб создаётся один раз: материалы, коллайдер, слой дальше правятся в префабе, пересборка меняет только сетку
    /// </summary>
    public static class HouseKit3D
    {
        private const string KitFolder = "Assets/Art/Generated/House/Kit";
        private const string MatFolder = "Assets/Art/Generated/Materials/House";
        public const string PrefabFolder = "Assets/Prefabs/Isometric3D/HouseKit";
        // Имя на MI_WindowGlass — его находит WindowGlow3D и зажигает ночью (Д8)
        private const string GlassMaterial = "MI_WindowGlass_House";

        // Слот из Blender → материал по умолчанию (при создании префаба; дальше — в префабе)
        private static readonly Dictionary<string, string> SlotMaterial = new()
        {
            { "Ext", "M_wall_boards_ext" }, { "Int", "M_wall_plaster" }, { "Int2", "M_wall_plaster" },
            { "Trim", "M_wood_beam" }, { "Stone", "M_wall_stone" }, { "Floor", "M_floor_planks" },
            { "Flag", "M_floor_flagstone" }, { "Roof", "M_roof_shingles" }, { "Planks", "M_wall_planks" },
            { "Glass", GlassMaterial },
            { "Carved", "M_trim_carved" }, { "Accent", "M_trim_accent" }, // Наличники, фронтон крыльца: крашеное дерево
        };

        [MenuItem("StealthCastle/3D/House/Build House Kit")]
        public static void BuildFromMenu() => Debug.Log("[HouseKit3D] " + Build());

        public static string Build() => Build(false);

        /// <summary>recreate — удалить префабы и собрать заново (сбросит ручные правки префабов кита)</summary>
        public static string Build(bool recreate)
        {
            string fbx = $"{KitFolder}/HouseKit.fbx";
            var importer = AssetImporter.GetAtPath(fbx) as ModelImporter;
            if (importer == null) return "no " + fbx;
            if (importer.materialImportMode != ModelImporterMaterialImportMode.None || importer.animationType != ModelImporterAnimationType.None)
            {
                importer.materialImportMode = ModelImporterMaterialImportMode.None;
                importer.animationType = ModelImporterAnimationType.None;
                importer.SaveAndReimport();
            }
            var json = AssetDatabase.LoadAssetAtPath<TextAsset>($"{KitFolder}/HouseKit.json");
            if (json == null) return "no HouseKit.json";
            var slots = ParseSlots(json.text);
            PrepareMaterials();
            PieceAuthoring3D.EnsureFolder(PrefabFolder);

            var meshes = new Dictionary<string, Mesh>();
            foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(fbx))
                if (asset is Mesh mesh) meshes[mesh.name] = mesh;
            var log = new List<string>();
            foreach (var kv in meshes)
            {
                if (kv.Key.Contains("__") || !slots.ContainsKey(kv.Key)) continue; // половинки стен — внутри префаба стены
                string path = $"{PrefabFolder}/{kv.Key}.prefab";
                if (recreate && AssetDatabase.LoadAssetAtPath<GameObject>(path) != null) AssetDatabase.DeleteAsset(path);
                meshes.TryGetValue(kv.Key + "__Base", out var baseMesh);
                meshes.TryGetValue(kv.Key + "__Upper", out var upperMesh);
                log.Add(BuildPiece(kv.Value, slots, baseMesh, upperMesh));
            }
            AssetDatabase.SaveAssets();
            return string.Join("; ", log);
        }

        private static string BuildPiece(Mesh mesh, Dictionary<string, List<string>> allSlots, Mesh baseMesh, Mesh upperMesh)
        {
            var slots = allSlots[mesh.name];
            string path = $"{PrefabFolder}/{mesh.name}.prefab";
            var existing = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            if (existing != null)
            {
                using var scope = new PrefabUtility.EditPrefabContentsScope(path);
                foreach (var mf in scope.prefabContentsRoot.GetComponentsInChildren<MeshFilter>())
                    mf.sharedMesh = mf.name == "Visual_Base" && baseMesh != null ? baseMesh : mf.name == "Visual_Upper" && upperMesh != null ? upperMesh : mesh;
                foreach (var mc in scope.prefabContentsRoot.GetComponentsInChildren<MeshCollider>()) mc.sharedMesh = mesh;
                return mesh.name + ": mesh updated";
            }

            string n = mesh.name;
            bool isFloor = n.StartsWith("Floor_");
            bool isWall = n.StartsWith("Wall_") || n.StartsWith("Corner_") || n.StartsWith("Plinth_");
            bool decor = n.StartsWith("Shutters_") || n.StartsWith("Window_Boarded") || n.StartsWith("Window_Nalichnik");
            if (n.StartsWith("Porch_")) isWall = true; // Козырёк крыльца может закрыть героиню у двери — «дыра», как у стен

            var root = new GameObject(n);
            root.layer = PieceAuthoring3D.LayerOrDefault(isFloor ? "Ground" : "Wall"); // до визуалов — они берут слой корня
            if (baseMesh != null && upperMesh != null)
            {
                // Стена делится: цоколь остаётся, верх прячет HouseFloors3D, когда героиня на этом этаже (Д19)
                Visual(root, "Visual_Base", baseMesh, allSlots[baseMesh.name], wainscot: true);
                Visual(root, "Visual_Upper", upperMesh, allSlots[upperMesh.name]);
            }
            else if (n.Contains("_Door_"))
                Visual(root, "Visual_Upper", mesh, slots); // Перемычка над дверью — целиком «верх»
            else
            {
                root.AddComponent<MeshFilter>().sharedMesh = mesh;
                root.AddComponent<MeshRenderer>().sharedMaterials = Mats(slots);
            }
            if (!decor) root.AddComponent<MeshCollider>().sharedMesh = mesh;
            root.isStatic = true;
            if (isWall && mesh.bounds.max.y >= WallBlock3D.CutawayMinHeight)
            {
                var occ = root.AddComponent<CutawayOccluder3D>();
                var so = new SerializedObject(occ);
                so.FindProperty("mode").enumValueIndex = (int)CutawayOccluder3D.Mode.Window; // стена — окно по форме тела, а не растворение
                so.ApplyModifiedPropertiesWithoutUndo();
            }
            PrefabUtility.SaveAsPrefabAsset(root, path);
            Object.DestroyImmediate(root);
            return $"{n}: {slots.Count} slots, {mesh.bounds.size.x:0.##}×{mesh.bounds.size.y:0.##}×{mesh.bounds.size.z:0.##}";
        }

        private static Material[] Mats(List<string> slots, bool wainscot = false)
        {
            var mats = new Material[slots.Count];
            for (int i = 0; i < slots.Count; i++)
            {
                string m = SlotMaterial.TryGetValue(slots[i], out var mm) ? mm : "M_wall_plaster";
                // Цоколь изнутри — панель из досок: опущенная стена этажа читается тёплой деревянной полосой, не голой побелкой
                if (wainscot && (slots[i] == "Int" || slots[i] == "Int2")) m = "M_wall_planks";
                mats[i] = AssetDatabase.LoadAssetAtPath<Material>($"{MatFolder}/{m}.mat");
            }
            return mats;
        }

        private static void Visual(GameObject root, string name, Mesh mesh, List<string> slots, bool wainscot = false)
        {
            var go = new GameObject(name);
            go.transform.SetParent(root.transform, false);
            go.layer = root.layer;
            go.isStatic = true;
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = Mats(slots, wainscot);
        }

        /// <summary>Материалы кита — на OccluderLit («дыра» вокруг героини работает только с ним); обои — повтор 1 м (кратен модулю)</summary>
        private static void PrepareMaterials()
        {
            var occluder = Shader.Find("StealthCastle/OccluderLit");
            foreach (var guid in AssetDatabase.FindAssets("t:Material", new[] { MatFolder }))
            {
                var m = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(guid));
                if (occluder != null && m.shader != occluder)
                {
                    var tex = m.GetTexture("_BaseMap");
                    var scale = m.GetTextureScale("_BaseMap");
                    m.shader = occluder;
                    m.SetTexture("_BaseMap", tex);
                    m.SetTextureScale("_BaseMap", scale);
                    if (m.name == "M_wallpaper_faded") m.SetTextureScale("_BaseMap", Vector2.one);
                    EditorUtility.SetDirty(m);
                }
            }
            if (AssetDatabase.LoadAssetAtPath<Material>($"{MatFolder}/M_window_glass.mat") != null)
                AssetDatabase.DeleteAsset($"{MatFolder}/M_window_glass.mat"); // старое имя — WindowGlow3D его не видел
            // Крашеное дерево наличников: мазки побелки, подкрашенные (бирюза — доски, охра — розетки)
            Painted("M_trim_carved", new Color(0.6f, 0.78f, 0.8f), occluder);
            Painted("M_trim_accent", new Color(0.88f, 0.62f, 0.28f), occluder);
            string glassPath = $"{MatFolder}/{GlassMaterial}.mat";
            if (AssetDatabase.LoadAssetAtPath<Material>(glassPath) == null)
            {
                var g = new Material(occluder != null ? occluder : Shader.Find("Universal Render Pipeline/Lit"));
                g.SetColor("_BaseColor", new Color(0.12f, 0.16f, 0.22f)); // тёмное стекло днём; ночью эмиссию задаёт WindowGlow3D
                g.SetFloat("_Smoothness", 0.7f);
                g.EnableKeyword("_EMISSION");
                g.SetColor("_EmissionColor", Color.black);
                g.globalIlluminationFlags = MaterialGlobalIlluminationFlags.RealtimeEmissive;
                AssetDatabase.CreateAsset(g, glassPath);
            }
        }

        private static void Painted(string name, Color tint, Shader shader)
        {
            string path = $"{MatFolder}/{name}.mat";
            if (AssetDatabase.LoadAssetAtPath<Material>(path) != null) return;
            var m = new Material(shader != null ? shader : Shader.Find("Universal Render Pipeline/Lit"));
            m.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>("Assets/Art/Generated/Textures/House/T_wall_plaster.jpg"));
            m.SetColor("_BaseColor", tint);
            m.SetFloat("_Smoothness", 0.12f);
            AssetDatabase.CreateAsset(m, path);
        }

        /// <summary>HouseKit.json: { "Модуль": ["Слот", …], … }</summary>
        private static Dictionary<string, List<string>> ParseSlots(string text)
        {
            var result = new Dictionary<string, List<string>>();
            var obj = MiniJson3D.Obj(MiniJson3D.Parse(text));
            if (obj == null) return result;
            foreach (var kv in obj)
            {
                var list = new List<string>();
                foreach (var s in MiniJson3D.Arr(kv.Value)) list.Add(s as string);
                result[kv.Key] = list;
            }
            return result;
        }
    }
}
