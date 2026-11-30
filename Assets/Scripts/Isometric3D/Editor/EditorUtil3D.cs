using System;
using UnityEditor;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Общие мелочи редакторных инструментов канона (Home, Z1_v2test): пути канонических сцен, слои по имени, папки,
    /// материал-хелпер, сцена в Build Settings. Вынесены из легаси-файлов (PieceAuthoring3D, LevelPieces3DBuilder,
    /// LevelKit3D, HomeLayout3D, GeneratedProps3D, WalkabilityGrid3D), чтобы их можно было удалить.
    /// </summary>
    public static class EditorUtil3D
    {
        // --- Канон ------------------------------------------------------------------------------

        public const string HomeScenePath = "Assets/Scenes/Isometric3D_Home.unity";
        /// <summary>Зона 1 «Опушка» (тест v2): правится ТОЛЬКО руками, сборщиком не пересобирается</summary>
        public const string ZoneScenePath = "Assets/Scenes/Isometric3D_Z1_v2test.unity";
        public const string ZoneSceneName = "Isometric3D_Z1_v2test";
        /// <summary>Раскладка v2test (тропы, рельеф, места) — та же, что у zone_plan.py и moroki_plan.py</summary>
        public const string ZoneLayoutFile = "Tools/LevelDesign/zones/z1_opushka_v2test.json";

        /// <summary>Папка префабов мебели и природы (бывш. GeneratedProps3D.PrefabFolder)</summary>
        public const string PropsFolder = "Assets/Prefabs/Isometric3D/Props";
        /// <summary>Материалы, которые создаёт Lit (на них ссылаются Home и v2test — папку не удалять)</summary>
        public const string MaterialsFolder = "Assets/Prefabs/Isometric3D/Materials";

        private const string PipelinePath = "Assets/Settings/UniversalRP.asset";
        private const string RendererPath = "Assets/Settings/UniversalRenderer3D.asset";

        // --- Слои (бывш. LevelKit3D.wallLayer / groundLayer) ------------------------------------

        public const string WallLayerName = "Wall";
        public const string GroundLayerName = "Ground";

        public static int WallLayer => LayerOrDefault(WallLayerName);
        public static int GroundLayer => LayerOrDefault(GroundLayerName);

        /// <summary>Номер слоя по имени; нет такого слоя — Default (0)</summary>
        public static int LayerOrDefault(string layerName)
        {
            int layer = LayerMask.NameToLayer(layerName);
            if (layer >= 0) return layer;
            Debug.LogWarning($"[EditorUtil3D] Layer '{layerName}' not found, using Default");
            return 0;
        }

        /// <summary>Препятствия для проверочной сетки путей: всё, кроме героини, существ и служебных слоёв (бывш. WalkabilityGrid3D)</summary>
        public static LayerMask ObstacleMask()
        {
            int mask = ~0;
            foreach (var name in new[] { "Player", "DisguisedPlayer", "Enemy", "Ignore Raycast", "UI" })
            {
                int layer = LayerMask.NameToLayer(name);
                if (layer >= 0) mask &= ~(1 << layer);
            }
            return mask;
        }

        // --- Сцены ------------------------------------------------------------------------------

        public static string ActiveScenePath => UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;

        /// <summary>Открыта ли нужная сцена; иначе — сообщение в консоль (команда ничего не делает)</summary>
        public static bool RequireActiveScene(string scenePath, string tag)
        {
            if (ActiveScenePath == scenePath) return true;
            Debug.LogWarning($"[{tag}] Works only on {scenePath} (active: {ActiveScenePath}) — skipped");
            return false;
        }

        public static bool IsCanonScene(string scenePath) => scenePath == HomeScenePath || scenePath == ZoneScenePath;

        /// <summary>Папка данных сцены рядом с ней: Assets/Scenes/&lt;имя&gt; (Terrain, NavMesh)</summary>
        public static string SceneDataFolder(string scenePath) =>
            scenePath.EndsWith(".unity") ? scenePath.Substring(0, scenePath.Length - ".unity".Length) : scenePath;

        public static void AddSceneToBuildSettings(string path)
        {
            var scenes = EditorBuildSettings.scenes;
            foreach (var s in scenes)
                if (s.path == path) return;
            var updated = new EditorBuildSettingsScene[scenes.Length + 1];
            scenes.CopyTo(updated, 0);
            updated[scenes.Length] = new EditorBuildSettingsScene(path, true);
            EditorBuildSettings.scenes = updated;
        }

        // --- Ассеты -----------------------------------------------------------------------------

        public static void EnsureFolder(string path)
        {
            if (AssetDatabase.IsValidFolder(path)) return;
            var parent = System.IO.Path.GetDirectoryName(path).Replace('\\', '/');
            EnsureFolder(parent);
            AssetDatabase.CreateFolder(parent, System.IO.Path.GetFileName(path));
        }

        /// <summary>Материал по имени из MaterialsFolder; цвет задаётся только новому — правки в проекте не затираются</summary>
        public static Material Lit(string name, Color color)
        {
            var path = $"{MaterialsFolder}/{name}.mat";
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material != null) return material;
            EnsureFolder(MaterialsFolder);
            material = new Material(OccluderMaterials3D.ShaderFor(name)) { color = color };
            AssetDatabase.CreateAsset(material, path);
            return material;
        }

        /// <summary>Индекс UniversalRenderer3D в URP-ассете; нет — −1 (камера остаётся на рендерере по умолчанию)</summary>
        public static int FindUniversalRendererIndex()
        {
            var pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(PipelinePath);
            var rendererData = AssetDatabase.LoadAssetAtPath<ScriptableRendererData>(RendererPath);
            if (pipeline == null || rendererData == null) return -1;
            var list = new SerializedObject(pipeline).FindProperty("m_RendererDataList");
            for (int i = 0; i < list.arraySize; i++)
                if (list.GetArrayElementAtIndex(i).objectReferenceValue == rendererData) return i;
            return -1;
        }

        /// <summary>Записать сериализованное поле; нет поля — предупреждение, а не исключение</summary>
        public static void SetField(UnityEngine.Object target, string field, Action<SerializedProperty> assign)
        {
            var so = new SerializedObject(target);
            var property = so.FindProperty(field);
            if (property == null) { Debug.LogWarning($"[EditorUtil3D] {target.GetType().Name}.{field} not found"); return; }
            assign(property);
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        // --- Геометрия --------------------------------------------------------------------------

        public static float DistToSegment(Vector2 p, Vector2 a, Vector2 b)
        {
            var ab = b - a;
            float k = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(0.0001f, ab.sqrMagnitude));
            return (p - (a + ab * k)).magnitude;
        }
    }
}
