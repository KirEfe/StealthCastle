using System.Collections.Generic;
using StealthCastle.Isometric3D.Core;
using StealthCastle.Isometric3D.Testing;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.SceneManagement;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Сцена визуальной лаборатории (V2). Камера, направленный свет и окружающий свет копируются из
    /// Isometric3D_Game — персонажей оцениваем ровно в игровых условиях, а не на сером фоне
    /// </summary>
    public static class VisualLabSceneBuilder
    {
        public const string ScenePath = "Assets/Scenes/Isometric3D_Visual.unity";
        private const string GameScenePath = "Assets/Scenes/Isometric3D_Game.unity";
        private const string UalFolder = "Assets/ThirdParty/Quaternius/UniversalAnimationLibrary";

        [MenuItem("StealthCastle/3D/Visual Lab/Create Visual Lab Scene")]
        public static void CreateFromMenu()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            Debug.Log("[VisualLab] " + CreateScene());
        }

        [MenuItem("StealthCastle/3D/Visual Lab/Open and Play")]
        public static void OpenAndPlay()
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            if (AssetDatabase.LoadAssetAtPath<SceneAsset>(ScenePath) == null) CreateScene();
            else EditorSceneManager.OpenScene(ScenePath);
            EditorApplication.isPlaying = true;
        }

        public static string CreateScene()
        {
            var game = EditorSceneManager.OpenScene(GameScenePath, OpenSceneMode.Single);
            var camera = Camera.main != null ? Camera.main.gameObject : null;
            Light sun = null;
            foreach (var light in Object.FindObjectsByType<Light>(FindObjectsSortMode.None))
                if (light.type == LightType.Directional) { sun = light; break; }
            if (camera == null || sun == null) return "В Isometric3D_Game нет камеры или направленного света";

            // Окружающий свет — свойство сцены: запоминаем и повторяем в новой
            var ambientMode = RenderSettings.ambientMode;
            var ambientLight = RenderSettings.ambientLight;
            var ambientSky = RenderSettings.ambientSkyColor;
            var ambientEquator = RenderSettings.ambientEquatorColor;
            var ambientGround = RenderSettings.ambientGroundColor;
            var ambientIntensity = RenderSettings.ambientIntensity;
            var skybox = RenderSettings.skybox;

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Additive);
            var cameraCopy = Object.Instantiate(camera);
            cameraCopy.name = "Main Camera";
            cameraCopy.tag = "MainCamera";
            SceneManager.MoveGameObjectToScene(cameraCopy, scene);
            var sunCopy = Object.Instantiate(sun.gameObject);
            sunCopy.name = sun.name;
            SceneManager.MoveGameObjectToScene(sunCopy, scene);
            EditorSceneManager.CloseScene(game, true);
            SceneManager.SetActiveScene(scene);

            RenderSettings.ambientMode = ambientMode;
            RenderSettings.ambientLight = ambientLight;
            RenderSettings.ambientSkyColor = ambientSky;
            RenderSettings.ambientEquatorColor = ambientEquator;
            RenderSettings.ambientGroundColor = ambientGround;
            RenderSettings.ambientIntensity = ambientIntensity;
            RenderSettings.skybox = skybox;

            var clips = new List<AnimationClip>();
            foreach (var fbx in new[] { $"{UalFolder}/UAL1_Standard.fbx", $"{UalFolder}/UAL2_Standard.fbx" })
                foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(fbx))
                    if (asset is AnimationClip clip && !clip.name.StartsWith("__preview") && clip.name != "A_TPose") clips.Add(clip);
            clips.Sort((a, b) => string.CompareOrdinal(a.name, b.name));

            var pieces = new List<GameObject>();
            foreach (var guid in AssetDatabase.FindAssets("t:Prefab"))
            {
                var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(AssetDatabase.GUIDToAssetPath(guid));
                if (prefab != null && prefab.GetComponent<LevelPiece3D>() != null) pieces.Add(prefab);
            }
            // Сначала обычные куски с тёмным каменным полом — там персонажи и теряются
            pieces.Sort((a, b) => string.CompareOrdinal(a.name, b.name));
            int start = pieces.FindIndex(p => p.name.StartsWith("P06"));
            if (start > 0) { var first = pieces[start]; pieces.RemoveAt(start); pieces.Insert(0, first); }

            var lab = new GameObject("VisualLab").AddComponent<VisualLab3D>();
            lab.Configure(
                AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Isometric3D/Characters/HeroineModel.prefab"),
                AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Isometric3D/Characters/GuardModel.prefab"),
                MaterialAsset("Assets/Art/Characters/LabLit.mat", "Universal Render Pipeline/Lit"),
                MaterialAsset("Assets/Art/Characters/Outline.mat", "StealthCastle/Outline3D"),
                clips, pieces, cameraCopy.GetComponent<CameraSystem3D>());

            EditorSceneManager.SaveScene(scene, ScenePath);
            return $"{ScenePath}: clips {clips.Count}, pieces {pieces.Count}, camera system {(cameraCopy.GetComponent<CameraSystem3D>() != null)}";
        }

        private static Material MaterialAsset(string path, string shader)
        {
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material != null) return material;
            material = new Material(Shader.Find(shader));
            AssetDatabase.CreateAsset(material, path);
            return material;
        }
    }
}
