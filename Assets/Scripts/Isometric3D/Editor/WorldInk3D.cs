using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Чернильный контур мира (решение автора 2026-11-26: «весь мир» — как у дома в пне и на артах).
    /// Тот же приём, что у персонажей и дома: шейдер StealthCastle/Outline3D («вывернутая оболочка»), материал
    /// M_outline_ink (цвет и толщина — в инспекторе). Дочерним объектом «Outline (контур)» с той же сеткой и без тени (не вторым материалом — так пропадала тень).
    /// Природа — в префабах (Props/*): деревья, кусты, камни, брёвна во всех сценах. Блокинг сцен (места, приметы, ресурсы) — проходом по сцене.
    /// ПРАВИЛО (PIPELINE_RULES.md): контур живёт ТОЛЬКО в ассете префаба. Проход по сцене не трогает копии префабов —
    /// ни контуров, ни материалов: правка в сцене дала бы переопределение и второй контур (так было у забора).
    /// Нужен контур у копии — добавить его в префаб (InkPrefabs), он появится у всех копий.
    /// Контур режется у героини вместе с объектом (OccluderCut в шейдере). Без контура: стекло, свечение (Unlit), вода, туман,
    /// метки, крошечное (меньше 0,5 м — контур съел бы его), трава-детали террейна
    /// </summary>
    public static class WorldInk3D
    {
        private const string PropsFolder = "Assets/Prefabs/Isometric3D/Props";

        [MenuItem("StealthCastle/3D/World/Ink Outline: Nature Prefabs + Open Scene")]
        public static void Menu()
        {
            // T7b: проход по сцене меняет и сохраняет открытую сцену (в т. ч. канон Home / Z1_v2test) — только с согласия
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (!EditorUtility.DisplayDialog("Контур: префабы + открытая сцена",
                    $"Контур будет добавлен в префабы Props и ко всем объектам сцены «{scene.name}», которые не из префаба; сцена будет сохранена.",
                    "Добавить", "Отмена"))
                return;
            Debug.Log(InkPrefabs() + "; " + InkOpenScene());
        }

        /// <summary>Префабы природы и пропсов: контур дочерним объектом</summary>
        public static string InkPrefabs()
        {
            var ink = NatureInk();
            int n = 0;
            foreach (var guid in AssetDatabase.FindAssets("t:Prefab", new[] { PropsFolder }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                var root = PrefabUtility.LoadPrefabContents(path);
                bool changed = false;
                foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
                    changed |= Add(r, ink);
                if (changed) { PrefabUtility.SaveAsPrefabAsset(root, path); n++; }
                PrefabUtility.UnloadPrefabContents(root);
            }
            return $"[Ink] prefabs {n}";
        }

        /// <summary>Открытая сцена: всё, что не из префаба (блокинг мест, приметы, ресурсы, мосты). Сохраняет сцену</summary>
        public static string InkOpenScene()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            int n = 0;
            foreach (var go in scene.GetRootGameObjects()) n += InkScene(go.transform);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            return $"[Ink] {scene.name}: renderers {n}";
        }

        public static int InkScene(Transform root)
        {
            var ink = HomeStump3D.InkMaterial();
            int n = 0;
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                // Копии префабов — только через ассет префаба (правило PIPELINE_RULES.md); здесь — объекты сцены без префаба
                // и модели FBX (у них нет редактируемого префаба: контур — дочерним объектом копии)
                if (IsEditablePrefabInstance(r)) continue;
                string name = r.gameObject.name;
                if (name.StartsWith("River_") || name.StartsWith("FogWall") || name.StartsWith("Outline") || !r.enabled) continue;
                if (r.bounds.size.magnitude < 0.5f) continue;                           // Ленты, искры — контур их съел бы
                if (Add(r, ink)) n++;
            }
            return n;
        }

        /// <summary>
        /// Контур природы — свой материал (толщина в метрах мира, шейдер компенсирует масштаб объекта): тоньше дома —
        /// у близких крон 0,06 выходило жирно. Цвет — как у дома; оба правятся в инспекторе
        /// </summary>
        public static Material NatureInk()
        {
            const string path = "Assets/Art/Generated/Materials/M_outline_ink_nature.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(HomeStump3D.InkMaterial());
            m.SetFloat("_Width", 0.05f);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        /// <summary>
        /// Контур — дочерним объектом «Outline (контур)» с той же сеткой и без тени, как у дома в пне.
        /// Раньше контур вешался вторым материалом на сам рендерер — такой объект НЕ отбрасывал тень
        /// (Unity берёт тень у последнего материала, а у Outline3D прохода тени нет; проверено 2026-11-27)
        /// </summary>
        public const string OutlineChild = "Outline (контур)";

        /// <summary>Часть копии обычного префаба (или варианта): её вид меняется только в ассете префаба. Модель FBX — нет</summary>
        public static bool IsEditablePrefabInstance(Object o) =>
            PrefabUtility.IsPartOfPrefabInstance(o) && (PrefabUtility.IsPartOfRegularPrefab(o) || PrefabUtility.IsPartOfVariantPrefab(o));

        /// <summary>У объекта уже свой контур (новые префабы конвейера мебели: соседний «Outline (контур)») — второй не нужен</summary>
        public static bool HasOwnOutline(Renderer r)
        {
            var parent = r.transform.parent;
            if (parent == null) return false;
            foreach (Transform c in parent) if (c != r.transform && c.name.StartsWith("Outline")) return true;
            return false;
        }

        private static bool Add(MeshRenderer r, Material ink)
        {
            if (HasOwnOutline(r)) return false;
            if (r.gameObject.name == OutlineChild) return false;
            if (Migrate(r)) return true;
            var ms = r.sharedMaterials;
            if (ms.Length != 1 || ms[0] == null || ms[0] == ink) return false;
            var mf = r.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null || mf.sharedMesh.subMeshCount != 1) return false;
            string shader = ms[0].shader != null ? ms[0].shader.name : "";
            string mat = ms[0].name;
            if (shader.Contains("Unlit") || shader.Contains("Outline") || shader.Contains("Fog") || shader.Contains("Grass")) return false;
            if (mat.Contains("Glass") || mat.Contains("GhostPlace") || mat.Contains("Prologue") || mat.Contains("Water") || mat.Contains("Fire") || mat.Contains("Hole")) return false;
            var child = r.transform.Find(OutlineChild);
            if (child != null)
            {
                // Смена материала контура (дом → природа); контур мебели (свои толщины) не трогаем
                var cr = child.GetComponent<MeshRenderer>();
                if (cr == null || cr.sharedMaterial == ink || (cr.sharedMaterial != null && cr.sharedMaterial.name.StartsWith(FurnitureProps3D.InkPrefix))) return false;
                cr.sharedMaterial = ink;
                EditorUtility.SetDirty(cr);
                return true;
            }
            MakeChild(r, mf.sharedMesh, ink);
            return true;
        }

        /// <summary>Рендерер с контуром вторым материалом → один материал + дочерний контур с тем же материалом (вид не меняется)</summary>
        public static bool Migrate(MeshRenderer r)
        {
            var ms = r.sharedMaterials;
            if (ms.Length != 2 || ms[0] == null || ms[1] == null || ms[1].shader == null || !ms[1].shader.name.Contains("Outline")) return false;
            var mf = r.GetComponent<MeshFilter>();
            if (mf == null || mf.sharedMesh == null) return false;
            r.sharedMaterials = new[] { ms[0] };
            EditorUtility.SetDirty(r);
            var child = r.transform.Find(OutlineChild);
            if (child == null) MakeChild(r, mf.sharedMesh, ms[1]);
            return true;
        }

        public static MeshRenderer MakeChild(Renderer r, Mesh mesh, Material ink)
        {
            var go = new GameObject(OutlineChild) { layer = r.gameObject.layer };
            go.transform.SetParent(r.transform, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            var cr = go.AddComponent<MeshRenderer>();
            cr.sharedMaterial = ink;
            cr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            cr.receiveShadows = false;
            cr.renderingLayerMask = r.renderingLayerMask;
            return cr;
        }

        /// <summary>
        /// Перенос контура «вторым материалом» в дочерние объекты: префабы Assets/Prefabs и ОТКРЫТАЯ сцена (другие сцены не
        /// открываются — T7: раньше проход открывал и сохранял все сцены, включая канон). Только перенос — новых контуров
        /// не добавляет. Сцену не сохраняет: она помечается изменённой, сохраняет автор
        /// </summary>
        [MenuItem("StealthCastle/3D/World/Ink Outline: Migrate to Child Objects (shadows)")]
        public static void MigrateMenu()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            if (!EditorUtility.DisplayDialog("Перенос контура в дочерние объекты",
                    $"Будут изменены префабы в Assets/Prefabs и объекты открытой сцены «{scene.name}» (не из префаба).\n" +
                    "Другие сцены не открываются. Открытая сцена не сохраняется — проверьте и сохраните сами.",
                    "Перенести", "Отмена"))
                return;
            Debug.Log("[Ink] " + MigratePrefabs() + ", " + MigrateOpenScene());
        }

        /// <summary>Только ассеты префабов (без сцен) — безопасно для batch</summary>
        public static string MigratePrefabs()
        {
            int pf = 0;
            foreach (var guid in AssetDatabase.FindAssets("t:Prefab", new[] { "Assets/Prefabs" }))
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                var root = PrefabUtility.LoadPrefabContents(path);
                bool changed = false;
                foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true)) changed |= Migrate(r);
                if (changed) { PrefabUtility.SaveAsPrefabAsset(root, path); pf++; }
                PrefabUtility.UnloadPrefabContents(root);
            }
            return $"prefabs {pf}";
        }

        /// <summary>Открытая сцена: помечается изменённой, не сохраняется</summary>
        public static string MigrateOpenScene()
        {
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            int n = 0;
            foreach (var go in scene.GetRootGameObjects())
                foreach (var r in go.GetComponentsInChildren<MeshRenderer>(true))
                    if (!IsEditablePrefabInstance(r) && Migrate(r)) n++; // Копии префабов меняет их ассет
            if (n > 0) EditorSceneManager.MarkSceneDirty(scene);
            return $"{scene.name} {n} (not saved)";
        }
    }
}
