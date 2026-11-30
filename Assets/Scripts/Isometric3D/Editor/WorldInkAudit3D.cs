using System.Collections.Generic;
using System.Linq;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Проверка правила «контур — только в префабе» (PIPELINE_RULES.md) в сценах: что у копий префабов сделано
    /// в сцене, а не в ассете. Четыре вида:
    ///  A — «Outline (контур)», добавленный в сцене, а в префабе у того же объекта контур уже есть (дубль, второй контур);
    ///  B — «Outline (контур)», добавленный в сцене, а в префабе контура нет (без него объект останется без обводки —
    ///      сначала добавить контур в префаб);
    ///  C — переопределения на контуре из префаба (материал, сетка, тени…; кроме слоя) — откат к префабу;
    ///  D — контур вторым материалом на рендерере копии (переопределение материалов) — откат к префабу;
    ///  M — контур у копии модели FBX (кит Quaternius): префаба у неё нет, так что контур в сцене — допустимо
    ///      (чисто — сделать префаб-обёртку «модель + контур» и поставить её вместо модели; это правка сцены левел-дизайна).
    /// Audit — только список; Clean — правит открытую сцену (A, C, D; B — только с addMissingToPrefab), сохраняет
    /// </summary>
    public static class WorldInkAudit3D
    {
        public class Finding
        {
            public string kind, prefab, path;
            public Object target;
        }

        [MenuItem("StealthCastle/3D/World/Ink Outline: Audit Scene Duplicates (open scene)")]
        public static void AuditMenu() => Debug.Log(Report(SceneManager.GetActiveScene()));

        /// <summary>Отчёт по сцене: сколько каждого вида и по каким префабам</summary>
        public static string Report(Scene scene)
        {
            var list = Audit(scene);
            var sb = new StringBuilder();
            sb.Append($"[InkAudit] {scene.name}: A {list.Count(f => f.kind == "A")}, B {list.Count(f => f.kind == "B")}, C {list.Count(f => f.kind == "C")}, D {list.Count(f => f.kind == "D")}, M (FBX, ok) {list.Count(f => f.kind == "M")}");
            foreach (var g in list.GroupBy(f => f.kind + " " + f.prefab).OrderBy(g => g.Key))
                sb.Append($"\n  {g.Key} ×{g.Count()}  e.g. {g.First().path}");
            return sb.ToString();
        }

        /// <summary>Отчёт по сцене с диска (открыть рядом, проверить, закрыть без сохранения)</summary>
        public static string ReportPath(string path)
        {
            var open = SceneManager.GetSceneByPath(path);
            if (open.IsValid() && open.isLoaded) return Report(open);
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Additive);
            try { return Report(scene); }
            finally { EditorSceneManager.CloseScene(scene, true); }
        }

        public static List<Finding> Audit(Scene scene)
        {
            var result = new List<Finding>();
            var roots = new HashSet<GameObject>();
            foreach (var top in scene.GetRootGameObjects())
                foreach (var t in top.GetComponentsInChildren<Transform>(true))
                {
                    var r = PrefabUtility.GetOutermostPrefabInstanceRoot(t.gameObject);
                    if (r != null) roots.Add(r);
                }
            foreach (var root in roots)
            {
                string prefab = PrefabName(root);
                // Слой (m_Layer) у контура — от сборщика сцены вместе с объектом (срез стен, свет): это не правка вида, не трогаем
                var changed = new HashSet<Object>();
                foreach (var m in PrefabUtility.GetPropertyModifications(root))
                    if (m.target != null && m.propertyPath != "m_Layer") changed.Add(m.target);
                foreach (var added in PrefabUtility.GetAddedGameObjects(root))
                {
                    var go = added.instanceGameObject;
                    if (go == null || !go.name.StartsWith("Outline")) continue;
                    bool prefabHasOwn = PrefabHasOutline(go.transform.parent);
                    bool model = go.transform.parent != null && !WorldInk3D.IsEditablePrefabInstance(go.transform.parent.gameObject);
                    string kind = prefabHasOwn ? "A" : model ? "M" : "B";
                    result.Add(new Finding { kind = kind, prefab = prefab, path = PathOf(go.transform), target = go });
                }
                foreach (var ov in PrefabUtility.GetObjectOverrides(root))
                {
                    var obj = ov.instanceObject;
                    var go = obj as GameObject ?? (obj as Component)?.gameObject;
                    if (go == null || PrefabUtility.IsAddedGameObjectOverride(go)) continue;
                    if (InOutline(go.transform))
                    {
                        if (!changed.Contains(PrefabUtility.GetCorrespondingObjectFromSource(obj))) continue;
                        result.Add(new Finding { kind = "C", prefab = prefab, path = PathOf(go.transform) + " :" + obj.GetType().Name, target = obj });
                    }
                    else if (obj is Renderer rend && AddsOutlineMaterial(rend))
                        result.Add(new Finding { kind = "D", prefab = prefab, path = PathOf(go.transform), target = rend });
                }
            }
            return result;
        }

        /// <summary>
        /// Убрать найденное в сцене (сцена должна быть открыта и активна). addMissingToPrefab — для вида B сначала
        /// перенести контур в префаб (тот же материал), потом убрать из сцены. Сохраняет сцену
        /// </summary>
        public static string Clean(Scene scene, bool addMissingToPrefab)
        {
            var list = Audit(scene);
            int a = 0, b = 0, c = 0, d = 0, skipped = 0;
            foreach (var f in list)
            {
                if (f.target == null) continue;
                switch (f.kind)
                {
                    case "A":
                        Object.DestroyImmediate((GameObject)f.target); a++; break;
                    case "B":
                        if (!addMissingToPrefab) { skipped++; break; }
                        var go = (GameObject)f.target;
                        if (MoveOutlineToPrefab(go)) { Object.DestroyImmediate(go); b++; }
                        else skipped++;
                        break;
                    case "C":
                        PrefabUtility.RevertObjectOverride(f.target, InteractionMode.AutomatedAction); c++; break;
                    case "D":
                        var so = new SerializedObject(f.target);
                        var prop = so.FindProperty("m_Materials");
                        PrefabUtility.RevertPropertyOverride(prop, InteractionMode.AutomatedAction); d++; break;
                }
            }
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            return $"[InkClean] {scene.name}: removed dup A {a}, moved B {b}, reverted C {c}, D {d}, skipped {skipped}";
        }

        /// <summary>Контур копии добавить в ассет её префаба (рядом с тем же объектом), если там его нет</summary>
        private static bool MoveOutlineToPrefab(GameObject sceneOutline)
        {
            var parent = sceneOutline.transform.parent;
            var parentRenderer = parent != null ? parent.GetComponent<MeshRenderer>() : null;
            var source = parentRenderer != null ? PrefabUtility.GetCorrespondingObjectFromOriginalSource(parentRenderer) : null;
            var mr = sceneOutline.GetComponent<MeshRenderer>();
            var mf = sceneOutline.GetComponent<MeshFilter>();
            if (source == null || mr == null || mf == null) return false;
            string path = AssetDatabase.GetAssetPath(source);
            var contents = PrefabUtility.LoadPrefabContents(path);
            try
            {
                var target = FindByPath(contents.transform, RelativePath(source.transform));
                if (target == null) return false;
                if (target.Find(WorldInk3D.OutlineChild) == null && !WorldInk3D.HasOwnOutline(target.GetComponent<Renderer>()))
                {
                    WorldInk3D.MakeChild(target.GetComponent<Renderer>(), mf.sharedMesh, mr.sharedMaterial);
                    PrefabUtility.SaveAsPrefabAsset(contents, path);
                }
                return true;
            }
            finally { PrefabUtility.UnloadPrefabContents(contents); }
        }

        private static bool PrefabHasOutline(Transform parent)
        {
            if (parent == null) return false;
            foreach (Transform c in parent)
                if (c.name.StartsWith("Outline") && !PrefabUtility.IsAddedGameObjectOverride(c.gameObject)) return true;
            // Контур соседом (конвейер мебели: «Outline (контур)» рядом с рендерером)
            var up = parent.parent;
            if (up != null)
                foreach (Transform c in up)
                    if (c != parent && c.name.StartsWith("Outline") && !PrefabUtility.IsAddedGameObjectOverride(c.gameObject)) return true;
            return false;
        }

        private static bool InOutline(Transform t)
        {
            for (; t != null; t = t.parent) if (t.name.StartsWith("Outline")) return true;
            return false;
        }


        private static bool AddsOutlineMaterial(Renderer r)
        {
            var src = PrefabUtility.GetCorrespondingObjectFromSource(r);
            if (src == null) return false;
            bool Has(Material[] ms) => ms.Any(m => m != null && m.shader != null && m.shader.name.Contains("Outline"));
            return Has(r.sharedMaterials) && !Has(src.sharedMaterials);
        }

        private static string PrefabName(GameObject root)
        {
            var src = PrefabUtility.GetCorrespondingObjectFromOriginalSource(root);
            return src != null ? src.name : root.name;
        }

        private static string PathOf(Transform t)
        {
            var parts = new List<string>();
            for (; t != null; t = t.parent) parts.Add(t.name);
            parts.Reverse();
            return string.Join("/", parts);
        }

        private static string RelativePath(Transform t)
        {
            var parts = new List<string>();
            for (; t.parent != null; t = t.parent) parts.Add(t.name);
            parts.Reverse();
            return string.Join("/", parts);
        }

        private static Transform FindByPath(Transform root, string rel) => string.IsNullOrEmpty(rel) ? root : root.Find(rel);
    }
}
