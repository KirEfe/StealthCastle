using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Ставит крышку люка в погреб (CellarHatch3D) над проёмом HomeStump3D.HatchLocal: петли — на северной кромке
    /// (крышка откидывается от стремянки, которая с юга), модель — Props/CellarHatch.prefab (начало координат — линия петель).
    /// Уже стоящий люк не трогается (правки автора в сцене сохраняются); переставить — удалить объект и применить снова
    /// </summary>
    public static class CellarHatchInstall3D
    {
        public const string Name = "Люк погреба (CellarHatch3D)";
        private const string PrefabPath = "Assets/Prefabs/Isometric3D/Props/CellarHatch.prefab";

        [MenuItem("StealthCastle/3D/Home/Install Cellar Hatch (open scene)")]
        public static void Menu()
        {
            // T9: дом-пень есть и в Z1_v2test — там люк ставится руками, команда работает только в сцене дома
            if (!EditorUtil3D.RequireActiveScene(EditorUtil3D.HomeScenePath, "CellarHatch")) return;
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            foreach (var go in scene.GetRootGameObjects())
            {
                var house = Find(go.transform, "House (пень)");
                if (house == null) continue;
                Debug.Log("[CellarHatch] " + Install(house.parent));
                EditorSceneManager.MarkSceneDirty(scene);
                EditorSceneManager.SaveScene(scene);
                return;
            }
            Debug.LogWarning("[CellarHatch] в открытой сцене нет «House (пень)»");
        }

        public static string Install(Transform root)
        {
            var floor = Find(root, "Room: Комната (круг)")?.parent;
            if (floor == null) return "нет комнаты";
            string fit = Fit(root);
            if (floor.Find(Name) != null) return fit + "; люк уже стоит — не трогаю";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(PrefabPath);
            if (prefab == null) return "нет префаба " + PrefabPath;

            var hc = HomeStump3D.StumpCenter + HomeStump3D.HatchLocal.center;
            float half = HomeStump3D.HatchLocal.height * 0.5f;
            var hinge = new GameObject(Name);
            hinge.transform.SetParent(floor, false);
            hinge.transform.localPosition = new Vector3(hc.x, HomeStump3D.FloorY, hc.y + half);
            var lid = (GameObject)PrefabUtility.InstantiatePrefab(prefab, hinge.transform);
            lid.name = "Крышка";
            lid.transform.localPosition = Vector3.zero;
            int ground = LayerMask.NameToLayer("Ground");
            if (ground >= 0) foreach (var t in lid.GetComponentsInChildren<Transform>(true)) if (t.GetComponent<Collider>() != null) t.gameObject.layer = ground;

            // Верхний конец спуска в погреб (на полу комнаты) — работает только при открытой крышке
            Ladder3D top = null;
            var group = Find(root, "Стремянка в погреб");
            if (group != null)
            {
                var low = group.Find("Низ");
                if (low != null) top = low.GetComponent<Ladder3D>();
            }
            var hatch = hinge.AddComponent<CellarHatch3D>();
            hatch.Configure(lid.transform, top != null ? new[] { top } : new Ladder3D[0], 1.5f);   // от середины крышки
            return top != null ? "люк поставлен, спуск привязан" : "люк поставлен (стремянка не найдена)";
        }

        /// <summary>
        /// Проём под крышку: пол комнаты пересобирается с вырезом точно по HatchLocal (крышка 1,2 × 1,2 ложится без щелей),
        /// старая рамка люка прячется (вид; коллайдера у неё не было)
        /// </summary>
        public static string Fit(Transform root)
        {
            string r = "";
            var floorGo = Find(root, "Floor (пол комнаты)");
            if (floorGo != null && floorGo.TryGetComponent<MeshFilter>(out var mf))
            {
                var mesh = HomeStump3D.FloorMesh();
                mf.sharedMesh = mesh;
                if (floorGo.TryGetComponent<MeshCollider>(out var mc)) mc.sharedMesh = mesh;
                r = "пол: проём по крышке";
            }
            int hidden = 0;
            var frames = new System.Collections.Generic.List<Transform>();
            Collect(root, "Рамка люка", frames);
            foreach (var f in frames)
                foreach (var rr in f.GetComponentsInChildren<Renderer>(true)) { rr.enabled = false; hidden++; }
            return r + $", рамка спрятана ({hidden})";
        }

        private static void Collect(Transform t, string name, System.Collections.Generic.List<Transform> found)
        {
            if (t.name == name) found.Add(t);
            foreach (Transform c in t) Collect(c, name, found);
        }

        private static Transform Find(Transform t, string name)
        {
            if (t.name == name) return t;
            foreach (Transform c in t)
            {
                var f = Find(c, name);
                if (f != null) return f;
            }
            return null;
        }
    }
}
