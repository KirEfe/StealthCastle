using System;
using System.Collections.Generic;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Мебель дома в пне по концепту (Concepts/House/stump_int_round_v2.jpg): готовые префабы на местах блокинга HomeStump3D.
    /// Расстановка — данные в ассете HomeDressing.asset (правится в инспекторе: предмет, угол на круге комнаты, отступ, поворот,
    /// какую коробку блокинга спрятать). Коробки блокинга остаются с коллайдерами и компонентами (Bed3D, Chest3D) — прячется только их вид;
    /// у мебели на их месте коллайдер выключен (ходьбу и навмеш задаёт левел-дизайн).
    /// Применяется после постройки дома (HomeScene3DBuilder) и вручную — меню для открытой сцены дома.
    /// Правки автора не перетираются: при сохранении сцены положение каждого предмета (и удалённые/добавленные вручную)
    /// записывается в ассет, применение ставит только недостающее, а пересборка дома берёт места из ассета.
    /// </summary>
    public class HomeDressing3D : ScriptableObject
    {
        public enum Level { Floor, Polati, Cellar }
        public enum Place { Ring, Annex, Cellar }

        [Serializable]
        public class Item
        {
            public string note;
            public GameObject prefab;
            public Level level = Level.Floor;
            [Tooltip("Ring — угол/радиус от центра пня; Annex/Cellar — смещение от центра пристройки/погреба")]
            public Place place = Place.Ring;
            [Tooltip("Градусы: 0 — восток (пристройка), 90 — север (камин), 270 — юг (дверь)")]
            public float angle;
            public float radius;
            public Vector2 offset;
            [Tooltip("Над полом уровня (бра на стене)")]
            public float height;
            [Tooltip("Лицом к центру комнаты (иначе — поворот yaw)")]
            public bool faceCenter = true;
            public float yaw;
            [Tooltip("Если > 0 — смотреть на точку круга (lookAngle, lookRadius): кресло к огню")]
            public float lookRadius;
            public float lookAngle;
            public float scale = 1f;
            [Tooltip("Коробки блокинга, чей вид спрятать (имена внутри уровня)")]
            public string[] hide = new string[0];
            [Tooltip("Оставить коллайдер мебели (если на месте нет коробки блокинга)")]
            public bool keepCollider;

            [Header("Правки в сцене (записываются при сохранении сцены)")]
            [Tooltip("Предмет двигали в сцене: при пересборке дома он встанет сюда, а не по углу/радиусу")]
            public bool fromScene;
            public Vector3 scenePosition;
            public Vector3 sceneEuler;
            public Vector3 sceneScale = Vector3.one;
            [Tooltip("Предмет удалили в сцене — больше не ставить")]
            public bool removedInScene;
            [Tooltip("Был поставлен хотя бы раз (иначе отсутствие в сцене — не удаление, а новый пункт)")]
            public bool placedOnce;
            [Tooltip("Забыть правки сцены и поставить заново по углу/радиусу при следующем применении")]
            public bool resetOnApply;
        }

        [Tooltip("Записывать правки мебели в этот ассет при каждом сохранении сцены с домом")]
        public bool captureOnSave = true;

        public List<Item> items = new();

        private const string AssetPath = "Assets/Prefabs/Isometric3D/HomeDressing.asset";
        private const string Container = "Мебель (HomeDressing)";
        private const string PropsFolder = "Assets/Prefabs/Isometric3D/Props/";

        [MenuItem("StealthCastle/3D/Home/Dress Stump House (open scene)")]
        public static void Menu()
        {
            // T8: дом-пень есть и в Z1_v2test — мебель из ассета ставится только в сцене дома
            if (!EditorUtil3D.RequireActiveScene(EditorUtil3D.HomeScenePath, "HomeDressing")) return;
            var scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
            Transform house = null;
            foreach (var go in scene.GetRootGameObjects())
            {
                house = FindDeep(go.transform, "House (пень)");
                if (house != null) break;
            }
            if (house == null) { Debug.LogWarning("[HomeDressing] в открытой сцене нет «House (пень)»"); return; }
            Debug.Log("[HomeDressing] " + Apply(house.parent));
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
        }

        private const string KeyPrefix = "HD: ";
        private static string Key(Item it) => KeyPrefix + it.note;

        private static Dictionary<Level, Transform> Levels(Transform root) => new()
        {
            [Level.Floor] = FindDeep(root, "Room: Комната (круг)")?.parent,
            [Level.Polati] = FindDeep(root, "Room: Полати")?.parent,
            [Level.Cellar] = FindDeep(root, "Room: Погреб Калины")?.parent,
        };

        /// <summary>
        /// Расставить мебель в доме, построенном HomeStump3D.Build(root). НЕ разрушает сделанное в сцене:
        /// уже стоящие предметы (по имени «HD: описание») не двигаются; ставятся только недостающие —
        /// на место из сцены (fromScene), иначе по углу/радиусу. Удалённые в сцене не возвращаются.
        /// </summary>
        public static string Apply(Transform root)
        {
            var profile = Load();
            int placed = 0, kept = 0, hidden = 0;
            var levels = Levels(root);
            AdoptUnkeyed(profile, levels);
            foreach (var it in profile.items)
            {
                if (it.prefab == null || it.removedInScene || !levels.TryGetValue(it.level, out var g) || g == null) continue;
                var box = g.Find(Container);
                if (box == null) { box = new GameObject(Container).transform; box.SetParent(g, false); }
                var existing = box.Find(Key(it));
                if (existing != null && it.resetOnApply) { DestroyImmediate(existing.gameObject); existing = null; it.fromScene = false; }
                it.resetOnApply = false;
                if (existing != null && PrefabUtility.GetCorrespondingObjectFromSource(existing.gameObject) != it.prefab)
                {
                    // Предмет в списке сменили — новая модель на то же место (положение из сцены сохраняется)
                    var pos = existing.localPosition; var rot = existing.localRotation; var sc = existing.localScale;
                    DestroyImmediate(existing.gameObject);
                    var swap = Spawn(it, box);
                    swap.transform.localPosition = pos; swap.transform.localRotation = rot; swap.transform.localScale = sc;
                    placed++;
                }
                else if (existing != null) kept++;
                else
                {
                    var inst = Spawn(it, box);
                    if (it.fromScene)
                    {
                        inst.transform.localPosition = it.scenePosition;
                        inst.transform.localRotation = Quaternion.Euler(it.sceneEuler);
                        inst.transform.localScale = it.sceneScale;
                    }
                    else PlaceByAsset(it, inst.transform);
                    placed++;
                }
                it.placedOnce = true;
                foreach (var name in it.hide)
                {
                    // Все одноимённые коробки (перила полатей — десяток щитов «Перила»)
                    var found = new List<Transform>();
                    FindAll(g, name, found);
                    if (found.Count == 0) { Debug.LogWarning($"[HomeDressing] нет коробки «{name}» ({it.note})"); continue; }
                    foreach (var b in found)
                        foreach (var r in b.GetComponentsInChildren<Renderer>(true)) { r.enabled = false; hidden++; }
                }
            }
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            return $"поставлено {placed}, оставлено как в сцене {kept}, спрятано видов блокинга {hidden}";
        }

        private static GameObject Spawn(Item it, Transform box)
        {
            var inst = (GameObject)PrefabUtility.InstantiatePrefab(it.prefab, box);
            inst.name = Key(it);
            if (!it.keepCollider)
                foreach (var c in inst.GetComponentsInChildren<Collider>(true)) c.enabled = false;
            return inst;
        }

        /// <summary>Место по данным ассета: угол/радиус на круге или смещение в пристройке/погребе</summary>
        private static void PlaceByAsset(Item it, Transform t)
        {
            float y = it.level == Level.Floor ? HomeStump3D.FloorY
                : it.level == Level.Polati ? HomeStump3D.FloorY + HomeStump3D.PolatiH
                : HomeStump3D.FloorY - HomeStump3D.CellarDepth;
            Vector2 p = it.place switch
            {
                Place.Annex => HomeStump3D.StumpCenter + HomeStump3D.AnnexLocal.center + it.offset,
                Place.Cellar => HomeStump3D.StumpCenter + HomeStump3D.CellarLocal.center + it.offset,
                _ => HomeStump3D.P(it.angle, it.radius),
            };
            float yaw = it.yaw;
            if (it.lookRadius > 0f)
            {
                var d = HomeStump3D.P(it.lookAngle, it.lookRadius) - p;           // лицо (−Z модели) — к цели
                yaw = Mathf.Atan2(-d.x, -d.y) * Mathf.Rad2Deg;
            }
            else if (it.place == Place.Ring && it.faceCenter) yaw = 90f - it.angle + it.yaw;   // +Z модели — к стене, лицо — в комнату
            t.localPosition = new Vector3(p.x, y + it.height, p.y);
            t.localRotation = Quaternion.Euler(0f, yaw, 0f);
            t.localScale = Vector3.one * it.scale;
        }

        /// <summary>Предметы, поставленные до имён «HD: …» (по имени префаба) — опознать по модели и ближайшему месту</summary>
        private static void AdoptUnkeyed(HomeDressing3D profile, Dictionary<Level, Transform> levels)
        {
            foreach (var it in profile.items)
            {
                if (it.prefab == null || !levels.TryGetValue(it.level, out var g) || g == null) continue;
                var box = g.Find(Container);
                if (box == null || box.Find(Key(it)) != null) continue;
                var probe = new GameObject("probe").transform;
                probe.SetParent(box, false);
                PlaceByAsset(it, probe);
                Transform best = null;
                float bestD = 1.5f;
                foreach (Transform c in box)
                {
                    if (c == probe || c.name.StartsWith(KeyPrefix) || PrefabUtility.GetCorrespondingObjectFromSource(c.gameObject) != it.prefab) continue;
                    float d = (c.localPosition - probe.localPosition).magnitude;
                    if (d < bestD) { bestD = d; best = c; }
                }
                DestroyImmediate(probe.gameObject);
                if (best != null) { best.name = Key(it); it.placedOnce = true; }
            }
        }

        /// <summary>
        /// Записать правки мебели из сцены в ассет: положение/поворот/масштаб каждого предмета, удалённые, а также
        /// предметы, которые автор сам добавил в группу «Мебель (HomeDressing)», — так пересборка дома их не теряет
        /// </summary>
        public static string Capture(Transform root)
        {
            var profile = Load();
            var levels = Levels(root);
            int moved = 0, removed = 0, added = 0;
            foreach (var it in profile.items)
            {
                if (!levels.TryGetValue(it.level, out var g) || g == null) continue;
                var box = g.Find(Container);
                if (box == null) continue;
                var t = box.Find(Key(it));
                if (t == null)
                {
                    if (it.placedOnce && !it.removedInScene) { it.removedInScene = true; removed++; }
                    continue;
                }
                it.removedInScene = false;
                if (!it.fromScene || t.localPosition != it.scenePosition || t.localEulerAngles != it.sceneEuler || t.localScale != it.sceneScale) moved++;
                it.fromScene = true;
                it.scenePosition = t.localPosition;
                it.sceneEuler = t.localEulerAngles;
                it.sceneScale = t.localScale;
            }
            foreach (var kv in levels)
            {
                var box = kv.Value != null ? kv.Value.Find(Container) : null;
                if (box == null) continue;
                foreach (Transform c in box)
                {
                    if (c.name.StartsWith(KeyPrefix)) continue;
                    var src = PrefabUtility.GetCorrespondingObjectFromSource(c.gameObject);
                    if (src == null) continue;
                    var it = new Item
                    {
                        note = "Добавлено в сцене: " + c.name, prefab = src, level = kv.Key, keepCollider = true,
                        fromScene = true, placedOnce = true, scenePosition = c.localPosition, sceneEuler = c.localEulerAngles, sceneScale = c.localScale,
                    };
                    int n = 2;
                    while (profile.items.Exists(x => x.note == it.note)) it.note = "Добавлено в сцене: " + c.name + " " + n++;
                    c.name = Key(it);
                    profile.items.Add(it);
                    added++;
                }
            }
            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            return $"правки сцены записаны: изменено {moved}, удалено {removed}, добавлено вручную {added}";
        }

        private static bool capturing;

        /// <summary>Сохранение сцены с домом — правки мебели в ассет (если captureOnSave)</summary>
        [InitializeOnLoadMethod]
        private static void HookSave()
        {
            EditorSceneManager.sceneSaving += (scene, path) =>
            {
                if (Application.isPlaying || capturing) return;
                // T8: только сцена дома — сохранение v2test (там тоже дом-пень) не должно переписывать HomeDressing.asset
                if (path != EditorUtil3D.HomeScenePath) return;
                var p =AssetDatabase.LoadAssetAtPath<HomeDressing3D>(AssetPath);
                if (p == null || !p.captureOnSave) return;
                foreach (var go in scene.GetRootGameObjects())
                {
                    var house = FindDeep(go.transform, "House (пень)");
                    if (house == null) continue;
                    capturing = true;
                    try { Debug.Log("[HomeDressing] " + Capture(house.parent)); }
                    finally { capturing = false; }
                    return;
                }
            };
        }

        [MenuItem("StealthCastle/3D/Home/Dressing: Forget Scene Edits (re-place from asset)")]
        public static void ResetMenu()
        {
            if (!EditorUtil3D.RequireActiveScene(EditorUtil3D.HomeScenePath, "HomeDressing")) return;
            if (!EditorUtility.DisplayDialog("Забыть правки мебели?",
                    "Все правки мебели, сделанные в сцене (сдвиги, удаления), будут забыты в HomeDressing.asset, " +
                    "и мебель встанет заново по углу/радиусу из ассета. Сцена дома будет сохранена.",
                    "Забыть и расставить", "Отмена"))
                return;
            var p = Load();
            foreach (var it in p.items) { it.resetOnApply = true; it.removedInScene = false; }
            EditorUtility.SetDirty(p);
            Menu();
        }

        private static void FindAll(Transform t, string name, List<Transform> found)
        {
            if (t.name == name) { found.Add(t); return; }
            foreach (Transform c in t)
                if (c.name != Container) FindAll(c, name, found);
        }

        private static Transform FindDeep(Transform t, string name)
        {
            if (t.name == name) return t;
            foreach (Transform c in t)
            {
                if (c.name == Container) continue;
                var f = FindDeep(c, name);
                if (f != null) return f;
            }
            return null;
        }

        /// <summary>Ассет расстановки; при первом запуске — начальная расстановка по концепту и блокингу (дальше — инспектор)</summary>
        public static HomeDressing3D Load()
        {
            var p = AssetDatabase.LoadAssetAtPath<HomeDressing3D>(AssetPath);
            if (p != null) return p;
            p = CreateInstance<HomeDressing3D>();
            p.items.AddRange(Defaults());
            AssetDatabase.CreateAsset(p, AssetPath);
            AssetDatabase.SaveAssets();
            return p;
        }

        /// <summary>Дописать в ассет позиции начального списка, которых в нём нет (по описанию note) — правки автора не трогаются</summary>
        public static int AddMissingDefaults()
        {
            var p = Load();
            int n = 0;
            foreach (var it in Defaults())
                if (!p.items.Exists(x => x.note == it.note)) { p.items.Add(it); n++; }
            EditorUtility.SetDirty(p);
            AssetDatabase.SaveAssets();
            return n;
        }

        /// <summary>Начальная расстановка по концепту и блокингу</summary>
        public static Item[] Defaults()
        {
            GameObject Pf(string n) => AssetDatabase.LoadAssetAtPath<GameObject>(PropsFolder + n + ".prefab");
            Item Ring(string note, string pf, float a, float r, params string[] hide) =>
                new Item { note = note, prefab = Pf(pf), angle = a, radius = r, hide = hide };
            return new[]
            {
                // Комната: север — камин (как на концепте: камин у стены посередине)
                Ring("Камин с котлом (Рябина)", "Fireplace_Stump", 95f, 4.5f, "Камин (Рябина)", "Котёл в камине"),
                new Item { note = "Кресло из ветвей — к огню", prefab = Pf("BranchArmchair"), angle = 128f, radius = 3.1f, lookAngle = 95f, lookRadius = 4.4f, keepCollider = true },
                Ring("Буфет между камином и полками", "Dresser", 124f, 4.7f),
                Ring("Полки по дуге — лечебница (Рябина)", "CurvedShelves", 157f, 4.55f, "Полки, лечебница (Рябина)"),
                Ring("Столик с книгой — дневник с медальоном (пролог)", "SpellTable", 232f, 4.1f, "Стол с книгой"),
                new Item { note = "Табурет у столика", prefab = Pf("RootStool"), angle = 226f, radius = 3.3f, keepCollider = true },
                Ring("Рукомойник-бочка у двери", "BarrelWashstand", 290f, 4.55f),
                Ring("Сундук у двери", "Chest_Stump", 312f, 4.4f, "Сундук у двери"),
                // Под полатями — кровать героини в нише, стремянка наверх
                Ring("Кровать в нише (героиня)", "BoxBed", 40f, 4.15f, "Кровать героини (ниша под полатями)"),
                Ring("Стремянка на полати (без своей площадки)", "PolatiLadder", 60f, 1.65f, "Стремянка (вид)"),
                new Item { note = "Полати: перила-сучья, кромка, столбы, балки, травы" /* модель от пола комнаты — смещение −высота полатей */, prefab = Pf("PolatiKit"), level = Level.Polati, angle = 0f, radius = 0f, height = -HomeStump3D.PolatiH, faceCenter = false, yaw = 0f, hide = new[] { "Перила", "Перила торца", "Столб полатей", "Травы Ветреницы 0", "Травы Ветреницы 1", "Травы Ветреницы 2" } },
                new Item { note = "Круглый ковёр «Круг года» (3,6 м)", prefab = Pf("RoundRug"), angle = 0f, radius = 0f, scale = 1.2f, hide = new[] { "Круг года (ковёр, середина свободна)" } },
                // Бра на стенах — свет по комнате (огонь цепляется к точке Flame)
                new Item { note = "Бра у полок", prefab = Pf("CandleSconce"), angle = 140f, radius = 4.97f, height = 1.6f },
                new Item { note = "Бра у столика", prefab = Pf("CandleSconce"), angle = 214f, radius = 4.97f, height = 1.6f },
                new Item { note = "Бра у сундука", prefab = Pf("CandleSconce"), angle = 302f, radius = 4.97f, height = 1.6f },
                // Полати
                new Item { note = "Зеркало обличий на полатях", prefab = Pf("MirrorOfGuises"), level = Level.Polati, angle = 18f, radius = 4.6f, hide = new[] { "Зеркало обличий (Земляника)" } },
                // Пристройка: кабинет Омелы
                new Item { note = "Письменный стол Омелы", prefab = Pf("WritingDesk_Stump"), place = Place.Annex, offset = new Vector2(0.9f, 1.5f), faceCenter = false, yaw = 0f, hide = new[] { "Стол обряда (Омела)" } },
                new Item { note = "Книжный шкаф — полки страниц", prefab = Pf("CrookedBookcase"), place = Place.Annex, offset = new Vector2(1.75f, -0.6f), faceCenter = false, yaw = 90f, hide = new[] { "Полки страниц" } },
                // Замены заглушек предметами из пересборки Hunyuan (2026-11-29)
                new Item { note = "Прялка на полатях (пролог: нити для первой свечи)", prefab = Pf("SpinningWheel"), level = Level.Polati, angle = 50f, radius = 4.4f, hide = new[] { "Старая прялка", "Прялка — нити для первой свечи (пролог)" } },
                Ring("Травяной столик у окна — рассада (Земляника)", "HerbTable", 200f, 4.4f, "Рассада на подоконнике (Земляника)"),
                new Item { note = "Гримуар на полке камина (пролог)", prefab = Pf("Grimoire"), angle = 103f, radius = 4.25f, height = 1.08f, hide = new[] { "Ниша камина — гримуар (пролог)" } },
                new Item { note = "Медальон на столике с дневником (пролог)", prefab = Pf("Medallion"), angle = 236f, radius = 4.05f, height = 0.8f, hide = new[] { "Дневник с медальоном (пролог)" } },
                new Item { note = "Полка с банками (погреб)", prefab = Pf("ShelfJars"), level = Level.Cellar, place = Place.Cellar, offset = new Vector2(3.0f, -2.4f), faceCenter = false, yaw = 90f, hide = new[] { "Полки с банками" } },
                new Item { note = "Бочка (погреб)", prefab = Pf("Barrel"), level = Level.Cellar, place = Place.Cellar, offset = new Vector2(-2.75f, -2.6f), faceCenter = false, yaw = 20f, hide = new[] { "Бочки и корзины" } },
                new Item { note = "Корзина с травами (погреб)", prefab = Pf("BasketHerbs"), level = Level.Cellar, place = Place.Cellar, offset = new Vector2(-2.1f, -2.8f), faceCenter = false, yaw = -15f },
                new Item { note = "Ящик (погреб)", prefab = Pf("Crate"), level = Level.Cellar, place = Place.Cellar, offset = new Vector2(-2.8f, -1.9f), faceCenter = false, yaw = 80f },
                new Item { note = "Подсвечник у алтаря памяти (погреб)", prefab = Pf("Candlestick"), level = Level.Cellar, place = Place.Cellar, offset = new Vector2(1.9f, 2.85f), faceCenter = false, yaw = 180f, hide = new[] { "Свечи у алтаря" } },
                // Заглушки без моделей — новые предметы (2026-11-30)
                new Item { note = "Алтарь памяти Калины (12 ниш со свечами)", prefab = Pf("MemoryAltar"), level = Level.Cellar, place = Place.Cellar, offset = new Vector2(0.6f, 2.75f), faceCenter = false, yaw = 0f, hide = new[] { "Алтарь памяти (Калина)" } },
                new Item { note = "Колесо года над камином (стена рода)", prefab = Pf("WheelOfYear"), angle = 95f, radius = 4.45f, height = 2.55f, hide = new[] { "Колесо года над камином (стена рода, Д18)" } },
                new Item { note = "Карта леса на стене", prefab = Pf("ForestMap"), angle = 325f, radius = 4.97f, height = 1.6f, hide = new[] { "Карта леса на стене" } },
                // Погреб: верстак Калины
                new Item { note = "Верстак (вещи летают сами)", prefab = Pf("PotionBench"), level = Level.Cellar, place = Place.Cellar, offset = new Vector2(2.8f, -0.6f), faceCenter = false, yaw = 90f, hide = new[] { "Верстак (вещи летают сами)" } },
            };
        }
    }
}
