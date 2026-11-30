using System.Collections.Generic;
using System.IO;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using static StealthCastle.Isometric3D.EditorTools.MiniJson3D;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Арт зоны Z1 поверх блокинга — без пересборки сцены (она ручная):
    /// природа из Hunyuan3D вместо пака Quaternius, слои земли из Art/Generated/Nature/Ground, трава карточками
    /// (детали террейна) вместо тысяч объектов, туман в низинах (FogPatch), мягкий рельеф (бугор дуба +3 м, гривка
    /// у маршрута духа). Вызывается и сборщиком зоны. Все выбранные числа — здесь в одном месте, сцена правится руками.
    /// </summary>
    public static class ZoneArt3D
    {
        private const string Props = "Assets/Prefabs/Isometric3D/Props/";
        private const string GroundTex = "Assets/Art/Generated/Nature/Ground/";
        private const string Cards = "Assets/Art/Generated/Nature/GrassCards/";
        private const string LayerFolder = "Assets/Art/Generated/Terrain";
        private const string LayoutFile = "Tools/LevelDesign/zones/z1_opushka.json";

        private static Terrain terrain;
        private static int wallLayer;
        private static System.Random rng;
        private static readonly Dictionary<string, GameObject> cache = new();
        private static Dictionary<string, object> art;   // Блок "art" раскладки: масштабы деревьев и дуба
        private static Vector2 oakC;
        private static float zoneNorth = 150f;          // Север зоны (сосновая полоса): 0,83 высоты зоны
        private static float oakMoundR = 6.8f;           // Радиус мохового холма модели дуба — считается по сетке в FitOak

        [MenuItem("StealthCastle/3D/World/Zone Z1: Fix Tree Scale and Oak Mound")]
        public static void MenuTrees() => Debug.Log(FixTreesAndOak());

        /// <summary>
        /// На открытой сцене Z1 без пересборки: деревья выше (множители "art.tree_scale"), вершина бугра дуба — плато
        /// (миграция рельефа, метка ZoneArt_ReliefV3), дуб крупнее и посажен в землю, мох вокруг него, трава, NavMesh
        /// </summary>
        public static string FixTreesAndOak()
        {
            var rootGo = GameObject.Find("Z1_Opushka");
            if (rootGo == null) return "[ZoneArt] Нет корня Z1_Opushka — откройте сцену Isometric3D_Z1";
            var root = rootGo.transform;
            var L = Obj(Parse(File.ReadAllText(Path.Combine(Directory.GetParent(Application.dataPath).FullName, LayoutFile))));
            Init(root, L);
            string log = "";
            if (root.Find("ZoneArt_ReliefV3") == null)
            {
                PlateauDelta(L, 16f, 0f); // Было: косинусный купол r 16 без плато
                new GameObject("ZoneArt_ReliefV3").transform.SetParent(root, false);
                log += "plateau+ ";
            }
            if (root.Find("ZoneArt_TreesV2") == null)
            {
                log += $"trees x{RescaleTrees(root)} ";
                new GameObject("ZoneArt_TreesV2").transform.SetParent(root, false);
            }
            if (root.Find("ZoneArt_TreesV3") == null)
            {
                log += $"open trees {RescaleOpenTrees(root)} ";
                new GameObject("ZoneArt_TreesV3").transform.SetParent(root, false);
            }
            UpgradeOak(root);
            FitOak(root, L);
            PaintZoneLayers(L);
            int details = PaintDetails(L);
            Snap(root);
            Physics.SyncTransforms();
            RebakeNavMesh(rootGo);
            EditorSceneManager.MarkSceneDirty(rootGo.scene);
            EditorSceneManager.SaveScene(rootGo.scene);
            return $"[ZoneArt] {log}oak mound r {oakMoundR:F1}, grass cells {details}";
        }

        private static void Init(Transform root, Dictionary<string, object> L)
        {
            terrain = root.GetComponentInChildren<Terrain>();
            wallLayer = PieceAuthoring3D.LayerOrDefault(LevelKit3D.Find().wallLayer);
            rng = new System.Random(20261125);
            cache.Clear();
            art = Get(L, "art") != null ? Obj(Get(L, "art")) : null;
            oakC = V2(Get(Obj(Arr(Get(L, "rises"))[0]), "center"));
            zoneNorth = Get(L, "size") != null ? V2(Get(L, "size")).y * 0.83f : 150f;
        }

        private static float ArtF(string key, float def) => art != null && Get(art, key) != null ? F(Get(art, key)) : def;

        /// <summary>
        /// Множитель высоты вида дерева: "art.tree_scale" — лесные массивы; open — одиночное дерево на открытом месте,
        /// "art.tree_scale_open" (камера ~9 м над героиней: дерево выше между камерой и героиней закрывает весь кадр)
        /// </summary>
        private static float TreeK(string prefabName, bool open = false)
        {
            if (art == null) return 1f;
            foreach (var key in open ? new[] { "tree_scale_open", "tree_scale" } : new[] { "tree_scale" })
            {
                if (Get(art, key) == null) continue;
                var t = Obj(Get(art, key));
                if (Get(t, prefabName) != null) return F(Get(t, prefabName));
            }
            return 1f;
        }

        /// <summary>Открытое место: лес на земле (лес + мох) меньше половины, или рядом с дубом (там мох — не лес)</summary>
        private static bool IsOpen(Vector3 p)
        {
            if (Vector2.Distance(new Vector2(p.x, p.z), oakC) < oakMoundR + 6f) return true;
            var data = terrain.terrainData;
            int res = data.alphamapResolution;
            var tp = terrain.transform.position;
            int x = Mathf.Clamp((int)((p.x - tp.x) / data.size.x * res), 0, res - 1);
            int z = Mathf.Clamp((int)((p.z - tp.z) / data.size.z * res), 0, res - 1);
            var a = data.GetAlphamaps(x, z, 1, 1);
            float forest = a[0, 0, 1] + (a.GetLength(2) > 4 ? a[0, 0, 4] : 0f);
            return forest < 0.5f;
        }

        /// <summary>Одиночные деревья открытых мест — с лесного множителя на "открытый" (один раз: метка ZoneArt_TreesV3)</summary>
        private static int RescaleOpenTrees(Transform root)
        {
            var g = root.Find("Trees");
            if (g == null) return 0;
            int n = 0;
            foreach (Transform t in g)
            {
                if (!PrefabUtility.IsAnyPrefabInstanceRoot(t.gameObject) || !IsOpen(t.position)) continue;
                var src = PrefabUtility.GetCorrespondingObjectFromSource(t.gameObject);
                if (src == null) continue;
                float k = TreeK(src.name, true) / TreeK(src.name);
                if (Mathf.Approximately(k, 1f)) continue;
                t.localScale *= k;
                n++;
            }
            return n;
        }

        [MenuItem("StealthCastle/3D/World/Zone Z1: Apply Nature and Ground Art")]
        public static void Menu() => Debug.Log(ApplyToOpenZone(true));

        /// <summary>Только слои земли (общие TL_*) и трава — без замены природы и рельефа</summary>
        public static string RefreshGrassAndLayers()
        {
            var rootGo = GameObject.Find("Z1_Opushka");
            if (rootGo == null) return "[ZoneArt] Нет корня Z1_Opushka";
            var L = Obj(Parse(File.ReadAllText(Path.Combine(Directory.GetParent(Application.dataPath).FullName, LayoutFile))));
            terrain = rootGo.GetComponentInChildren<Terrain>();
            rng = new System.Random(20261125);
            UpdateSharedLayers();
            int d = PaintDetails(L);
            EditorSceneManager.MarkSceneDirty(rootGo.scene);
            EditorSceneManager.SaveScene(rootGo.scene);
            return "[ZoneArt] grass cells " + d;
        }

        /// <summary>На открытой сцене Z1. relief — добавить мягкий рельеф (один раз: метка ZoneArt_ReliefV2)</summary>
        public static string ApplyToOpenZone(bool relief)
        {
            var rootGo = GameObject.Find("Z1_Opushka");
            if (rootGo == null) return "[ZoneArt] Нет корня Z1_Opushka — откройте сцену Isometric3D_Z1";
            var L = Obj(Parse(File.ReadAllText(Path.Combine(Directory.GetParent(Application.dataPath).FullName, LayoutFile))));
            string r = Apply(rootGo.transform, L, relief);
            Physics.SyncTransforms();
            RebakeNavMesh(rootGo);
            var scene = rootGo.scene;
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            return r;
        }

        /// <summary>Общая часть (и для сборщика): relief=false — рельеф уже в высотах</summary>
        public static string Apply(Transform root, Dictionary<string, object> L, bool relief)
        {
            Init(root, L);
            string log = "";
            if (relief && root.Find("ZoneArt_ReliefV2") == null)
            {
                ReliefDelta(L);
                new GameObject("ZoneArt_ReliefV2").transform.SetParent(root, false);
                log += "relief+ ";
            }
            int trees = UpgradeNature(root);
            foreach (var m in new[] { "ZoneArt_TreesV2", "ZoneArt_TreesV3" }) // Replace уже с множителями
                if (root.Find(m) == null) new GameObject(m).transform.SetParent(root, false);
            FitOak(root, L);
            UpdateSharedLayers();
            PaintZoneLayers(L);
            int details = PaintDetails(L);
            var decor = root.Find("Decor");
            if (decor != null) Object.DestroyImmediate(decor.gameObject); // Трава объектами → детали террейна
            int fog = LowlandFog(root, L);
            Snap(root);
            WorldInk3D.InkScene(root); // Чернильный контур блокинга (природа — в префабах)
            return $"[ZoneArt] {log}nature {trees}, grass cells {details}, fog patches {fog}";
        }

        // --- Рельеф --------------------------------------------------------------------------

        /// <summary>Добавка к уже собранной земле: бугор дуба до +3 м и гривка 1,3 м (то же, что HeightAt сборщика)</summary>
        private static void ReliefDelta(Dictionary<string, object> L)
        {
            var data = terrain.terrainData;
            int res = data.heightmapResolution;
            var h = data.GetHeights(0, 0, res, res);
            var o = new Vector2(terrain.transform.position.x, terrain.transform.position.z);
            var rise = Obj(Arr(Get(L, "rises"))[0]);
            var rc = V2(Get(rise, "center")); float rr = F(Get(rise, "r"));
            for (int z = 0; z < res; z++)
            for (int x = 0; x < res; x++)
            {
                var p = o + new Vector2(x / (float)(res - 1) * data.size.x, z / (float)(res - 1) * data.size.z);
                float add = 0f;
                float d = Vector2.Distance(p, rc);
                if (d < rr) add += 1f * (0.5f + 0.5f * Mathf.Cos(Mathf.PI * d / rr)); // Было +2 — стало +3
                add += RidgeHeight(L, p);
                h[z, x] += add / data.size.y;
            }
            data.SetHeights(0, 0, h);
        }

        /// <summary>Профиль бугра: плато радиуса plateau на высоте h, дальше косинусный спуск до r (склон ≤ ~20° при h 3, спуске 13 м)</summary>
        public static float RiseProfile(float d, float r, float h, float plateau)
        {
            if (d <= plateau) return h;
            if (d >= r) return 0f;
            return h * (0.5f + 0.5f * Mathf.Cos(Mathf.PI * (d - plateau) / (r - plateau)));
        }

        /// <summary>Миграция уже собранной земли: старый профиль бугра (oldR, oldPlateau) → текущий из раскладки</summary>
        private static void PlateauDelta(Dictionary<string, object> L, float oldR, float oldPlateau)
        {
            var data = terrain.terrainData;
            int res = data.heightmapResolution;
            var h = data.GetHeights(0, 0, res, res);
            var o = new Vector2(terrain.transform.position.x, terrain.transform.position.z);
            var rise = Obj(Arr(Get(L, "rises"))[0]);
            var rc = V2(Get(rise, "center")); float rr = F(Get(rise, "r")), rh = F(Get(rise, "h"));
            float pl = Get(rise, "plateau") != null ? F(Get(rise, "plateau")) : 0f;
            for (int z = 0; z < res; z++)
            for (int x = 0; x < res; x++)
            {
                var p = o + new Vector2(x / (float)(res - 1) * data.size.x, z / (float)(res - 1) * data.size.z);
                float d = Vector2.Distance(p, rc);
                if (d >= Mathf.Max(rr, oldR)) continue;
                h[z, x] += (RiseProfile(d, rr, rh, pl) - RiseProfile(d, oldR, rh, oldPlateau)) / data.size.y;
            }
            data.SetHeights(0, 0, h);
        }

        /// <summary>Гривки из раскладки: отрезок a→b, высота h, полуширина w (косинус — склоны ≤ ~25°)</summary>
        public static float RidgeHeight(Dictionary<string, object> L, Vector2 p)
        {
            float best = 0f;
            foreach (var o in Arr(Get(L, "ridges")))
            {
                var g = Obj(o);
                var a = V2(Get(g, "a")); var b = V2(Get(g, "b"));
                float hh = F(Get(g, "h")), w = F(Get(g, "w"));
                var ab = b - a;
                float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(ab.sqrMagnitude, 1e-4f));
                float d = Vector2.Distance(p, a + ab * t);
                if (d < w) best = Mathf.Max(best, hh * (0.5f + 0.5f * Mathf.Cos(Mathf.PI * d / w)));
            }
            return best;
        }

        // --- Природа ---------------------------------------------------------------------------

        private static GameObject P(string name)
        {
            if (!cache.TryGetValue(name, out var go)) cache[name] = go = AssetDatabase.LoadAssetAtPath<GameObject>(Props + name + ".prefab");
            return go;
        }

        private static float Rf(float a, float b) => a + (float)rng.NextDouble() * (b - a);
        private static Vector3 Ground(Vector3 p) => new Vector3(p.x, terrain.SampleHeight(p) + terrain.transform.position.y, p.z);

        private static int UpgradeNature(Transform root)
        {
            int n = 0;
            foreach (var groupName in new[] { "Trees", "EdgeThicket (за краем)" })
            {
                var group = root.Find(groupName);
                if (group == null) continue;
                var list = new List<Transform>();
                foreach (Transform c in group) list.Add(c);
                foreach (var t in list)
                {
                    string name = t.name;
                    var pos = t.position;
                    bool north = pos.z > zoneNorth; // Северная полоса — сосны и берёзы
                    string prefab; float scale; bool tree = true;
                    if (name.StartsWith("Fallen_")) { prefab = "FallenLog"; scale = Rf(1.4f, 1.7f); tree = false; }
                    else if (name.StartsWith("Dead_")) { prefab = "DeadTree"; scale = Rf(0.85f, 1.1f); }
                    else if (name.Contains("Bush"))
                    {
                        double roll = rng.NextDouble();
                        prefab = roll < 0.08 ? "StumpBroken" : roll < 0.15 ? "Brushwood" : roll < 0.25 ? "BushHazel" : "BushBerry";
                        scale = prefab == "BushHazel" ? Rf(0.7f, 0.9f) : Rf(0.95f, 1.3f); tree = false;
                    }
                    else if (name.StartsWith("Tree_") && t.localScale.x < 0.9f) { prefab = "TreeYoung"; scale = Rf(0.9f, 1.3f); }
                    else if (name.StartsWith("Tree_") || name.StartsWith("EdgeTree_"))
                    {
                        double roll = rng.NextDouble();
                        prefab = north ? (roll < 0.6 ? "TreePine" : "TreeBirch")
                                       : (roll < 0.5 ? "TreeLinden" : roll < 0.85 ? "TreeBirch" : "TreePine");
                        scale = Rf(0.85f, 1.15f);
                    }
                    else continue;
                    if (Replace(t, prefab, scale, tree) != null) n++;
                }
            }

            if (UpgradeOak(root)) n++;

            // Мелкие приметы тропы (Н3): сухое дерево с гнездом, межевой камень, поваленная берёза
            var minor = root.Find("MinorLandmarks");
            if (minor != null)
            {
                foreach (Transform m in minor)
                {
                    string prefab = m.name.Contains("Сухое") ? "DeadTree" : m.name.Contains("камень") ? "RockTall"
                        : m.name.Contains("берёза") ? "FallenLog" : null;
                    if (prefab == null || P(prefab) == null) continue;
                    var kids = new List<Transform>();
                    foreach (Transform c in m) kids.Add(c);
                    foreach (var c in kids) Object.DestroyImmediate(c.gameObject);
                    foreach (var col in m.GetComponents<Collider>()) Object.DestroyImmediate(col);
                    var go = (GameObject)PrefabUtility.InstantiatePrefab(P(prefab), m);
                    go.transform.localPosition = Vector3.zero;
                    go.transform.localRotation = Quaternion.Euler(0f, Rf(0f, 360f), 0f);
                    go.transform.localScale = P(prefab).transform.localScale * (prefab == "RockTall" ? 0.6f : prefab == "FallenLog" ? 1.5f : TreeK(prefab));
                    SetLayer(go, wallLayer);
                    if (prefab == "DeadTree") go.AddComponent<CutawayOccluder3D>();
                    n++;
                }
            }
            return n;
        }

        /// <summary>
        /// Дуб-ориентир: модель старого дуба на моховом холме вместо дерева пака, масштаб "art.oak_scale" — дуб должен быть
        /// самым высоким деревом зоны (ориентир виден издалека). Ленты (кубики) и ствол-коллайдер растут вместе с ним
        /// </summary>
        private static bool UpgradeOak(Transform root)
        {
            var oak = root.Find("Places/01_landmark");
            var prefab = P("OakOld");
            if (oak == null || prefab == null) return false;
            float scale = ArtF("oak_scale", 1.25f);
            float prev = 1.25f; // Ленты расставлены под дуб ×1,25
            Vector3 prevLocal = Vector3.zero;
            var old = new List<Transform>();
            foreach (Transform c in oak)
                if (c.name.Contains("CommonTree") || c.name.Contains("OakOld"))
                {
                    old.Add(c);
                    if (c.name.Contains("OakOld")) { prev = c.localScale.x / prefab.transform.localScale.x; prevLocal = c.localPosition; }
                }
            float k = scale / prev;
            foreach (Transform c in oak)
                if (!old.Contains(c)) c.localPosition = (c.localPosition - prevLocal) * k; // Ленты — от основания дуба
            foreach (var c in old) Object.DestroyImmediate(c.gameObject);
            foreach (var cap in oak.GetComponents<CapsuleCollider>()) { cap.radius *= k; cap.height *= k; cap.center *= k; }
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, oak);
            go.transform.localPosition = Vector3.zero;
            go.transform.localScale = prefab.transform.localScale * scale;
            foreach (var col in go.GetComponents<Collider>()) Object.DestroyImmediate(col); // Свой ствол-коллайдер у корня
            SetLayer(go, wallLayer);
            return true;
        }

        /// <summary>
        /// Холм дуба — часть модели. На куполе бугра его край висел над землёй на 0,5–1 м, корни и бурый бок холма
        /// торчали. Теперь: вершина бугра — плато; под холмом — купол земли по нижней огибающей сетки (земля чуть ниже
        /// мха — героиня ходит по холму, а не в нём); край холма утоплен на "art.oak_sink"; дальше — плавно к плато
        /// </summary>
        private static void FitOak(Transform root, Dictionary<string, object> L)
        {
            var mark = root.Find("Places/01_landmark");
            if (mark == null || terrain == null) return;
            Transform model = null;
            foreach (Transform c in mark) if (c.name.Contains("OakOld")) model = c;
            if (model == null) return;
            oakC = V2(Get(Obj(Arr(Get(L, "rises"))[0]), "center"));
            float sink = ArtF("oak_sink", 0.12f);

            // Нижняя огибающая холма по радиусу; где ниже 2 м ничего нет — дальше только крона, это край холма
            const float bin = 0.25f; const int nb = 80;
            var env = new float[nb];
            for (int i = 0; i < nb; i++) env[i] = float.MaxValue;
            float baseY = model.position.y;
            foreach (var mf in model.GetComponentsInChildren<MeshFilter>())
            {
                var v = mf.sharedMesh.vertices; var m = mf.transform.localToWorldMatrix;
                foreach (var lv in v)
                {
                    var w = m.MultiplyPoint3x4(lv);
                    int b = (int)(Vector2.Distance(new Vector2(w.x, w.z), oakC) / bin);
                    if (b < nb) env[b] = Mathf.Min(env[b], w.y - baseY);
                }
            }
            int rim = nb;
            for (int i = 0; i < nb; i++)
            {
                if (env[i] == float.MaxValue) env[i] = i > 0 ? env[i - 1] : 0f;
                if (i * bin >= 1f && env[i] > 2f) { rim = i; break; } // В середине — ствол, край ищем дальше 1 м
                if (i > 0) env[i] = Mathf.Min(env[i], env[i - 1]); // Не растёт наружу — земля не прорежет склон
            }
            oakMoundR = rim * bin;
            float blendR = oakMoundR + 3f; // Переход к плато: 3 м — склон шва ≤ ~25° при разнице до 0,5 м
            OakGroundLayer(model, baseY);

            // Высота плато — средняя по кольцу за холмом
            float hp = 0f, sampleR = oakMoundR + 3.5f;
            for (int a = 0; a < 12; a++)
            {
                float ang = a * Mathf.PI / 6f;
                hp += Ground(new Vector3(oakC.x + Mathf.Cos(ang) * sampleR, 0f, oakC.y + Mathf.Sin(ang) * sampleR)).y;
            }
            hp /= 12f;

            var data = terrain.terrainData;
            int res = data.heightmapResolution;
            var tp = terrain.transform.position;
            int Ix(float w, float o, float size) => Mathf.Clamp(Mathf.RoundToInt((w - o) / size * (res - 1)), 0, res - 1);
            int x0 = Ix(oakC.x - blendR - 1f, tp.x, data.size.x), x1 = Ix(oakC.x + blendR + 1f, tp.x, data.size.x);
            int z0 = Ix(oakC.y - blendR - 1f, tp.z, data.size.z), z1 = Ix(oakC.y + blendR + 1f, tp.z, data.size.z);
            var h = data.GetHeights(x0, z0, x1 - x0 + 1, z1 - z0 + 1);
            for (int z = z0; z <= z1; z++)
            for (int x = x0; x <= x1; x++)
            {
                var p = new Vector2(tp.x + x / (float)(res - 1) * data.size.x, tp.z + z / (float)(res - 1) * data.size.z);
                float d = Vector2.Distance(p, oakC);
                if (d >= blendR) continue;
                float e = hp;
                if (d < oakMoundR)
                {
                    float f = d / bin; int i = Mathf.Min((int)f, rim - 1), j = Mathf.Min(i + 1, rim - 1);
                    e = Mathf.Max(hp, hp - sink + Mathf.Lerp(env[i], env[j], f - (int)f) - 0.05f);
                }
                float orig = h[z - z0, x - x0] * data.size.y + tp.y;
                float t = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(oakMoundR, blendR, d));
                h[z - z0, x - x0] = (Mathf.Lerp(e, orig, t) - tp.y) / data.size.y;
            }
            data.SetHeights(x0, z0, h);
            EditorUtility.SetDirty(data);

            // Метка — на землю (купол), модель — основанием на плато минус утопление, ленты — вместе с моделью
            var ribbons = new List<(Transform t, Vector3 w)>();
            foreach (Transform c in mark) if (c != model) ribbons.Add((c, c.position));
            float dy = (hp - sink) - model.position.y;
            mark.position = Ground(new Vector3(oakC.x, 0f, oakC.y));
            model.position = new Vector3(oakC.x, hp - sink, oakC.y);
            foreach (var (t, w) in ribbons) t.position = w + Vector3.up * dy;
        }

        /// <summary>
        /// Слой земли у подножия дуба TL_OakMound: гладкая земля (текстура тропы), перекрашенная в средний цвет нижнего пояса холма модели
        /// (буро-оливковые корни и мох) — земля у края холма того же цвета, шов не читается. Создаётся один раз,
        /// дальше цвет (Diffuse Remap Max) правится в инспекторе слоя
        /// </summary>
        private static void OakGroundLayer(Transform model, float baseY)
        {
            string path = $"{LayerFolder}/TL_OakMound.terrainlayer";
            if (AssetDatabase.LoadAssetAtPath<TerrainLayer>(path) != null) return;
            var r = model.GetComponentInChildren<Renderer>();
            var albedo = r != null ? r.sharedMaterial.GetTexture("_BaseMap") as Texture2D : null;
            Color mound = new Color(0.42f, 0.38f, 0.24f);
            var tex = albedo != null ? ReadTexture(AssetDatabase.GetAssetPath(albedo)) : null;
            if (tex != null)
            {
                double cr = 0, cg = 0, cb = 0; int n = 0;
                foreach (var mf in model.GetComponentsInChildren<MeshFilter>())
                {
                    var v = mf.sharedMesh.vertices; var uv = mf.sharedMesh.uv; var m = mf.transform.localToWorldMatrix;
                    if (uv == null || uv.Length != v.Length) continue;
                    for (int i = 0; i < v.Length; i++)
                    {
                        var w = m.MultiplyPoint3x4(v[i]);
                        float d = Vector2.Distance(new Vector2(w.x, w.z), oakC);
                        if (d < oakMoundR * 0.45f || d > oakMoundR || w.y - baseY > 1f) continue; // Нижний пояс холма
                        var c = tex.GetPixelBilinear(uv[i].x, uv[i].y);
                        cr += c.r; cg += c.g; cb += c.b; n++;
                    }
                }
                if (n > 50) mound = new Color((float)(cr / n), (float)(cg / n), (float)(cb / n));
                Object.DestroyImmediate(tex);
            }
            // Гладкая земля тропы, а не мох: «подушки» мха в буром цвете читаются как брусчатка
            var mossTex = ReadTexture(GroundTex + "Ground_path.jpg");
            Color moss = new Color(0.8f, 0.65f, 0.45f);
            if (mossTex != null)
            {
                var px = mossTex.GetPixels32(); double r0 = 0, g0 = 0, b0 = 0;
                for (int i = 0; i < px.Length; i += 7) { r0 += px[i].r; g0 += px[i].g; b0 += px[i].b; }
                double k = px.Length / 7.0 * 255.0;
                moss = new Color((float)(r0 / k), (float)(g0 / k), (float)(b0 / k));
                Object.DestroyImmediate(mossTex);
            }
            var l = Layer("OakMound", "Ground_path.jpg", 5f, new Vector4(
                Mathf.Clamp(mound.r / Mathf.Max(moss.r, 0.01f), 0f, 2f), Mathf.Clamp(mound.g / Mathf.Max(moss.g, 0.01f), 0f, 2f),
                Mathf.Clamp(mound.b / Mathf.Max(moss.b, 0.01f), 0f, 2f), 1f));
            Debug.Log($"[ZoneArt] TL_OakMound: холм {mound}, земля {moss}, remap {l.diffuseRemapMax}");
            AssetDatabase.SaveAssets();
        }

        private static Texture2D ReadTexture(string assetPath)
        {
            string full = Path.Combine(Directory.GetParent(Application.dataPath).FullName, assetPath);
            if (!File.Exists(full)) return null;
            var tex = new Texture2D(2, 2);
            return tex.LoadImage(File.ReadAllBytes(full)) ? tex : null;
        }

        /// <summary>Уже стоящие деревья — выше на множитель вида (один раз: метка ZoneArt_TreesV2)</summary>
        private static int RescaleTrees(Transform root)
        {
            int n = 0;
            foreach (var groupName in new[] { "Trees", "EdgeThicket (за краем)", "MinorLandmarks" })
            {
                var g = root.Find(groupName);
                if (g == null) continue;
                foreach (var t in g.GetComponentsInChildren<Transform>())
                {
                    if (!PrefabUtility.IsAnyPrefabInstanceRoot(t.gameObject)) continue;
                    var src = PrefabUtility.GetCorrespondingObjectFromSource(t.gameObject);
                    if (src == null) continue;
                    float k = TreeK(src.name);
                    if (Mathf.Approximately(k, 1f)) continue;
                    t.localScale *= k;
                    n++;
                }
            }
            return n;
        }

        private static GameObject Replace(Transform old, string prefabName, float scale, bool tree)
        {
            var prefab = P(prefabName);
            if (prefab == null) return null;
            scale *= TreeK(prefabName, old.parent != null && old.parent.name == "Trees" && IsOpen(old.position));
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, old.parent);
            go.name = old.name;
            go.transform.position = Ground(old.position);
            go.transform.rotation = Quaternion.Euler(0f, Rf(0f, 360f), 0f);
            go.transform.localScale = prefab.transform.localScale * scale;
            SetLayer(go, wallLayer); // Закрывает обзор духам, как стволы блокинга
            if (tree) go.AddComponent<CutawayOccluder3D>();
            Object.DestroyImmediate(old.gameObject);
            return go;
        }

        private static void SetLayer(GameObject go, int layer)
        {
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
        }

        // --- Земля -----------------------------------------------------------------------------

        private static TerrainLayer Layer(string name, string tex, float tile, Vector4? remapMax = null)
        {
            if (!AssetDatabase.IsValidFolder(LayerFolder)) AssetDatabase.CreateFolder("Assets/Art/Generated", "Terrain");
            string path = $"{LayerFolder}/TL_{name}.terrainlayer";
            var l = AssetDatabase.LoadAssetAtPath<TerrainLayer>(path);
            // Слой создаётся один раз — дальше текстура, тайл и цвет правятся в инспекторе (автор подправил цвета 2026-11-29:
            // раньше каждый запуск арта опушки затирал эти правки значениями отсюда)
            if (l != null) return l;
            l = new TerrainLayer();
            AssetDatabase.CreateAsset(l, path);
            l.diffuseTexture = AssetDatabase.LoadAssetAtPath<Texture2D>(GroundTex + tex);
            l.tileSize = new Vector2(tile, tile);
            l.smoothness = 0f; l.metallic = 0f;
            l.diffuseRemapMin = Vector4.zero;
            l.diffuseRemapMax = remapMax ?? Vector4.one;
            EditorUtility.SetDirty(l);
            return l;
        }

        /// <summary>Общие слои TL_* (их берут все сцены): новые текстуры Gemini вместо процедурных</summary>
        private static void UpdateSharedLayers()
        {
            Layer("Meadow", "Ground_grass.jpg", 7f);   // Крупнее — пятна клевера повторяются реже
            Layer("Forest", "Ground_leaves.jpg", 5f);
            Layer("Dirt", "Ground_path.jpg", 4f, new Vector4(0.7f, 0.64f, 0.6f, 1f));     // Тропа яркая и оранжевая — приглушить, к серому
            Layer("Yard", "Ground_grass.jpg", 7f, new Vector4(1.06f, 1.0f, 0.86f, 1f));   // Двор — та же трава теплее
            Layer("Moss", "Ground_moss.jpg", 3.5f);
            Layer("Mud", "Ground_mud.jpg", 4f);
            Layer("Rock", "Ground_rock.jpg", 4f);
            AssetDatabase.SaveAssets();
        }

        /// <summary>Слои Z1: к лугу, лесу, тропам, двору добавляются камень (склоны круче 28°), грязь у реки, мох</summary>
        private static void PaintZoneLayers(Dictionary<string, object> L)
        {
            var data = terrain.terrainData;
            int res = data.alphamapResolution;
            var old = data.GetAlphamaps(0, 0, res, res);
            int oldLayers = old.GetLength(2);
            var layers = new[]
            {
                AssetDatabase.LoadAssetAtPath<TerrainLayer>($"{LayerFolder}/TL_Meadow.terrainlayer"),
                AssetDatabase.LoadAssetAtPath<TerrainLayer>($"{LayerFolder}/TL_Forest.terrainlayer"),
                AssetDatabase.LoadAssetAtPath<TerrainLayer>($"{LayerFolder}/TL_Dirt.terrainlayer"),
                AssetDatabase.LoadAssetAtPath<TerrainLayer>($"{LayerFolder}/TL_Yard.terrainlayer"),
                AssetDatabase.LoadAssetAtPath<TerrainLayer>($"{LayerFolder}/TL_Moss.terrainlayer"),
                AssetDatabase.LoadAssetAtPath<TerrainLayer>($"{LayerFolder}/TL_Mud.terrainlayer"),
                AssetDatabase.LoadAssetAtPath<TerrainLayer>($"{LayerFolder}/TL_Rock.terrainlayer"),
                AssetDatabase.LoadAssetAtPath<TerrainLayer>($"{LayerFolder}/TL_OakMound.terrainlayer"), // 7 — у подножия дуба (FitOak)
            };
            var river = Line(Get(Obj(Get(L, "river")), "pts")); float riverW = F(Get(Obj(Get(L, "river")), "width"));
            var rise = Obj(Arr(Get(L, "rises"))[0]); var oakC = V2(Get(rise, "center"));
            if (layers[7] == null) System.Array.Resize(ref layers, 7);
            data.terrainLayers = layers;
            int nl = layers.Length;
            var w = new float[res, res, nl];
            var o = new Vector2(terrain.transform.position.x, terrain.transform.position.z);
            for (int z = 0; z < res; z++)
            for (int x = 0; x < res; x++)
            {
                for (int l = 0; l < 4 && l < oldLayers; l++) w[z, x, l] = old[z, x, l];
                float nx = (x + 0.5f) / res, nz = (z + 0.5f) / res;
                var p = o + new Vector2(nx * data.size.x, nz * data.size.z);
                float steep = data.GetSteepness(nx, nz);
                float rock = Mathf.InverseLerp(28f, 40f, steep);
                float mud = 1f - Mathf.InverseLerp(riverW * 0.5f + 0.5f, riverW * 0.5f + 3f, WorldGround3D.DistanceToPolyline(p, river));
                float patch = Mathf.InverseLerp(0.55f, 0.75f, Mathf.PerlinNoise(p.x * 0.09f + 13f, p.y * 0.09f + 71f));
                float moss = w[z, x, 1] * patch * 0.7f;                                  // Пятна мха в лесу
                float dOak = Vector2.Distance(p, oakC);
                // Дуб на моховом холме: у подножия — земля цвета холма (слой 7), за ней пятна мха тают в луг
                float oakMoss = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(oakMoundR + 0.5f, oakMoundR + ArtF("oak_moss_fade", 5f), dOak));
                moss = Mathf.Max(moss, oakMoss * (0.45f + 0.25f * patch));
                // Порядок: мох отбирает у леса/луга, грязь — у всего, камень — у всего
                float take = Mathf.Min(moss, w[z, x, 0] + w[z, x, 1]);
                float fromForest = Mathf.Min(take, w[z, x, 1]);
                w[z, x, 1] -= fromForest; w[z, x, 0] -= take - fromForest; w[z, x, 4] = take;
                for (int l = 0; l < 5; l++) w[z, x, l] *= 1f - mud;
                w[z, x, 5] = mud;
                for (int l = 0; l < 6; l++) w[z, x, l] *= 1f - rock;
                w[z, x, 6] = rock;
                if (nl > 7)
                {
                    float oakGround = 1f - Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(oakMoundR - 0.5f, oakMoundR + 2.5f, dOak));
                    for (int l = 0; l < 7; l++) w[z, x, l] *= 1f - oakGround;
                    w[z, x, 7] = oakGround;
                }
                float sum = 0f;
                for (int l = 0; l < nl; l++) sum += w[z, x, l] = Mathf.Max(0f, w[z, x, l]);
                if (sum <= 0f) { w[z, x, 0] = 1f; continue; }
                for (int l = 0; l < nl; l++) w[z, x, l] /= sum;
            }
            data.SetAlphamaps(0, 0, w);
            EditorUtility.SetDirty(data);
            AssetDatabase.SaveAssets();
        }

        // --- Трава карточками (детали террейна) --------------------------------------------------

        private static Texture2D Card(string name)
        {
            string path = Cards + "Card_" + name + ".png";
            var imp = AssetImporter.GetAtPath(path) as TextureImporter;
            if (imp != null && (!imp.isReadable || !imp.alphaIsTransparency || imp.wrapMode != TextureWrapMode.Clamp))
            {
                imp.isReadable = true; imp.alphaIsTransparency = true; imp.wrapMode = TextureWrapMode.Clamp;
                imp.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }

        private static DetailPrototype Grass(string card, float minH, float maxH)
        {
            return new DetailPrototype
            {
                prototypeTexture = Card(card),
                renderMode = DetailRenderMode.GrassBillboard, // Камера 38°: обычная трава видна ребром
                usePrototypeMesh = false,
                minWidth = minH, maxWidth = maxH, minHeight = minH, maxHeight = maxH, // Карточки квадратные
                healthyColor = Color.white, dryColor = new Color(0.9f, 0.88f, 0.75f),
                noiseSpread = 0.3f,
            };
        }

        /// <summary>
        /// 3D-пучки (GrassTufts3D) вместо карточек: масса травы — в текстуре земли, пучки — акценты там, где работают на
        /// уровень (Л4 опушки, обочины троп, кольцо у дуба-ориентира, куртины цветов, папоротник в лесу). Пучков на м²
        /// </summary>
        private static int PaintDetails(Dictionary<string, object> L)
        {
            var data = terrain.terrainData;
            data.detailPrototypes = GrassTufts3D.Prototypes(); // 0 короткая, 1 высокая, 2 сухая, 3 жёлтые цветы, 4 лиловые, 5 папоротник
            int res = Mathf.RoundToInt(data.size.x / 0.5f);
            data.SetDetailResolution(res, 16);
            data.SetDetailScatterMode(DetailScatterMode.InstanceCountMode); // Значение клетки = число пучков (не доля от 255)
            float cell = (data.size.x / res) * (data.size.z / res);
            int ares = data.alphamapResolution;
            var a = data.GetAlphamaps(0, 0, ares, ares);
            var hol = Obj(Arr(Get(L, "hollows"))[0]); var hc = V2(Get(hol, "center")); float hr = F(Get(hol, "r"));
            var oak = V2(Get(Obj(Arr(Get(L, "rises"))[0]), "center"));
            const int kinds = 6;
            var layers = new int[kinds][,];
            for (int i = 0; i < kinds; i++) layers[i] = new int[res, res];
            var o = new Vector2(terrain.transform.position.x, terrain.transform.position.z);
            int filled = 0;
            for (int z = 0; z < res; z++)
            for (int x = 0; x < res; x++)
            {
                float nx = (x + 0.5f) / res, nz = (z + 0.5f) / res;
                var p = o + new Vector2(nx * data.size.x, nz * data.size.z);
                int ax = Mathf.Min(ares - 1, (int)(nx * ares)), az = Mathf.Min(ares - 1, (int)(nz * ares));
                float meadow = a[az, ax, 0], forest = Mathf.Clamp01(a[az, ax, 1] + a[az, ax, 4] * 0.6f), path = a[az, ax, 2], yard = a[az, ax, 3];
                float mud = a.GetLength(2) > 5 ? a[az, ax, 5] : 0f, rock = a.GetLength(2) > 6 ? a[az, ax, 6] : 0f;
                if (path > 0.3f || rock > 0.3f || mud > 0.5f || Vector2.Distance(p, hc) < hr + 0.5f) continue;
                float edge = 4f * forest * (1f - forest);                                       // Опушка: переход луг ↔ лес
                float verge = Mathf.InverseLerp(0.04f, 0.14f, path) * (1f - Mathf.InverseLerp(0.22f, 0.3f, path)); // Обочина тропы
                float dOak = Vector2.Distance(p, oak);
                if (dOak < oakMoundR + 0.3f) continue;                                         // Под холмом дуба — не прорастать сквозь мох
                float rc = oakMoundR + 2.5f;
                float ring = Mathf.Abs(dOak - rc) < 2f ? 1f - Mathf.Abs(dOak - rc) / 2f : 0f;    // Кольцо травы у подножия дуба
                float clumpA = Mathf.PerlinNoise(p.x * 0.11f + 5f, p.y * 0.11f + 9f), clumpB = Mathf.PerlinNoise(p.x * 0.09f + 41f, p.y * 0.09f + 3f);
                float[] perM2 =
                {
                    0.08f * meadow + 0.9f * verge + 0.6f * edge + 0.25f * yard + 0.05f * forest + 0.6f * ring, // короткая
                    0.03f * meadow + 0.7f * edge + 0.3f * ring,                                                 // высокая
                    0.06f * forest + 0.15f * edge,                                                              // сухая
                    clumpA > 0.68f ? 0.6f * meadow : 0f,                                                        // жёлтые цветы куртинами
                    clumpB > 0.72f ? 0.45f * meadow : 0f,                                                       // лиловые
                    0.15f * forest,                                                                             // папоротник
                };
                for (int i = 0; i < kinds; i++)
                {
                    float expect = perM2[i] * cell;
                    int count = (int)expect + (rng.NextDouble() < expect - (int)expect ? 1 : 0);
                    if (count > 0) { layers[i][z, x] = count; filled++; }
                }
            }
            for (int i = 0; i < kinds; i++) data.SetDetailLayer(0, 0, i, layers[i]);
            terrain.detailObjectDistance = 70f;
            terrain.detailObjectDensity = 1f;
            EditorUtility.SetDirty(data);
            AssetDatabase.SaveAssets();
            return filled;
        }

        // --- Туман в низинах --------------------------------------------------------------------

        private static int LowlandFog(Transform root, Dictionary<string, object> L)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>("Assets/Prefabs/Isometric3D/World/FogPatch.prefab");
            if (prefab == null) return 0;
            var old = root.Find("FogPatches (низины)");
            if (old != null) Object.DestroyImmediate(old.gameObject);
            var group = new GameObject("FogPatches (низины)").transform;
            group.SetParent(root, false);
            int n = 0;
            void Strip(string key, float extraW, Vector2 height, float density)
            {
                var g = Obj(Get(L, key));
                var pts = Line(Get(g, "pts")); float w = F(Get(g, "width"));
                for (int i = 0; i + 1 < pts.Length; i++)
                {
                    var a = pts[i]; var b = pts[i + 1]; var d = b - a;
                    var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, group);
                    go.name = $"Fog_{key}_{i}";
                    var mid = (a + b) * 0.5f;
                    go.transform.position = new Vector3(mid.x, 0f, mid.y);
                    go.transform.rotation = Quaternion.LookRotation(new Vector3(d.x, 0f, d.y));
                    var so = new SerializedObject(go.GetComponent<FogPatch3D>());
                    so.FindProperty("size").vector2Value = new Vector2(w + extraW, d.magnitude + 2f);
                    so.FindProperty("density").floatValue = density;
                    so.FindProperty("height").vector2Value = height;
                    so.ApplyModifiedPropertiesWithoutUndo();
                    n++;
                }
            }
            Strip("ravine", 2f, new Vector2(0.3f, 3.2f), 22f);  // Заполняет овраг до края
            Strip("river", 6f, new Vector2(0.2f, 1.6f), 18f);   // Низкий туман над рекой и берегом
            return n;
        }

        // --- Посадка на землю и сетка путей -------------------------------------------------------

        private static void Snap(Transform root)
        {
            foreach (var groupName in new[] { "Places", "MinorLandmarks", "Resources", "Trees", "EdgeThicket (за краем)" })
            {
                var g = root.Find(groupName);
                if (g == null) continue;
                foreach (Transform t in g)
                {
                    if (t.name.StartsWith("Root_") || t.name.StartsWith("Bridge_") || t.name.StartsWith("FogWall") || t.name.StartsWith("Fallen_")) continue;
                    var gp = Ground(t.position);
                    if (Mathf.Abs(gp.y - t.position.y) < 4f) t.position = gp;
                }
            }
            foreach (var r in root.GetComponentsInChildren<PatrolRoute3D>(true))
                for (int i = 0; i < r.transform.childCount; i++) { var c = r.transform.GetChild(i); c.position = Ground(c.position); }
        }

        private static void RebakeNavMesh(GameObject root)
        {
            var surface = root.GetComponent<Unity.AI.Navigation.NavMeshSurface>();
            if (surface == null) return;
            surface.BuildNavMesh();
            const string path = "Assets/Scenes/Isometric3D_Z1/NavMesh.asset";
            AssetDatabase.DeleteAsset(path);
            AssetDatabase.CreateAsset(surface.navMeshData, path);
            EditorUtility.SetDirty(surface);
        }
    }
}
