using System.Collections.Generic;
using StealthCastle.Isometric3D.Testing;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Сцена лаборатории баланса: камера, свет и BalanceLab3D со всеми кусками проекта.
    /// Без GameManager — стражи сразу патрулируют.
    /// </summary>
    public static class BalanceLabSceneBuilder
    {
        public const string ScenePath = "Assets/Scenes/Isometric3D_Lab.unity";

        [MenuItem("StealthCastle/3D/Balance Lab/Create Lab Scene")]
        public static void CreateScene()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);

            var cameraGo = new GameObject("Main Camera") { tag = "MainCamera" };
            var camera = cameraGo.AddComponent<Camera>();
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = new Color(0.08f, 0.08f, 0.1f);
            camera.GetUniversalAdditionalCameraData().SetRenderer(LevelPieces3DBuilder.FindUniversalRendererIndex());

            var lightGo = new GameObject("Directional Light");
            var light = lightGo.AddComponent<Light>();
            light.type = LightType.Directional;
            light.intensity = 1.1f;
            lightGo.transform.rotation = Quaternion.Euler(50f, -30f, 0f);

            var lab = new GameObject("BalanceLab").AddComponent<BalanceLab3D>();
            lab.SetPieces(FindPiecePrefabs());
            var serialized = new SerializedObject(lab);
            serialized.FindProperty("wallMask").intValue = LayerMask.GetMask("Wall");
            serialized.ApplyModifiedPropertiesWithoutUndo();

            EditorSceneManager.SaveScene(scene, ScenePath);
            Debug.Log($"[BalanceLab] Scene saved: {ScenePath}. Press Play.");
        }

        [MenuItem("StealthCastle/3D/Balance Lab/Open and Play")]
        public static void OpenAndPlay()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath) == null) CreateScene();
            else EditorSceneManager.OpenScene(ScenePath);
            EditorApplication.isPlaying = true;
        }

        private static List<GameObject> FindPiecePrefabs()
        {
            var list = new List<GameObject>();
            foreach (var guid in AssetDatabase.FindAssets("t:Prefab"))
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
                if (prefab != null && prefab.GetComponent<LevelPiece3D>() != null) list.Add(prefab);
            }
            list.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
            return list;
        }
    }
}
