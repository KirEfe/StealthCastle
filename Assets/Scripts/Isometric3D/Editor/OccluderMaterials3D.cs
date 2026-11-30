using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Материалы стен и деревьев — на шейдере StealthCastle/OccluderLit (копия URP Lit + «дыра» вокруг героини).
    /// Свойства у шейдеров одинаковые, поэтому цвет и текстура при смене сохраняются. Режет дыра только помеченные
    /// рендереры (WallBlock3D, CutawayOccluder3D): бочки и ящики из тех же материалов выглядят как раньше.
    /// </summary>
    public static class OccluderMaterials3D
    {
        public const string ShaderName = "StealthCastle/OccluderLit";

        private static readonly string[] Paths =
        {
            "Assets/Art/Generated/Materials/Gen_Mortar.mat",
            "Assets/Art/Generated/Materials/Gen_Stone.mat",
            "Assets/Art/Generated/Materials/Gen_StoneDark.mat",
            "Assets/Art/Generated/Materials/Gen_Wood.mat",
            "Assets/Art/Generated/Materials/Gen_WoodDark.mat",
            "Assets/Prefabs/Isometric3D/Materials/World_Crown.mat",
            "Assets/Prefabs/Isometric3D/Materials/World_Trunk.mat",
            // Деревья (Z1; с 2026-11-28 — модели из Blender, Art/Generated/Furniture) и ленты дуба — крона растворяется целиком, когда закрывает героиню
            "Assets/Art/Generated/Furniture/TreePine/TreePine.mat",
            "Assets/Art/Generated/Furniture/TreeBirch/TreeBirch.mat",
            "Assets/Art/Generated/Furniture/TreeYoung/TreeYoung.mat",
            "Assets/Art/Generated/Furniture/TreeLinden/TreeLinden.mat",
            "Assets/Art/Generated/Furniture/DeadTree/DeadTree.mat",
            "Assets/Art/Generated/Furniture/OakOld/OakOld.mat",
            "Assets/Prefabs/Isometric3D/Materials/Z1_RibbonRed.mat",
            "Assets/Prefabs/Isometric3D/Materials/Z1_RibbonWhite.mat",
            "Assets/Prefabs/Isometric3D/Materials/Z1_RibbonAmber.mat",
        };

        private static readonly string[] TreeModels =
        {
            "Assets/Art/Generated/Furniture/TreePine/TreePine.fbx",
            "Assets/Art/Generated/Furniture/TreeBirch/TreeBirch.fbx",
            "Assets/Art/Generated/Furniture/TreeYoung/TreeYoung.fbx",
            "Assets/Art/Generated/Furniture/TreeLinden/TreeLinden.fbx",
            "Assets/Art/Generated/Furniture/DeadTree/DeadTree.fbx",
            "Assets/Art/Generated/Furniture/OakOld/OakOld.fbx",
        };

        /// <summary>Шейдер для нового материала с таким именем: OccluderLit для стен и деревьев, иначе URP Lit</summary>
        public static Shader ShaderFor(string materialName)
        {
            foreach (var path in Paths)
            {
                if (System.IO.Path.GetFileNameWithoutExtension(path) == materialName)
                {
                    var shader = Shader.Find(ShaderName);
                    if (shader != null) return shader;
                }
            }
            return Shader.Find("Universal Render Pipeline/Lit");
        }

        [MenuItem("StealthCastle/3D/Art/Apply Wall Cut Shader to Materials")]
        public static void Apply()
        {
            var shader = Shader.Find(ShaderName);
            if (shader == null)
            {
                Debug.LogError($"[OccluderMaterials3D] Shader {ShaderName} not found");
                return;
            }
            int changed = 0;
            foreach (var path in Paths)
            {
                var material = AssetDatabase.LoadAssetAtPath<Material>(path);
                if (material == null || material.shader == shader) continue;
                material.shader = shader;
                EditorUtility.SetDirty(material);
                changed++;
            }
            AssetDatabase.SaveAssets();
            Debug.Log($"[OccluderMaterials3D] Materials switched to {ShaderName}: {changed}");

            // Модели деревьев: Read/Write — WallCutaway3D строит по вершинам форму кроны (растворять, только когда крона и правда закрывает)
            int readable = 0;
            foreach (var path in TreeModels)
            {
                if (AssetImporter.GetAtPath(path) is not ModelImporter importer || importer.isReadable) continue;
                importer.isReadable = true;
                importer.SaveAndReimport();
                readable++;
            }
            Debug.Log($"[OccluderMaterials3D] Tree models made readable: {readable}");
        }
    }
}
