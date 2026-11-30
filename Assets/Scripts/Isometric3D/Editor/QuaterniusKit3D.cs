using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Паки Quaternius (CC0) в Assets/ThirdParty/Quaternius: материалы из FBX выносятся в папку Materials
    /// и переводятся на StealthCastle/OccluderLit (дыра вокруг героини режет только помеченные рендереры).
    /// Листва, трава, цветы — вырез по альфе, двусторонние (_SC_TWO_SIDED, _Cull = 0 — тени с обеих сторон).
    /// </summary>
    public static class QuaterniusKit3D
    {
        public const string Root = "Assets/ThirdParty/Quaternius";

        /// <summary>Паки окружения (не трогаем UniversalAnimationLibrary — манекены персонажей)</summary>
        public static readonly string[] PackFolders =
        {
            Root + "/StylizedNatureMegaKit",
            Root + "/MedievalVillageMegaKit",
        };

        /// <summary>Подстроки имён материалов с вырезом по альфе</summary>
        private static readonly string[] CutoutNames = { "Leaves", "Leaf", "Grass", "Flowers" };

        [MenuItem("StealthCastle/3D/Art/Setup Quaternius Materials")]
        public static void SetupMaterials()
        {
            var shader = Shader.Find(OccluderMaterials3D.ShaderName);
            if (shader == null)
            {
                Debug.LogError($"[QuaterniusKit3D] Shader {OccluderMaterials3D.ShaderName} not found");
                return;
            }

            int extracted = 0, configured = 0;
            foreach (var guid in AssetDatabase.FindAssets("t:Model", ExistingPacks()))
            {
                extracted += ExtractMaterials(AssetDatabase.GUIDToAssetPath(guid));
            }
            AssetDatabase.Refresh();

            foreach (var guid in AssetDatabase.FindAssets("t:Material", ExistingPacks()))
            {
                var material = AssetDatabase.LoadAssetAtPath<Material>(AssetDatabase.GUIDToAssetPath(guid));
                if (material == null) continue;
                Configure(material, shader);
                configured++;
            }
            AssetDatabase.SaveAssets();
            Debug.Log($"[QuaterniusKit3D] Materials extracted: {extracted}, configured: {configured}");
        }

        /// <summary>Вынести встроенные материалы FBX в «папка пака/Materials» (общие по имени для всех моделей пака)</summary>
        private static int ExtractMaterials(string modelPath)
        {
            var packFolder = Path.GetDirectoryName(Path.GetDirectoryName(modelPath)).Replace('\\', '/');
            var folder = $"{packFolder}/Materials";
            if (!AssetDatabase.IsValidFolder(folder)) AssetDatabase.CreateFolder(packFolder, "Materials");

            var importer = (ModelImporter)AssetImporter.GetAtPath(modelPath);
            int count = 0;
            var remap = new Dictionary<string, Material>();
            foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(modelPath))
            {
                if (!(asset is Material embedded)) continue;
                var target = $"{folder}/{embedded.name}.mat";
                var existing = AssetDatabase.LoadAssetAtPath<Material>(target);
                if (existing == null)
                {
                    var copy = new Material(embedded);
                    AssetDatabase.CreateAsset(copy, target);
                    existing = copy;
                    count++;
                }
                remap[embedded.name] = existing;
            }
            if (remap.Count == 0) return count;
            foreach (var pair in remap)
            {
                importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material), pair.Key), pair.Value);
            }
            importer.SaveAndReimport();
            return count;
        }

        private static void Configure(Material material, Shader shader)
        {
            var baseMap = material.GetTexture("_BaseMap") ?? material.mainTexture;
            var color = material.HasProperty("_BaseColor") ? material.GetColor("_BaseColor") : Color.white;
            if (material.shader != shader) material.shader = shader;
            if (baseMap != null) material.SetTexture("_BaseMap", baseMap);
            material.SetColor("_BaseColor", color);
            material.SetFloat("_Smoothness", 0.08f);
            material.SetFloat("_Metallic", 0f);

            bool cutout = false;
            foreach (var n in CutoutNames) cutout |= material.name.Contains(n);
            material.SetFloat("_AlphaClip", cutout ? 1f : 0f);
            material.SetFloat("_Cutoff", 0.5f);
            material.SetFloat("_Cull", cutout ? 0f : 2f);
            SetKeyword(material, "_ALPHATEST_ON", cutout);
            SetKeyword(material, "_SC_TWO_SIDED", cutout);
            material.renderQueue = cutout ? (int)UnityEngine.Rendering.RenderQueue.AlphaTest : -1;

            // Стекло окон: эмиссия включена, цвет задаёт ночью WindowGlow3D (днём почти чёрный — окно просто стекло)
            bool glass = material.name.Contains("WindowGlass");
            SetKeyword(material, "_EMISSION", glass);
            if (glass)
            {
                material.SetColor("_BaseColor", new Color(0.32f, 0.36f, 0.4f));
                // Не чёрный: URP при проверке материала выключает _EMISSION у чёрной эмиссии (FixupEmissiveFlag)
                material.SetColor("_EmissionColor", new Color(0.03f, 0.02f, 0.01f));
                material.SetFloat("_Smoothness", 0.6f);
                material.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            }
            EditorUtility.SetDirty(material);
        }

        private static string[] ExistingPacks() => System.Array.FindAll(PackFolders, AssetDatabase.IsValidFolder);

        private static void SetKeyword(Material material, string keyword, bool on)
        {
            if (on) material.EnableKeyword(keyword);
            else material.DisableKeyword(keyword);
        }
    }
}
