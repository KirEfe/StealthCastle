using System.Collections.Generic;
using System.IO;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Запуск тестового забега: сохраняет цепочку, открывает сцену забега и входит в Play mode.
    /// После выхода из Play mode снимает флаг и возвращает туда, откуда запускали (сцена, открытый префаб куска).
    /// Цепочку генератор берёт из TestRun3D
    /// </summary>
    [InitializeOnLoad]
    public static class TestRun3DLauncher
    {
        private const string GameScene = "Assets/Scenes/Isometric3D_Game.unity";
        private const string ReturnSceneKey = "StealthCastle.TestRun.ReturnScene";
        private const string ReturnPrefabKey = "StealthCastle.TestRun.ReturnPrefab";

        static TestRun3DLauncher()
        {
            EditorApplication.playModeStateChanged += OnPlayModeChanged;
            // Возврат ждёт в EditorPrefs и делается из update: delayCall теряется, если после выхода из Play mode
            // перезагружается домен, а статический конструктор переживает перезагрузку
            EditorApplication.update += ReturnWhenIdle;
        }

        public static void Play(IList<PieceData3D> chain)
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                EditorUtility.DisplayDialog("Тестовый забег", "Сначала выйди из Play mode.", "OK");
                return;
            }
            var pieces = new List<PieceData3D>();
            foreach (var data in chain) if (data != null && data.Prefab != null) pieces.Add(data);
            if (pieces.Count == 0)
            {
                EditorUtility.DisplayDialog("Тестовый забег", "Цепочка пуста или у кусков нет префабов (нажми «Обновить PieceData»).", "OK");
                return;
            }

            // Из Prefab Mode — в основную сцену: префаб сохраняется (или Unity спросит), генератор возьмёт свежую версию
            var stage = UnityEditor.SceneManagement.PrefabStageUtility.GetCurrentPrefabStage();
            string returnPrefab = stage != null ? stage.assetPath : "";
            if (stage != null) StageUtility.GoToMainStage();
            if (UnityEditor.SceneManagement.PrefabStageUtility.GetCurrentPrefabStage() != null) return; // Отказался уходить из префаба
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;

            TestRun3D.SaveChain(pieces);
            EditorPrefs.SetBool(TestRun3D.ActiveKey, true);
            EditorPrefs.SetString(ReturnSceneKey, SceneManager.GetActiveScene().path);
            EditorPrefs.SetString(ReturnPrefabKey, returnPrefab);

            if (SceneManager.GetActiveScene().path != GameScene) EditorSceneManager.OpenScene(GameScene);
            EditorApplication.isPlaying = true;
        }

        private static void OnPlayModeChanged(PlayModeStateChange change)
        {
            if (change != PlayModeStateChange.EnteredEditMode) return;
            EditorPrefs.SetBool(TestRun3D.ActiveKey, false); // Обычный запуск снова собирает случайные уровни
        }

        /// <summary>После тестового забега — обратно в сцену и префаб, откуда запускали</summary>
        private static void ReturnWhenIdle()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode || EditorApplication.isCompiling) return;
            if (EditorPrefs.GetBool(TestRun3D.ActiveKey, false)) return; // Забег ещё не начался или не закончился
            if (!EditorPrefs.HasKey(ReturnSceneKey) && !EditorPrefs.HasKey(ReturnPrefabKey)) return;

            string scene = EditorPrefs.GetString(ReturnSceneKey, "");
            string prefab = EditorPrefs.GetString(ReturnPrefabKey, "");
            EditorPrefs.DeleteKey(ReturnSceneKey);
            EditorPrefs.DeleteKey(ReturnPrefabKey);

            if (!string.IsNullOrEmpty(scene) && scene != SceneManager.GetActiveScene().path && File.Exists(scene))
                EditorSceneManager.OpenScene(scene);
            if (!string.IsNullOrEmpty(prefab) && File.Exists(prefab))
                UnityEditor.SceneManagement.PrefabStageUtility.OpenPrefab(prefab);
        }

        /// <summary>Блок «Тестовый забег» для инспектора генератора: цепочка кусков по порядку и запуск</summary>
        public static void DrawChainEditor()
        {
            EditorGUILayout.LabelField("Тестовый забег: старт → куски по порядку → выход", EditorStyles.boldLabel);
            var chain = TestRun3D.LoadChain();
            bool changed = false;
            for (int i = 0; i < chain.Count; i++)
            {
                using (new EditorGUILayout.HorizontalScope())
                {
                    var next = (PieceData3D)EditorGUILayout.ObjectField($"{i + 1}", chain[i], typeof(PieceData3D), false);
                    if (next != chain[i] && next != null) { chain[i] = next; changed = true; }
                    if (GUILayout.Button("×", GUILayout.Width(22f))) { chain.RemoveAt(i); changed = true; break; }
                }
            }
            var add = (PieceData3D)EditorGUILayout.ObjectField("Добавить кусок", null, typeof(PieceData3D), false);
            if (add != null) { chain.Add(add); changed = true; }
            if (changed) TestRun3D.SaveChain(chain);

            using (new EditorGUILayout.HorizontalScope())
            {
                using (new EditorGUI.DisabledScope(chain.Count == 0))
                {
                    if (GUILayout.Button("Играть цепочку")) Play(chain);
                }
                if (GUILayout.Button("Очистить")) TestRun3D.SaveChain(new PieceData3D[0]);
            }
            EditorGUILayout.HelpBox("Флаг тестового забега снимается при выходе из Play mode: обычный запуск собирает случайные уровни.", MessageType.None);
        }
    }
}
