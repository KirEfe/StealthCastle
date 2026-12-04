using System.Collections.Generic;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    // ЗАМОРОЖЕННЫЙ ЧЕРТЁЖ (решение автора 2026-11-30): числа не переносятся в ассеты — Home канон и правится руками, см. docs/08_TECH §6
    /// <summary>
    /// L9.3: дом v5 — дом в пне (HOUSE_STUMP_BRIEF.md; LEVEL_DESIGN_RULES.md, «Дом v5»; схема Concepts/LevelDesign/Home_plan_v5.svg).
    /// Полый пень Ø 12 м: круглая комната Ø 10 м, пол +0,45 м (3 ступени крыльца), стена — 24 сегмента дуги по 15° (внутри — обшивка,
    /// снаружи — кора, срез — годичные кольца), ближняя к камере дуга 135–315° опускается до цоколя 0,64 м (Д19);
    /// обломанный край пня выше крыши — на северо-востоке; шатёр из дранки. Полати 15–75° на 2,6 м (Д26 — скрываются над героиней),
    /// стремянки — действие (Д27, Ladder3D + NavMeshLink); погреб в корнях под северо-западом (Калина); пристройка на востоке —
    /// кабинет Омелы. Ковен — вариант B (WITCHES.md). Участок 30 × 27 м (двор перед домом 7,5 м — правка 2026-11-26).
    /// Координаты — корня (центр участка); пень — от StumpCenter, углы от +X против часовой (90° — север).
    /// interior = false — только наружность (фасад в лесу).
    /// </summary>
    public static class HomeStump3D
    {
        // --- Участок ---------------------------------------------------------------------------
        // Двор круглый (решение автора 2026-11-29): дом круглый, вокруг — кольцевая тропа опушки, и плетень — по кругу (концентрично)
        public const float YardR = 14.5f;                                    // Радиус плетня от центра участка, м
        public const float HalfW = YardR, HalfD = YardR;                     // Описанный квадрат — для старых проверок «вне двора»
        public static readonly Vector2 StumpCenter = new Vector2(2f, 2.5f);  // Чуть севернее середины: перед крыльцом 8 м двора
        public const float GateAngle = 258f;                                 // Калитка — там, где к участку подходит южная тропа опушки
        public static readonly Vector2 GateCenter = new Vector2(Mathf.Cos(GateAngle * Mathf.Deg2Rad), Mathf.Sin(GateAngle * Mathf.Deg2Rad)) * YardR;
        public const float GateWidth = 2f;                                   // Проём: створка 1,55 м открыта внутрь, агенту (радиус 0,5) хватает
        public static readonly Vector2 GateInside = GateCenter * ((YardR - 2.2f) / YardR);
        public static readonly Rect GardenRect = new Rect(-12.5f, -4.5f, 5.5f, 6.5f);  // Внутри круга
        public static readonly Vector2 SpringCenter = new Vector2(-9.5f, 7.5f);       // Колодец (Ветреница)
        public static readonly Vector2 RitualCenter = new Vector2(-6.5f, 6.5f);       // Круг стоячих камней (Д28: не за домом)
        public static readonly Vector2 GraveCenter = new Vector2(-6.5f, 6.5f);
        public static readonly Vector2 BeehiveCenter = new Vector2(-9.5f, -8.5f);

        // --- Пень -------------------------------------------------------------------------------
        public const float RIn = 5f, ROut = 6f, FloorY = 0.45f, WallH = 3.2f, Plinth = 0.64f;
        public const int Segments = 24, Columns = 6;                       // 15° на сегмент, колонки по 2,5°
        public const float LowFrom = 135f, LowTo = 30f;                    // Опускаемая дуга (Д19): ближняя к камере 135–315° и восток до 30° — иначе стена закрывала пристройку
        public const float DoorAngle = 270f, DoorWidth = 1.8f, DoorHeight = 2.2f;
        public const float AnnexAngle = 0f, AnnexDoorWidth = 1.8f, AnnexDoorHeight = 2.1f;
        public const float PolatiFrom = 10f, PolatiTo = 85f, PolatiRIn = 2f, PolatiH = 2.6f;    // Глубина 3 м: с отступом агента 0,5 от краёв остаётся 2 м
        public const float CellarDepth = 2.6f;
        public static readonly Rect CellarLocal = new Rect(-3.0f, -2.6f, 6.6f, 6.6f);  // От центра пня; под серединой комнаты — так его видно сверху (край не прячет земля)
        public static readonly Rect HatchLocal = new Rect(-2.8f, 2.0f, 1.2f, 1.2f);
        public static readonly Rect AnnexLocal = new Rect(5.4f, -2.5f, 4.5f, 5f);    // Пристройка (снаружи), от центра пня

        public static Vector2 P(float angleDeg, float r) => StumpCenter + new Vector2(Mathf.Cos(angleDeg * Mathf.Deg2Rad), Mathf.Sin(angleDeg * Mathf.Deg2Rad)) * r;
        private static Vector3 P3(float a, float r, float y) { var p = P(a, r); return new Vector3(p.x, y, p.y); }
        private static Rect FromStump(Rect r) => new Rect(r.x + StumpCenter.x, r.y + StumpCenter.y, r.width, r.height);
        public static Vector2 DoorCenter => P(DoorAngle, RIn);
        public static Vector2 WakePoint => P(40f, 3.2f);                   // У кровати под полатями
        public static Rect HouseRect => new Rect(StumpCenter.x - ROut, StumpCenter.y - ROut, ROut + AnnexLocal.xMax, ROut * 2f);
        /// <summary>Дыры в земле (координаты корня): только над погребом — пол комнаты выше земли на 0,45</summary>
        public static Rect[] HoleRects => new[] { FromStump(CellarLocal) };
        /// <summary>Дыра в земле (координаты корня): под всей комнатой — когда пол скрыт (героиня в погребе), земля у края не закрывает погреб</summary>
        public static bool InHole(Vector2 p) => (p - StumpCenter).magnitude <= ROut - 0.15f || FromStump(CellarLocal).Contains(p);

        private static int wallLayer, groundLayer;
        private static bool interiorOn;
        /// <summary>Оболочка пня из Blender (Tools/Blender/build_stump_shell.py): вид коры, обломка, корней, шатра; коллайдеры — свои, по колонкам</summary>
        public const string ShellPath = "Assets/Art/Generated/House/Stump/StumpShell.fbx";
        private static GameObject shell;
        private static readonly Dictionary<string, Material> mats = new();

        public class Parts
        {
            public Transform root, gate, gateInside, wake, ritual, house;
            public GameObject bed, chest, board;
        }

        public static Parts Build(Transform root, bool interior = true)
        {
            wallLayer = EditorUtil3D.WallLayer;
            groundLayer = EditorUtil3D.GroundLayer;
            interiorOn = interior;
            mats.Clear();
            shell = AssetDatabase.LoadAssetAtPath<GameObject>(ShellPath);
            var parts = new Parts { root = root };
            BuildFence(root, parts);
            BuildHouse(root, parts);
            BuildYard(root, parts);
            parts.gateInside = Marker(root, "GateInside", GateInside);
            InkAll(root);
            return parts;
        }

        /// <summary>
        /// Чернильный контур (как на арте) — и у собранного здесь: крыльцо, пристройка, труба, мебель, забор, камни.
        /// Вторым материалом Outline3D (у одноматериальных рендереров он рисует весь меш). Без контура: оболочка
        /// (у неё свои копии-контуры), стекло, метки мест и пролога, пол
        /// </summary>
        private static void InkAll(Transform root)
        {
            var ink = InkMaterial();
            var skip = new HashSet<Material> { Glass, Mat("Manor_GhostPlace", new Color(0.75f, 0.85f, 1f)), Mat("Manor_Prologue", new Color(0.9f, 0.7f, 0.25f)) };
            foreach (var r in root.GetComponentsInChildren<MeshRenderer>(true))
            {
                string n = r.gameObject.name;
                // Копии префабов (плетень, калитка, мебель) — контур у них в ассете префаба; правка в сцене дала бы второй контур
                if (WorldInk3D.IsEditablePrefabInstance(r) || r.transform.Find(WorldInk3D.OutlineChild) != null) continue;
                if (n.StartsWith("Shell_") || n == "Visual_Upper" && r.transform.parent != null && r.transform.parent.name.StartsWith("Walls_") || n.StartsWith("Outline") || n.StartsWith("Floor")) continue;
                var ms = r.sharedMaterials;
                if (ms.Length != 1 || ms[0] == null || skip.Contains(ms[0]) || ms[0] == ink || WorldInk3D.HasOwnOutline(r)) continue;
                r.sharedMaterials = new[] { ms[0], ink };
            }
        }

        // --- Материалы (текстуры дома в пне — Assets/Art/Generated/Materials/House) ------------------

        private static Material HouseMat(string name, Color fallback)
        {
            if (mats.TryGetValue(name, out var m)) return m;
            m = AssetDatabase.LoadAssetAtPath<Material>($"Assets/Art/Generated/Materials/House/{name}.mat") ?? Mat("Stump_" + name, fallback);
            mats[name] = m;
            return m;
        }
        private static Material Logs => HouseMat("M_wall_logs_warm", new Color(0.55f, 0.38f, 0.22f));
        private static Material Bark => HouseMat("M_bark_stump", new Color(0.36f, 0.26f, 0.18f));
        private static Material BarkMoss => HouseMat("M_bark_moss", new Color(0.3f, 0.32f, 0.2f));
        private static Material EndGrain => HouseMat("M_end_grain", new Color(0.62f, 0.48f, 0.32f));
        private static Material Planks => HouseMat("M_floor_planks_warm", new Color(0.58f, 0.42f, 0.26f));
        private static Material Shingles => HouseMat("M_roof_shingles_warm", new Color(0.45f, 0.36f, 0.28f));
        private static Material BoardBatten => HouseMat("M_wall_board_batten", new Color(0.5f, 0.38f, 0.26f));
        private static Material StoneM => HouseMat("M_wall_stone", new Color(0.48f, 0.47f, 0.47f));
        private static Material Beam => HouseMat("M_wood_beam", new Color(0.4f, 0.28f, 0.18f));
        private static Material Glass => HouseMat("MI_WindowGlass_House", new Color(0.12f, 0.16f, 0.22f));

        // --- Забор (плетень) ------------------------------------------------------------------------

        private const string FencePrefab = "Assets/Prefabs/Isometric3D/Props/WattleFence.prefab";
        private const string GatePrefab = "Assets/Prefabs/Isometric3D/Props/WattleGate.prefab";

        /// <summary>
        /// Плетень по кругу (WattleFence: звено 1,57 м по X, свой коллайдер и контур) — звенья по хордам, чуть растянуты до
        /// целого числа; в проёме калитки — створка WattleGate, открытая внутрь на петле (коллайдер снят — проход свободен)
        /// </summary>
        private static void BuildFence(Transform root, Parts parts)
        {
            var fence = Group(root, "Fence (плетень по кругу)");
            var seg = AssetDatabase.LoadAssetAtPath<GameObject>(FencePrefab);
            var gate = AssetDatabase.LoadAssetAtPath<GameObject>(GatePrefab);
            const float segLen = 1.57f, gateLeaf = 1.55f;
            float gap = Mathf.Rad2Deg * (GateWidth / YardR);                    // Угловой размер проёма
            float a0 = GateAngle + gap * 0.5f, arc = 360f - gap;
            int n = Mathf.Max(8, Mathf.RoundToInt(arc * Mathf.Deg2Rad * YardR / segLen));
            float step = arc / n;
            for (int i = 0; i < n; i++)
            {
                float t0 = a0 + i * step, t1 = t0 + step, tm = (t0 + t1) * 0.5f;
                var p0 = Polar(t0, YardR); var p1 = Polar(t1, YardR);
                float chord = Vector2.Distance(p0, p1);
                var mid = (p0 + p1) * 0.5f;
                if (seg != null)
                {
                    var go = (GameObject)PrefabUtility.InstantiatePrefab(seg, fence);
                    go.name = $"Плетень {i:00}";
                    go.transform.localPosition = new Vector3(mid.x, 0f, mid.y);
                    go.transform.localRotation = Quaternion.Euler(0f, -(tm + 90f), 0f);   // Локальная X — по касательной
                    go.transform.localScale = new Vector3(chord / segLen, 1f, 1f);
                    SetLayer(go, wallLayer);
                }
                else Wall(fence, $"Fence_{i:00}", mid, new Vector3(chord, 0.9f, 0.2f), WallBlock3D.Style.Wood)
                        .transform.localRotation = Quaternion.Euler(0f, -(tm + 90f), 0f);
            }
            // Столбы калитки и створка, открытая внутрь двора на ~75°
            var gl = Polar(GateAngle - gap * 0.5f, YardR); var gr = Polar(GateAngle + gap * 0.5f, YardR);
            Box(fence, "Столб калитки L", new Vector3(gl.x, 0.75f, gl.y), new Vector3(0.18f, 1.5f, 0.18f), Beam, true).layer = wallLayer;
            Box(fence, "Столб калитки R", new Vector3(gr.x, 0.75f, gr.y), new Vector3(0.18f, 1.5f, 0.18f), Beam, true).layer = wallLayer;
            if (gate != null)
            {
                var hinge = new GameObject("Калитка (петля)").transform;
                hinge.SetParent(fence, false);
                hinge.localPosition = new Vector3(gr.x, 0f, gr.y);
                // Закрытая створка шла бы от правого столба к левому (вдоль касательной), открыта — повёрнута внутрь двора
                hinge.localRotation = Quaternion.Euler(0f, -(GateAngle + 90f) + 180f + 75f, 0f); // +рыскание — по часовой: внутрь двора
                var g = (GameObject)PrefabUtility.InstantiatePrefab(gate, hinge);
                g.name = "Калитка (плетёная, открыта)";
                g.transform.localPosition = new Vector3(gateLeaf * 0.5f + 0.02f, 0f, 0f);
                g.transform.localRotation = Quaternion.identity;
                foreach (var c in g.GetComponentsInChildren<Collider>(true)) c.enabled = false;  // Створка — вид; проход свободен
            }
            parts.gate = Marker(fence, "Gate (калитка)", GateCenter);
            // Маркер смотрит внутрь двора (+Z): триггеры «в лес» / «в дом» ставятся от него по −Z — наружу
            var inward = -GateCenter.normalized;
            parts.gate.localRotation = Quaternion.LookRotation(new Vector3(inward.x, 0f, inward.y));
        }

        private static Vector2 Polar(float deg, float r) => new Vector2(Mathf.Cos(deg * Mathf.Deg2Rad), Mathf.Sin(deg * Mathf.Deg2Rad)) * r;

        private static void SetLayer(GameObject go, int layer)
        {
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
        }

        // --- Дом ---------------------------------------------------------------------------------

        private class Lvl { public Transform root, lowWalls, keep; }

        private static Lvl Level(Transform house, HouseFloors3D floors, string name, float baseY)
        {
            var root = Group(house, name);
            var low = Group(root, "Walls_Low");
            var keep = Group(root, "Walls_Keep");
            floors?.levels.Add(new HouseFloors3D.Level { name = name, baseY = house.parent.position.y + baseY, root = root, lowWalls = low });
            return new Lvl { root = root, lowWalls = low, keep = keep };
        }

        private static void BuildHouse(Transform root, Parts parts)
        {
            var house = Group(root, "House (пень)");
            parts.house = house;
            var floors = interiorOn ? house.gameObject.AddComponent<HouseFloors3D>() : null;
            var cellar = interiorOn ? Level(house, floors, "Cellar (погреб Калины)", FloorY - CellarDepth) : null;
            var f1 = Level(house, floors, "Floor (комната)", FloorY);

            BuildRing(f1);
            BuildAnnex(f1);
            var roof = BuildRoof(house);
            PlaceShell(house, f1, roof);
            BuildPorch(f1.root);
            if (interiorOn)
            {
                Floor(f1.root);
                BuildCellar(cellar);
                var polati = BuildPolati(house);
                BuildRooms(parts, f1.root, polati, cellar.root);
                var c = house.parent.TransformPoint(new Vector3(StumpCenter.x, 0f, StumpCenter.y));
                floors.roof = roof;
                floors.circleCenter = new Vector2(c.x, c.z);
                floors.circleRadius = ROut;
                var a = house.parent.TransformPoint(new Vector3(StumpCenter.x + AnnexLocal.xMin, 0f, StumpCenter.y + AnnexLocal.yMin));
                floors.footprint = new Rect(a.x, a.z, AnnexLocal.width, AnnexLocal.height);
                floors.overheads.Add(new HouseFloors3D.Overhead
                {
                    name = "Полати (Д26)", root = polati, center = new Vector2(c.x, c.z), rMin = PolatiRIn, rMax = RIn,
                    angleFrom = PolatiFrom, angleTo = PolatiTo, deckY = house.parent.position.y + FloorY + PolatiH, level = 1,
                });
            }
            BuildWindows(f1.root, roof);
        }

        /// <summary>Высота обломанного края пня над полом на угле a (северо-восток выше крыши)</summary>
        private static float TopAt(float a)
        {
            float t = Mathf.InverseLerp(-25f, 125f, a > 200f ? a - 360f : a);
            float bump = a > 200f && a < 335f ? 0f : Mathf.Sin(Mathf.Clamp01(t) * Mathf.PI);
            float rag = 0.35f * Mathf.Sin(a * 0.31f) + 0.25f * Mathf.Sin(a * 0.77f + 1.3f);  // Рваный край
            return WallH + Mathf.Max(0f, bump * (3.2f + rag)) + 0.15f * Mathf.Sin(a * 0.5f);
        }

        /// <summary>Нижняя граница проёма (над полом) в колонке на угле a: 0 — стена до пола, иначе — низ перемычки двери (дугой)</summary>
        private static float OpeningAt(float a, float r)
        {
            float Arch(float center, float width, float h)
            {
                float d = Mathf.DeltaAngle(a, center) * Mathf.Deg2Rad * r;
                if (Mathf.Abs(d) > width * 0.5f) return -1f;
                float t = d / (width * 0.5f);
                return h - 0.6f + 0.6f * Mathf.Sqrt(Mathf.Max(0f, 1f - t * t));        // Круглая дверь: верх дугой
            }
            float door = Arch(DoorAngle, DoorWidth, DoorHeight);
            if (door > 0f) return door;
            return Arch(AnnexAngle, AnnexDoorWidth, AnnexDoorHeight);
        }

        /// <summary>Кольцо стены: 24 сегмента по 15°; в каждом — Visual_Base (до цоколя) и Visual_Upper (выше), коллайдеры по колонкам</summary>
        private static void BuildRing(Lvl f1)
        {
            for (int s = 0; s < Segments; s++)
            {
                float a0 = s * 360f / Segments, a1 = a0 + 360f / Segments, mid = (a0 + a1) * 0.5f;
                bool low = Mathf.Repeat(mid - LowFrom, 360f) < Mathf.Repeat(LowTo - LowFrom, 360f);
                var seg = new GameObject($"Ring_{s:00} ({mid:0}°)") { layer = wallLayer };
                seg.transform.SetParent(low ? f1.lowWalls : f1.keep, false);
                var baseB = new MeshBuilder(); var upB = new MeshBuilder();
                for (int c = 0; c < Columns; c++)
                {
                    float c0 = a0 + c * (a1 - a0) / Columns, c1 = c0 + (a1 - a0) / Columns, cm = (c0 + c1) * 0.5f;
                    float open = OpeningAt(cm, RIn + 0.5f);
                    float top = TopAt(cm), plinthTop = Plinth;
                    // Снаружи кора уходит в землю (от 0), внутри обшивка — от пола; низ колонки в проёме — перемычка
                    float yOut0 = open > 0f ? FloorY + open : 0f, yIn0 = open > 0f ? FloorY + open : FloorY;
                    float split = FloorY + plinthTop;
                    if (open > 0f)
                    {
                        upB.Column(c0, c1, FloorY + open, FloorY + open, FloorY + top, true, true);
                    }
                    else
                    {
                        baseB.Column(c0, c1, yIn0, yOut0, split, false, false);
                        baseB.Cap(c0, c1, split, EndGrainSub);                              // Срез цоколя — видна кромка, когда верх опущен
                        upB.Column(c0, c1, split, split, FloorY + top, true, false);
                        var col = new GameObject($"Col_{c}") { layer = wallLayer };
                        col.transform.SetParent(seg.transform, false);
                        var cp = P(cm, (RIn + ROut) * 0.5f);
                        col.transform.localPosition = new Vector3(cp.x, (FloorY + top) * 0.5f, cp.y);
                        col.transform.localRotation = Quaternion.Euler(0f, 90f - cm, 0f);
                        var box = col.AddComponent<BoxCollider>();
                        box.size = new Vector3(2f * Mathf.PI * (RIn + ROut) * 0.5f / (Segments * Columns) + 0.05f, FloorY + top, ROut - RIn);
                    }
                    if (open > 0f)
                    {
                        // Над проёмом — коллайдер перемычки не нужен (выше головы); косяки — по краям соседних колонок
                    }
                }
                if (shell != null) continue;                                            // Вид — моделью оболочки (PlaceShell)
                Visual(seg.transform, "Visual_Base", baseB.Build($"Ring_{s}_Base"), new[] { Logs, low ? BarkMoss : Bark, EndGrain });
                Visual(seg.transform, "Visual_Upper", upB.Build($"Ring_{s}_Upper"), new[] { Logs, Bark, EndGrain });
            }
        }

        private const int LogsSub = 0, BarkSub = 1, EndGrainSub = 2;

        /// <summary>Сетка дуги: колонки между RIn и ROut, подсетки 0 — обшивка внутри, 1 — кора снаружи, 2 — срез (годичные кольца)</summary>
        private class MeshBuilder
        {
            private readonly List<Vector3> v = new(); private readonly List<Vector2> uv = new();
            private readonly List<int>[] t = { new(), new(), new() };

            private void Quad(int sub, Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector2 ua, Vector2 ub, Vector2 uc, Vector2 ud)
            {
                int i = v.Count;
                v.AddRange(new[] { a, b, c, d }); uv.AddRange(new[] { ua, ub, uc, ud });
                t[sub].AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
            }

            private static Vector3 At(float a, float r, float y) => P3(a, r, y);

            /// <summary>Колонка от угла c0 до c1: обшивка (yIn0…y1) и кора (yOut0…y1), верх-срез (top), низ-перемычка (bottom)</summary>
            public void Column(float c0, float c1, float yIn0, float yOut0, float y1, bool top, bool bottom)
            {
                float u0i = c0 * Mathf.Deg2Rad * RIn / 2f, u1i = c1 * Mathf.Deg2Rad * RIn / 2f;
                float u0o = c0 * Mathf.Deg2Rad * ROut / 2f, u1o = c1 * Mathf.Deg2Rad * ROut / 2f;
                // Внутри: лицо к центру (смотрит внутрь) — обход по часовой, если смотреть из центра
                Quad(LogsSub, At(c1, RIn, yIn0), At(c1, RIn, y1), At(c0, RIn, y1), At(c0, RIn, yIn0),
                    new Vector2(u1i, yIn0 / 2f), new Vector2(u1i, y1 / 2f), new Vector2(u0i, y1 / 2f), new Vector2(u0i, yIn0 / 2f));
                // Снаружи: лицо наружу
                Quad(BarkSub, At(c0, ROut, yOut0), At(c0, ROut, y1), At(c1, ROut, y1), At(c1, ROut, yOut0),
                    new Vector2(u0o, yOut0 / 2f), new Vector2(u0o, y1 / 2f), new Vector2(u1o, y1 / 2f), new Vector2(u1o, yOut0 / 2f));
                if (top)
                {
                    Cap(c0, c1, y1, EndGrainSub);
                    // Торцы колонки (срез): у соседей разная высота рваного края — без торцов сквозь край видно насквозь
                    float y0 = Mathf.Min(yIn0, yOut0);
                    Quad(EndGrainSub, At(c0, RIn, y0), At(c0, RIn, y1), At(c0, ROut, y1), At(c0, ROut, y0),
                        new Vector2(0f, y0 / 2f), new Vector2(0f, y1 / 2f), new Vector2(0.5f, y1 / 2f), new Vector2(0.5f, y0 / 2f));
                    Quad(EndGrainSub, At(c1, ROut, y0), At(c1, ROut, y1), At(c1, RIn, y1), At(c1, RIn, y0),
                        new Vector2(0f, y0 / 2f), new Vector2(0f, y1 / 2f), new Vector2(0.5f, y1 / 2f), new Vector2(0.5f, y0 / 2f));
                }
                if (bottom) // Низ перемычки над проёмом — смотрит вниз
                    Quad(EndGrainSub, At(c0, RIn, yIn0), At(c0, ROut, yIn0), At(c1, ROut, yIn0), At(c1, RIn, yIn0),
                        Vector2.zero, new Vector2(0.5f, 0f), new Vector2(0.5f, 0.1f), new Vector2(0f, 0.1f));
            }

            /// <summary>Горизонтальный срез кольца на высоте y (смотрит вверх); UV — по плану, кольца среза — от центра</summary>
            public void Cap(float c0, float c1, float y, int sub)
            {
                Vector2 U(float a, float r) { var p = new Vector2(Mathf.Cos(a * Mathf.Deg2Rad), Mathf.Sin(a * Mathf.Deg2Rad)) * r / (ROut * 2f); return p + Vector2.one * 0.5f; }
                Quad(sub, At(c0, RIn, y), At(c1, RIn, y), At(c1, ROut, y), At(c0, ROut, y), U(c0, RIn), U(c1, RIn), U(c1, ROut), U(c0, ROut)); // Сверху — по часовой
            }

            public Mesh Build(string name)
            {
                var m = new Mesh { name = name };
                m.SetVertices(v); m.SetUVs(0, uv);
                m.subMeshCount = 3;
                for (int i = 0; i < 3; i++) m.SetTriangles(t[i], i);
                m.RecalculateNormals(); m.RecalculateBounds();
                return m;
            }
        }

        private static void Visual(Transform parent, string name, Mesh mesh, Material[] m)
        {
            var go = new GameObject(name) { layer = wallLayer };
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterials = m;
        }

        /// <summary>
        /// Сетка пола комнаты: клетки 0,5 м внутри круга; проём люка вырезан ТОЧНО по HatchLocal (клетка на краю режется
        /// на полосы) — раньше выпадали целые клетки, проём выходил 1,0 × 1,5 м против крышки 1,2 × 1,2 и у крышки зияла щель
        /// </summary>
        public static Mesh FloorMesh()
        {
            var v = new List<Vector3>(); var uv = new List<Vector2>(); var t = new List<int>();
            const float cell = 0.5f;
            var h = HatchLocal;
            void Quad(float x0, float z0, float x1, float z1)
            {
                if (x1 - x0 < 1e-4f || z1 - z0 < 1e-4f) return;
                int i = v.Count;
                foreach (var q in new[] { new Vector2(x0, z0), new Vector2(x0, z1), new Vector2(x1, z1), new Vector2(x1, z0) })
                {
                    var w = StumpCenter + q;
                    v.Add(new Vector3(w.x, FloorY, w.y)); uv.Add(q / 2f);
                }
                t.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
            }
            for (float x = -RIn - 0.25f; x < RIn + 0.25f; x += cell)
            for (float z = -RIn - 0.25f; z < RIn + 0.25f; z += cell)
            {
                var c = new Vector2(x + cell * 0.5f, z + cell * 0.5f);
                if (c.magnitude > RIn + 0.3f) continue;
                float x1 = x + cell, z1 = z + cell;
                if (x1 <= h.xMin || x >= h.xMax || z1 <= h.yMin || z >= h.yMax) { Quad(x, z, x1, z1); continue; }
                // Клетка минус проём: полоса снизу, сверху и два куска по бокам
                Quad(x, z, x1, Mathf.Max(z, h.yMin));
                Quad(x, Mathf.Min(z1, h.yMax), x1, z1);
                float mz0 = Mathf.Max(z, h.yMin), mz1 = Mathf.Min(z1, h.yMax);
                Quad(x, mz0, Mathf.Max(x, h.xMin), mz1);
                Quad(Mathf.Min(x1, h.xMax), mz0, x1, mz1);
            }
            var mesh = new Mesh { name = "Stump_Floor", indexFormat = UnityEngine.Rendering.IndexFormat.UInt32 };
            mesh.SetVertices(v); mesh.SetUVs(0, uv); mesh.SetTriangles(t, 0);
            mesh.RecalculateNormals(); mesh.RecalculateBounds();
            return mesh;
        }

        /// <summary>Пол комнаты: сетка 0,5 м внутри круга, без люка в погреб; слой Ground</summary>
        private static void Floor(Transform parent)
        {
            var mesh = FloorMesh();
            var go = new GameObject("Floor (пол комнаты)") { layer = groundLayer };
            go.transform.SetParent(parent, false);
            go.AddComponent<MeshFilter>().sharedMesh = mesh;
            go.AddComponent<MeshRenderer>().sharedMaterial = Planks;
            go.AddComponent<MeshCollider>().sharedMesh = mesh;
            // Пороги в проёмах (толщина коры 1 м)
            foreach (var (a, w) in new[] { (DoorAngle, DoorWidth), (AnnexAngle, AnnexDoorWidth) })
            {
                var p = P(a, (RIn + ROut) * 0.5f);
                // Чуть ниже пола (6 мм): порог перекрывает пол комнаты, пристройки и крыльца — на одной высоте поверхности мерцали
                var th = Box(parent, $"Порог {a:0}°", new Vector3(p.x, FloorY - 0.106f, p.y), new Vector3(w + 0.2f, 0.2f, ROut - RIn + 0.3f), Planks, true);
                th.transform.localRotation = Quaternion.Euler(0f, 90f - a, 0f);
                th.layer = groundLayer;
            }
            // Рамки у люка нет (решение автора 2026-11-30: выбивалась) — проём закрывает крышка CellarHatch3D
        }

        private static void BuildPorch(Transform parent)
        {
            // Настил на корнях у двери + 3 ступени по 0,15 (ниже ступени агента 0,75 — пандус не нужен)
            var o = P(DoorAngle, ROut);
            float deckTop = FloorY - 0.012f;                                                   // Ниже порога — без мерцания на стыке
            var deck = Box(parent, "Крыльцо (настил на корнях)", new Vector3(o.x, deckTop - 0.1f, o.y - 0.7f), new Vector3(3f, 0.2f, 1.6f), Planks, true);
            deck.layer = groundLayer;
            for (int i = 0; i < 2; i++)
            {
                // Ступени — только вид: ходят по склону под ними (у ступени-коробки капсула упиралась в торец)
                float top = FloorY - 0.15f * (i + 1);
                Box(parent, $"Ступень {i + 1}", new Vector3(o.x, top * 0.5f, o.y - 1.6f - i * 0.4f), new Vector3(2.6f - i * 0.2f, top, 0.4f), Planks, false);
            }
            // Единый склон-коллайдер от кромки настила до земли: 0,44 м на 1 м — ~24° (предел ходьбы 28–30°)
            var a0 = new Vector3(o.x, deckTop, o.y - 1.5f);
            var a1 = new Vector3(o.x, 0f, o.y - 2.5f);
            var dir = (a1 - a0).normalized;
            var rot = Quaternion.LookRotation(dir);
            float len = Vector3.Distance(a0, a1) + 0.3f;                                        // + запас в землю
            var ramp = new GameObject("Крыльцо: склон вместо ступеней (коллайдер)") { layer = groundLayer };
            ramp.transform.SetParent(parent, false);
            ramp.transform.localRotation = rot;
            ramp.transform.localPosition = a0 + dir * (len * 0.5f) - rot * Vector3.up * 0.05f;
            ramp.AddComponent<BoxCollider>().size = new Vector3(2.6f, 0.1f, len);
            // Корни брусками — только если нет модели оболочки (в ней свои корни)
            for (int i = 0; i < (shell == null ? 6 : 0); i++)
            {
                float a = 200f + i * 28f;
                var r0 = P(a, ROut - 0.3f); var r1 = P(a + 6f, ROut + 2.2f);
                var root = Box(parent, $"Корень {i}", new Vector3((r0.x + r1.x) * 0.5f, 0.15f, (r0.y + r1.y) * 0.5f), new Vector3(0.55f, 0.35f, Vector2.Distance(r0, r1)), BarkMoss, false);
                root.transform.localRotation = Quaternion.LookRotation(new Vector3(r1.x - r0.x, -0.25f, r1.y - r0.y));
            }
        }

        // --- Крыша, труба, окна ------------------------------------------------------------------------

        private static Transform BuildRoof(Transform house)
        {
            var roof = Group(house, "Roof");
            // Шатёр из дранки, смещён к фасаду (к югу); за ним на северо-востоке — обломанный край пня
            var apex = new Vector3(StumpCenter.x, FloorY + 8f, StumpCenter.y - 0.8f);
            float baseY = FloorY + WallH - 0.1f, r = ROut + 0.5f;
            var v = new List<Vector3>(); var uv = new List<Vector2>(); var t = new List<int>();
            const int n = 32;
            for (int i = 0; i < n; i++)
            {
                float a0 = i * 360f / n, a1 = (i + 1) * 360f / n;
                var b0 = P3(a0, r, baseY + 0.25f * Mathf.Sin(a0 * 0.09f)); var b1 = P3(a1, r, baseY + 0.25f * Mathf.Sin(a1 * 0.09f));
                var m0 = Vector3.Lerp(b0, apex, 0.55f) + Vector3.down * 0.35f; var m1 = Vector3.Lerp(b1, apex, 0.55f) + Vector3.down * 0.35f; // Прогиб ската
                int k = v.Count;
                float u0 = a0 / 360f * 2f * Mathf.PI * r / 2f, u1 = a1 / 360f * 2f * Mathf.PI * r / 2f;
                v.AddRange(new[] { b0, b1, m1, m0, apex });
                uv.AddRange(new[] { new Vector2(u0, 0f), new Vector2(u1, 0f), new Vector2(u1 * 0.5f, 2.2f), new Vector2(u0 * 0.5f, 2.2f), new Vector2((u0 + u1) * 0.25f, 4f) });
                t.AddRange(new[] { k, k + 3, k + 2, k, k + 2, k + 1, k + 3, k + 4, k + 2 });
            }
            if (shell == null) // Шатёр-конус — только без модели оболочки
            {
                var mesh = new Mesh { name = "Stump_Roof" };
                mesh.SetVertices(v); mesh.SetUVs(0, uv); mesh.SetTriangles(t, 0);
                mesh.RecalculateNormals(); mesh.RecalculateBounds();
                var go = new GameObject("Шатёр (дранка)");
                go.transform.SetParent(roof, false);
                go.AddComponent<MeshFilter>().sharedMesh = mesh;
                go.AddComponent<MeshRenderer>().sharedMaterial = Shingles;
            }
            // Кривая жестяная труба — от камина по стене вверх, над краем пня
            var pipeMat = Mat("Stump_Pipe", new Color(0.32f, 0.3f, 0.34f));
            var pts = new[] { P3(95f, RIn - 0.4f, FloorY + WallH), P3(88f, RIn - 0.2f, FloorY + 6.2f), P3(78f, RIn + 0.3f, FloorY + 7.6f), P3(70f, RIn + 0.6f, FloorY + 8.8f) };
            for (int i = 0; i + 1 < pts.Length; i++)
            {
                var a = pts[i]; var b = pts[i + 1];
                var pipe = Box(roof, $"Труба {i}", (a + b) * 0.5f, new Vector3(0.45f, Vector3.Distance(a, b) * 0.5f + 0.1f, 0.45f), pipeMat, false, PrimitiveType.Cylinder);
                pipe.transform.localRotation = Quaternion.FromToRotation(Vector3.up, b - a);
            }
            Box(roof, "Колпак трубы", pts[3] + Vector3.up * 0.3f, new Vector3(0.7f, 0.4f, 0.7f), pipeMat, false, PrimitiveType.Cylinder);
            // Односкатная крыша пристройки: от пня (выше) к востоку
            var ar = FromStump(AnnexLocal);
            var lean = Box(roof, "Крыша пристройки (односкатная)", new Vector3(ar.center.x + 0.3f, FloorY + 2.95f, ar.center.y), new Vector3(ar.width + 0.9f, 0.15f, ar.height + 0.6f), Shingles, false);
            lean.transform.localRotation = Quaternion.Euler(0f, 0f, -Mathf.Atan2(0.6f, ar.width) * Mathf.Rad2Deg);
            return roof;
        }

        /// <summary>
        /// Модель оболочки: ближняя дуга — в опускаемые стены (верх зовётся Visual_Upper — его прячет HouseFloors3D, Д19),
        /// дальняя — в постоянные, корни — всегда видны, шатёр — в крышу (скрыт внутри, Д9). Материалы — по именам слотов из Blender.
        /// FBX повёрнут на 180° вокруг вертикали (оси Blender → Unity) — ставим с поворотом
        /// </summary>
        private static void PlaceShell(Transform house, Lvl f1, Transform roof)
        {
            if (shell == null) return;
            var slot = new Dictionary<string, Material>
            {
                ["Bark"] = Bark, ["BarkMoss"] = BarkMoss, ["Logs"] = Logs, ["EndGrain"] = EndGrain, ["Heartwood"] = Planks,
                ["Trim"] = HouseMat("M_trim_carved", new Color(0.45f, 0.3f, 0.18f)), ["Roof"] = Shingles, ["RoofMoss"] = BarkMoss, ["Glass"] = Glass,
                ["Fungus"] = Mat("Stump_Fungus", new Color(0.66f, 0.44f, 0.26f)),
            };
            var copy = Object.Instantiate(shell);
            var parts = new List<Transform>();
            var outlines = new List<Transform>();
            foreach (Transform c in copy.transform) (c.name.EndsWith("_Outline") ? outlines : parts).Add(c);
            var placed = new Dictionary<string, Transform>();
            foreach (var c in parts)
            {
                string n = c.name;
                placed[n] = c;
                Transform parent = n.StartsWith("Ring_Near") ? f1.lowWalls : n.StartsWith("Ring_Far") ? f1.keep : n == "Roof" ? roof : f1.root; // Корни — с этажом: в погребе скрыты
                c.SetParent(parent, false);
                c.localPosition = new Vector3(StumpCenter.x, 0f, StumpCenter.y);
                c.localRotation = Quaternion.Euler(0f, 180f, 0f);
                c.localScale = Vector3.one;
                c.name = n == "Ring_Near_Upper" ? "Visual_Upper" : "Shell_" + n;
                c.gameObject.layer = n == "Roof" ? 0 : wallLayer;
                var r = c.GetComponent<Renderer>();
                if (r == null) continue;
                var ms = r.sharedMaterials;
                for (int i = 0; i < ms.Length; i++)
                    if (ms[i] != null && slot.TryGetValue(ms[i].name, out var m)) ms[i] = m;
                r.sharedMaterials = ms;
            }
            // Контур, как чернила на арте: копия части дочерним объектом — прячется вместе с ней (Д9, Д19)
            var ink = InkMaterial();
            foreach (var o in outlines)
            {
                if (!placed.TryGetValue(o.name.Substring(0, o.name.Length - "_Outline".Length), out var part)) continue;
                o.SetParent(part, false);
                o.localPosition = Vector3.zero; o.localRotation = Quaternion.identity; o.localScale = Vector3.one;
                o.name = "Outline (контур)";
                o.gameObject.layer = part.gameObject.layer;
                var r = o.GetComponent<Renderer>();
                if (r == null) continue;
                r.sharedMaterial = ink;
                r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            }
            Object.DestroyImmediate(copy);
        }

        /// <summary>Материал контура дома (чернила): шейдер Outline3D, как у персонажей; цвет и толщина — в инспекторе. Создаётся один раз</summary>
        public static Material InkMaterial()
        {
            const string path = "Assets/Art/Generated/Materials/House/M_outline_ink.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(Shader.Find("StealthCastle/Outline3D"));
            m.SetColor("_Color", new Color(0.13f, 0.08f, 0.05f));   // Тёмно-коричневые чернила, как на арте (не чёрные)
            m.SetFloat("_Width", 0.045f);                            // ~4–5 px на 1080p с камеры 15 м
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        private static void BuildWindows(Transform f1, Transform roof)
        {
            // Окна сестёр (Д14) — на видимых фасадах; стекло насквозь через кору, ночью его зажигает WindowGlow3D
            foreach (var (a, who) in new[] { (200f, "Земляника — рассада"), (240f, "Рябина — комната") })
            {
                var p = P(a, (RIn + ROut) * 0.5f);
                if (shell != null) // Стекло и рамы — в модели оболочки; здесь только метка
                {
                    var mk = Marker(f1, $"Window ({who})", p);
                    mk.localPosition = new Vector3(p.x, FloorY + 1.7f, p.y);
                    Mark(mk.gameObject, LevelMarker3D.Kind.Window, 0, $"Окно: {who} (Д14)");
                    continue;
                }
                var g = Box(f1, $"Window ({who})", new Vector3(p.x, FloorY + 1.7f, p.y), new Vector3(0.9f, 1.2f, ROut - RIn + 0.06f), Glass, false);
                g.transform.localRotation = Quaternion.Euler(0f, 90f - a, 0f);
                Mark(g, LevelMarker3D.Kind.Window, 0, $"Окно: {who} (Д14)");
            }
            var vent = P(150f, ROut + 0.02f);
            var v = Box(f1, "Window (Калина — продух погреба)", new Vector3(vent.x, 0.22f, vent.y), new Vector3(0.6f, 0.25f, 0.06f), Glass, false);
            v.transform.localRotation = Quaternion.Euler(0f, 90f - 150f, 0f);
            Mark(v, LevelMarker3D.Kind.Window, 0, "Продух погреба: холодный свет, когда Калина дома (Д14)");
            // Слуховое окно в шатре — к камере (юго-запад): полати Ветреницы
            var d = P(225f, 3.6f);
            if (shell != null)
            {
                var mk = Marker(roof, "Window (Ветреница — слуховое окно)", d);
                mk.localPosition = new Vector3(d.x, FloorY + 5.6f, d.y);
                Mark(mk.gameObject, LevelMarker3D.Kind.Window, 0, "Слуховое окно: полати Ветреницы (Д14)");
                return;
            }
            var dorm = Box(roof, "Слуховое окно (Ветреница — полати)", new Vector3(d.x, FloorY + 5.6f, d.y), new Vector3(1.1f, 0.9f, 0.9f), Shingles, false);
            dorm.transform.localRotation = Quaternion.Euler(0f, 45f, 0f);
            var dg = Box(roof, "Window (Ветреница — слуховое окно)", new Vector3(d.x, FloorY + 5.55f, d.y) + new Vector3(-0.33f, 0f, -0.33f), new Vector3(0.7f, 0.6f, 0.06f), Glass, false);
            dg.transform.localRotation = Quaternion.Euler(0f, 45f, 0f);
            Mark(dg, LevelMarker3D.Kind.Window, 0, "Слуховое окно: полати Ветреницы (Д14)");
        }

        // --- Пристройка: кабинет Омелы ----------------------------------------------------------------

        private static void BuildAnnex(Lvl f1)
        {
            var r = FromStump(AnnexLocal);
            const float h = 2.8f, th = 0.25f;
            if (interiorOn)
            {
                var floor = Box(f1.root, "Пол пристройки", new Vector3(r.center.x, FloorY - 0.103f, r.center.y), new Vector3(r.width, 0.2f, r.height), Planks, true); // На 3 мм ниже пола комнаты
                floor.layer = groundLayer;
            }
            BoxWall(f1.lowWalls, "Annex_S", new Vector3(r.center.x, FloorY, r.yMin), new Vector3(r.width, h, th));
            BoxWall(f1.keep, "Annex_N", new Vector3(r.center.x, FloorY, r.yMax), new Vector3(r.width, h, th));
            BoxWall(f1.keep, "Annex_E", new Vector3(r.xMax, FloorY, r.center.y), new Vector3(th, h, r.height));
            // Камни под углами
            foreach (var c in new[] { new Vector2(r.xMax, r.yMin), new Vector2(r.xMax, r.yMax) })
                Box(f1.keep, "Камень под углом", new Vector3(c.x, 0.2f, c.y), new Vector3(0.7f, 0.5f, 0.7f), StoneM, false);
            // Окно на юг (к камере): свет в кабинете Омелы — знак финала
            var w = Box(f1.root, "Window (Омела — кабинет в пристройке)", new Vector3(r.center.x + 0.6f, FloorY + 1.6f, r.yMin - 0.15f), new Vector3(1f, 1f, 0.06f), Glass, false);
            Mark(w, LevelMarker3D.Kind.Window, 0, "Окно пристройки: кабинет Омелы, горит в финале (Д14)");
        }

        /// <summary>Стена пристройки: коллайдер на родителе, вид — Visual_Base (до цоколя) и Visual_Upper; доска с нащельником, UV в метрах</summary>
        private static void BoxWall(Transform parent, string name, Vector3 floorPos, Vector3 size)
        {
            var go = new GameObject(name) { layer = wallLayer };
            go.transform.SetParent(parent, false);
            go.transform.localPosition = floorPos;
            var col = go.AddComponent<BoxCollider>();
            col.center = new Vector3(0f, size.y * 0.5f, 0f); col.size = size;
            var b = new GameObject("Visual_Base") { layer = wallLayer };
            b.transform.SetParent(go.transform, false);
            b.AddComponent<MeshFilter>().sharedMesh = BoxMesh(new Vector3(size.x, Plinth, size.z), Plinth * 0.5f);
            b.AddComponent<MeshRenderer>().sharedMaterial = BoardBatten;
            var u = new GameObject("Visual_Upper") { layer = wallLayer };
            u.transform.SetParent(go.transform, false);
            u.AddComponent<MeshFilter>().sharedMesh = BoxMesh(new Vector3(size.x, size.y - Plinth, size.z), Plinth + (size.y - Plinth) * 0.5f);
            u.AddComponent<MeshRenderer>().sharedMaterial = BoardBatten;
        }

        /// <summary>Коробка с UV в метрах (/2), центр по высоте — cy</summary>
        private static Mesh BoxMesh(Vector3 s, float cy)
        {
            var v = new List<Vector3>(); var uv = new List<Vector2>(); var t = new List<int>();
            Vector3 h = s * 0.5f;
            void F(Vector3 n, Vector3 u, Vector3 w, float du, float dw)
            {
                int i = v.Count;
                var c = new Vector3(0f, cy, 0f) + Vector3.Scale(n, h);
                v.AddRange(new[] { c - u * du * 0.5f - w * dw * 0.5f, c - u * du * 0.5f + w * dw * 0.5f, c + u * du * 0.5f + w * dw * 0.5f, c + u * du * 0.5f - w * dw * 0.5f });
                uv.AddRange(new[] { Vector2.zero, new Vector2(0f, dw / 2f), new Vector2(du / 2f, dw / 2f), new Vector2(du / 2f, 0f) });
                t.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
            }
            F(Vector3.back, Vector3.right, Vector3.up, s.x, s.y); F(Vector3.forward, Vector3.left, Vector3.up, s.x, s.y);
            F(Vector3.left, Vector3.back, Vector3.up, s.z, s.y); F(Vector3.right, Vector3.forward, Vector3.up, s.z, s.y);
            F(Vector3.up, Vector3.right, Vector3.forward, s.x, s.z); F(Vector3.down, Vector3.right, Vector3.back, s.x, s.z);
            var m = new Mesh { name = "Annex_Wall" };
            m.SetVertices(v); m.SetUVs(0, uv); m.SetTriangles(t, 0);
            m.RecalculateNormals(); m.RecalculateBounds();
            return m;
        }

        // --- Полати и погреб ---------------------------------------------------------------------------

        private static Transform BuildPolati(Transform house)
        {
            var g = Group(house, "Polati (полати, Д26)");
            float y = FloorY + PolatiH;
            var v = new List<Vector3>(); var uv = new List<Vector2>(); var t = new List<int>();
            const int n = 16;
            for (int i = 0; i < n; i++)
            {
                float a0 = Mathf.Lerp(PolatiFrom, PolatiTo, i / (float)n), a1 = Mathf.Lerp(PolatiFrom, PolatiTo, (i + 1) / (float)n);
                foreach (var (yy, up) in new[] { (y, true), (y - 0.15f, false) })
                {
                    int k = v.Count;
                    var q = new[] { P3(a0, PolatiRIn, yy), P3(a0, RIn + 0.05f, yy), P3(a1, RIn + 0.05f, yy), P3(a1, PolatiRIn, yy) };
                    v.AddRange(q);
                    foreach (var p in q) uv.Add(new Vector2(p.x, p.z) / 2f);
                    t.AddRange(up ? new[] { k, k + 2, k + 1, k, k + 3, k + 2 } : new[] { k, k + 1, k + 2, k, k + 2, k + 3 });
                }
                int e = v.Count; // Кромка к комнате
                v.AddRange(new[] { P3(a0, PolatiRIn, y - 0.15f), P3(a0, PolatiRIn, y), P3(a1, PolatiRIn, y), P3(a1, PolatiRIn, y - 0.15f) });
                uv.AddRange(new[] { Vector2.zero, new Vector2(0f, 0.1f), new Vector2(0.5f, 0.1f), new Vector2(0.5f, 0f) });
                t.AddRange(new[] { e, e + 2, e + 1, e, e + 3, e + 2 });
            }
            var mesh = new Mesh { name = "Polati" };
            mesh.SetVertices(v); mesh.SetUVs(0, uv); mesh.SetTriangles(t, 0);
            mesh.RecalculateNormals(); mesh.RecalculateBounds();
            var deck = new GameObject("Настил") { layer = groundLayer };
            deck.transform.SetParent(g, false);
            deck.AddComponent<MeshFilter>().sharedMesh = mesh;
            deck.AddComponent<MeshRenderer>().sharedMaterial = Planks;
            deck.AddComponent<MeshCollider>().sharedMesh = mesh;
            // Перила по внутренней дуге и торцам; проём у стремянки (55–65°)
            for (float a = PolatiFrom; a < PolatiTo - 0.1f; a += 5f)
            {
                float m = a + 2.5f;
                if (m > 54f && m < 66f) continue;
                var p = P(m, PolatiRIn + 0.08f);
                var rail = Box(g, "Перила", new Vector3(p.x, y + 0.5f, p.y), new Vector3(PolatiRIn * 5f * Mathf.Deg2Rad + 0.03f, 1f, 0.08f), Beam, false);
                rail.transform.localRotation = Quaternion.Euler(0f, 90f - m, 0f); // Вид: с края не шагнуть и так (GroundFollow3D), а коллайдер съедал полати
            }
            foreach (float a in new[] { PolatiFrom, PolatiTo })
            {
                var p = P(a, (PolatiRIn + RIn) * 0.5f);
                var rail = Box(g, "Перила торца", new Vector3(p.x, y + 0.5f, p.y), new Vector3(RIn - PolatiRIn, 1f, 0.08f), Beam, false);
                rail.transform.localRotation = Quaternion.Euler(0f, -a, 0f);
            }
            // Столбы под настилом
            foreach (float a in new[] { PolatiFrom + 2f, (PolatiFrom + PolatiTo) * 0.5f, PolatiTo - 2f })
                Box(g, "Столб полатей", P3(a, PolatiRIn + 0.15f, FloorY + PolatiH * 0.5f), new Vector3(0.2f, PolatiH, 0.2f), Beam, true).layer = wallLayer;
            return g;
        }

        private static void BuildCellar(Lvl cellar)
        {
            var r = FromStump(CellarLocal);
            float y = FloorY - CellarDepth, h = CellarDepth - 0.05f;
            var floor = Box(cellar.root, "Пол погреба", new Vector3(r.center.x, y - 0.15f, r.center.y), new Vector3(r.width, 0.3f, r.height), StoneM, true);
            floor.layer = groundLayer;
            // Стены погреба — камень и корни; ближние (юг, запад) опускаются (Д19)
            foreach (var (name, low, pos, size) in new[]
            {
                ("Cellar_S", true, new Vector3(r.center.x, y, r.yMin), new Vector3(r.width + 0.4f, h, 0.3f)),
                ("Cellar_W", true, new Vector3(r.xMin, y, r.center.y), new Vector3(0.3f, h, r.height)),
                ("Cellar_N", false, new Vector3(r.center.x, y, r.yMax), new Vector3(r.width + 0.4f, h, 0.3f)),
                ("Cellar_E", false, new Vector3(r.xMax, y, r.center.y), new Vector3(0.3f, h, r.height)),
            })
            {
                var go = new GameObject(name) { layer = wallLayer };
                go.transform.SetParent(low ? cellar.lowWalls : cellar.keep, false);
                go.transform.localPosition = pos;
                var col = go.AddComponent<BoxCollider>(); col.center = new Vector3(0f, size.y * 0.5f, 0f); col.size = size;
                var vis = new GameObject("Visual_Upper") { layer = wallLayer };
                vis.transform.SetParent(go.transform, false);
                vis.AddComponent<MeshFilter>().sharedMesh = BoxMesh(size, size.y * 0.5f);
                vis.AddComponent<MeshRenderer>().sharedMaterial = StoneM;
            }
        }

        // --- Места, станки, пролог ------------------------------------------------------------------------

        private static void BuildRooms(Parts parts, Transform f1, Transform polati, Transform cellar)
        {
            var wood = Beam; var stone = StoneM;
            var cloth = Mat("Manor_Cloth", new Color(0.55f, 0.28f, 0.26f));
            var paper = Mat("Manor_Paper", new Color(0.85f, 0.8f, 0.68f));
            float y = FloorY, yp = FloorY + PolatiH, yc = FloorY - CellarDepth;

            Room(f1, "Комната (круг)", P(0f, 0f), y);
            Room(f1, "Кабинет Омелы (пристройка)", StumpCenter + AnnexLocal.center + new Vector2(0.5f, 0f), y);
            Room(polati, "Полати", P(45f, 3.8f), yp);
            Room(cellar, "Погреб Калины", FromStump(CellarLocal).center, yc);
            var rug = Box(f1, "Круг года (ковёр, середина свободна)", P3(0f, 0f, y + 0.01f), new Vector3(3.6f, 0.005f, 3.6f), cloth, false, PrimitiveType.Cylinder);
            Mark(rug, LevelMarker3D.Kind.Room, 0, "Круг года: в обряде сёстры стоят по сезонам, героиня — в центре");

            // Север: камин (котёл в огне, гримуар в нише, колесо года) — Рябина
            Tang(f1, "Камин (Рябина)", 95f, 4.45f, 2.6f, 1f, 1.7f, y, stone);
            Tang(f1, "Дымоход по стене", 95f, 4.75f, 1.3f, 0.5f, WallH, y, stone);
            Tang(f1, "Котёл в камине", 95f, 4.2f, 0.8f, 0.8f, 0.7f, y + 0.1f, Mat("Stump_Cauldron", new Color(0.15f, 0.15f, 0.17f)));
            Prologue(f1, "Ниша камина — гримуар (пролог)", P(103f, 4.4f), y + 1.05f);
            var wheel = Box(f1, "Колесо года над камином (стена рода, Д18)", P3(95f, 4.45f, y + 2.45f), new Vector3(1.3f, 0.05f, 1.3f), paper, false, PrimitiveType.Cylinder);
            wheel.transform.localRotation = Quaternion.Euler(0f, 90f - 95f, 0f) * Quaternion.Euler(90f, 0f, 0f);
            var wheelMark = Marker(f1, "Колесо года (метка у пола)", P(95f, 3.6f));
            wheelMark.localPosition = new Vector3(wheelMark.localPosition.x, y, wheelMark.localPosition.z);
            Mark(wheelMark.gameObject, LevelMarker3D.Kind.Prologue, 0, "Колесо года: 4 сезона-сестры и омела в центре; сектор оживает, когда сестра дома (Д18)");
            Ghost(f1, 1, "Рябина (Огонь, Исцеление) — камин, котёл, лечебница", P(100f, 2.9f), y, 2f);
            // Дуга: лечебница, рассада, стол с дневником, сундук и карта у двери
            Tang(f1, "Полки, лечебница (Рябина)", 157f, 4.65f, 3f, 0.5f, 2.2f, y, wood);
            Tang(f1, "Рассада на подоконнике (Земляника)", 200f, 4.6f, 1.6f, 0.45f, 0.9f, y, wood);
            Ghost(f1, 2, "Земляника (Земля, Превращение) — рассада; огород во дворе; зеркало на полатях", P(200f, 3.4f), y, 2f);
            Tang(f1, "Стол с книгой", 232f, 4.2f, 1.2f, 0.7f, 0.8f, y, wood);
            Prologue(f1, "Дневник с медальоном (пролог)", P(232f, 4.2f), y + 0.85f);
            parts.chest = Tang(f1, "Сундук у двери", 312f, 4.3f, 1.2f, 0.7f, 0.8f, y, wood);
            Tang(f1, "Карта леса на стене", 325f, 4.9f, 1.4f, 0.06f, 1.1f, y + 1f, paper);
            // Под полатями: кровать героини
            parts.bed = Tang(f1, "Кровать героини (ниша под полатями)", 40f, 4.3f, 2.1f, 1f, 0.5f, y, cloth);
            parts.wake = Marker(f1, "WakePoint", WakePoint);
            parts.wake.localPosition = new Vector3(parts.wake.localPosition.x, y, parts.wake.localPosition.z);
            // Пристройка: кабинет Омелы
            var an = StumpCenter + AnnexLocal.center;
            Station(f1, "Стол обряда (Омела)", new Vector2(an.x + 0.9f, an.y + 1.5f), 2f, 0.9f, 0.85f, y, wood);
            Station(f1, "Полки страниц", new Vector2(an.x + 1.75f, an.y - 0.6f), 0.4f, 2.4f, 2f, y, wood);
            Ghost(f1, 5, "Омела (Сотворение) — стол обряда в пристройке", new Vector2(an.x + 0.2f, an.y - 0.6f), y, 2f);

            // Полати: травы Ветреницы, прялка (пролог), зеркало обличий
            for (int i = 0; i < 3; i++)
                Box(polati, $"Травы Ветреницы {i}", P3(25f + i * 18f, 4.6f, yp + 1.9f), new Vector3(0.12f, 0.6f, 0.12f), Mat("Manor_Herbs", new Color(0.45f, 0.55f, 0.3f)), false);
            Ghost(polati, 3, "Ветреница (Вода, Воздух) — травы на полатях; колодец во дворе", P(32f, 3.7f), yp, 1.6f);
            Tang(polati, "Старая прялка", 50f, 4.5f, 1f, 0.5f, 1f, yp, wood).GetComponent<Collider>().enabled = false; // На полатях — без коллайдеров: узко
            Prologue(polati, "Прялка — нити для первой свечи (пролог)", P(50f, 3.6f), yp + 0.05f);
            Tang(polati, "Зеркало обличий (Земляника)", 18f, 4.8f, 1.1f, 0.15f, 1.9f, yp, paper).GetComponent<Collider>().enabled = false;

            // Погреб: алтарь памяти и верстак Калины
            var cr = FromStump(CellarLocal);
            // Погреб 6,6 × 6,6 под серединой комнаты: важное — у северной и восточной стен (Д13), середина свободна
            Station(cellar, "Алтарь памяти (Калина)", new Vector2(cr.center.x + 0.6f, cr.yMax - 0.55f), 1.8f, 0.7f, 1.1f, yc, stone);
            Station(cellar, "Свечи у алтаря", new Vector2(cr.center.x + 1.9f, cr.yMax - 0.45f), 0.5f, 0.4f, 0.6f, yc, wood);
            Station(cellar, "Верстак (вещи летают сами)", new Vector2(cr.xMax - 0.5f, cr.center.y - 0.6f), 0.8f, 2.2f, 0.9f, yc, wood);
            Station(cellar, "Полки с банками", new Vector2(cr.xMax - 0.3f, cr.yMin + 0.9f), 0.4f, 1.4f, 1.8f, yc, wood);
            Station(cellar, "Бочки и корзины", new Vector2(cr.xMin + 0.6f, cr.yMin + 0.7f), 1f, 1f, 0.8f, yc, wood);
            Ghost(cellar, 4, "Калина (Психокинез, Навь) — алтарь памяти, верстак", new Vector2(cr.center.x + 0.6f, cr.yMax - 2.0f), yc, 2f);
            // Холодный свет погреба (с тенями: без них свет из-под пола подсвечивал бы стены комнаты)
            var lamp = new GameObject("Свет погреба (холодный)").AddComponent<Light>();
            lamp.transform.SetParent(cellar, false);
            lamp.transform.localPosition = new Vector3(cr.center.x + 0.4f, yc + 2.0f, cr.center.y + 0.8f);
            lamp.type = LightType.Point; lamp.color = new Color(0.72f, 0.8f, 1f); lamp.range = 6.5f; lamp.intensity = 2.6f;
            lamp.shadows = LightShadows.Soft;

            // Стремянки (Д27): на полати — у внутренней кромки 60°; в погреб — у люка
            Ladder(f1, "Стремянка на полати", P3(60f, 1.3f, y), P3(60f, 2.8f, yp));
            var hc = StumpCenter + HatchLocal.center;
            Ladder(f1, "Стремянка в погреб", new Vector3(hc.x, y, hc.y - 1.0f), new Vector3(hc.x, yc, hc.y - 1.0f));
            Box(cellar, "Стремянка (вид)", new Vector3(hc.x, yc + CellarDepth * 0.5f, hc.y - 0.2f), new Vector3(0.6f, CellarDepth, 0.1f), wood, false)
                .transform.localRotation = Quaternion.Euler(-15f, 0f, 0f);
            var lad = Box(f1, "Стремянка (вид)", (P3(60f, 1.5f, y) + P3(60f, 1.95f, yp)) * 0.5f, new Vector3(0.6f, PolatiH + 0.4f, 0.1f), wood, false);
            lad.transform.localRotation = Quaternion.Euler(0f, 90f - 60f + 90f, 0f) * Quaternion.Euler(-12f, 0f, 0f);
        }

        /// <summary>Стремянка: два конца с Ladder3D (подсказки — ключи prompt.ladder.up/down по высоте цели) и NavMeshLink для проверки путей</summary>
        private static void Ladder(Transform parent, string name, Vector3 bottom, Vector3 top)
        {
            var g = Group(parent, name);
            var b = new GameObject("Низ").transform; b.SetParent(g, false); b.localPosition = bottom;
            var t = new GameObject("Верх").transform; t.SetParent(g, false); t.localPosition = top;
            b.gameObject.AddComponent<Ladder3D>().Configure(t, 1.3f);
            t.gameObject.AddComponent<Ladder3D>().Configure(b, 1.3f);
            var link = g.gameObject.AddComponent<Unity.AI.Navigation.NavMeshLink>();
            link.startPoint = bottom; link.endPoint = top; link.width = 0.6f; link.bidirectional = true;
            Mark(t.gameObject, LevelMarker3D.Kind.Room, 0, name + " — верхний конец (Д27)");
        }

        // --- Двор --------------------------------------------------------------------------------

        private static void BuildYard(Transform root, Parts parts)
        {
            var yard = Group(root, "Yard");
            var stone = Mat("World_Rock", new Color(0.45f, 0.45f, 0.48f));
            for (int i = 0; i < 3; i++)
                Wall(yard, $"GardenBed_{i}", new Vector2(GardenRect.xMin + 1.1f + i * 1.9f, GardenRect.center.y), new Vector3(1.3f, 0.3f, GardenRect.height - 0.6f), WallBlock3D.Style.Wood);
            Mark(Marker(yard, "Огород (Земляника)", GardenRect.center).gameObject, LevelMarker3D.Kind.GhostPlace, 2, "Огород — место Земляники во дворе");
            var well = Cylinder(yard, "Колодец (Ветреница)", SpringCenter, 1.8f, 0.9f, stone);
            well.layer = wallLayer;
            Mark(well, LevelMarker3D.Kind.GhostPlace, 3, "Колодец; оживает, когда Ветреница дома");
            var stones = Group(yard, "Круг стоячих камней");
            for (int i = 0; i < 8; i++)
            {
                float a = i * 45f * Mathf.Deg2Rad;
                var p = RitualCenter + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * 3f;
                float h = 1.2f + 0.5f * Mathf.Abs(Mathf.Sin(i * 1.7f));
                var s = Box(stones, $"Stone_{i}", new Vector3(p.x, h * 0.5f, p.y), new Vector3(0.6f, h, 0.4f), stone, true);
                s.transform.localRotation = Quaternion.Euler(0f, -a * Mathf.Rad2Deg + 90f, 0f);
                s.layer = wallLayer;
            }
            parts.ritual = Marker(yard, "RitualCircle (круг камней)", RitualCenter);
            Mark(parts.ritual.gameObject, LevelMarker3D.Kind.Prologue, 0, "Круг камней (пролог: призыв Рябины)");
            var grave = Box(yard, "Могила Рябины", new Vector3(GraveCenter.x, 0.5f, GraveCenter.y + 0.6f), new Vector3(0.9f, 1f, 0.3f), Mat("Z1_StoneDark", new Color(0.22f, 0.22f, 0.25f)), true);
            grave.layer = wallLayer;
            Mark(grave, LevelMarker3D.Kind.Grave, 1, "Могила Рябины в круге камней (страница Огня, пролог)");
            var hive = Box(yard, "Разбитый улей (пролог)", new Vector3(BeehiveCenter.x, 0.45f, BeehiveCenter.y), new Vector3(0.8f, 0.9f, 0.8f), Mat("World_Hay", new Color(0.78f, 0.66f, 0.33f)), true);
            Mark(hive, LevelMarker3D.Kind.Prologue, 0, "Разбитый улей — воск для первой свечи (пролог)");
            // Ниша в корнях у двери: котёл-примета, фонарь на кронштейне
            var n = P(DoorAngle + 22f, ROut + 0.2f);
            Box(yard, "Котёл в корнях (примета)", new Vector3(n.x, 0.35f, n.y), new Vector3(0.9f, 0.35f, 0.9f), Mat("Stump_Cauldron", new Color(0.15f, 0.15f, 0.17f)), true, PrimitiveType.Sphere).layer = wallLayer;
            var lamp = new GameObject("Фонарь у двери").AddComponent<Light>();
            lamp.transform.SetParent(yard, false);
            var lp = P(DoorAngle - 14f, ROut + 0.3f);
            lamp.transform.localPosition = new Vector3(lp.x, FloorY + 2.3f, lp.y);
            lamp.type = LightType.Point; lamp.color = new Color(1f, 0.7f, 0.35f); lamp.range = 6f; lamp.intensity = 2f;
        }

        public static bool IsReserved(Vector2 p)
        {
            if ((p - StumpCenter).magnitude < ROut + 2.5f || FromStump(AnnexLocal).Contains(p)) return true;
            if (Expand(GardenRect, 0.8f).Contains(p) || (p - RitualCenter).sqrMagnitude < 4.2f * 4.2f || (p - SpringCenter).sqrMagnitude < 2.5f * 2.5f) return true;
            if ((p - BeehiveCenter).sqrMagnitude < 1.5f * 1.5f) return true;
            foreach (var (a, b) in PathSegments) if (EditorUtil3D.DistToSegment(p, a, b) < 1.8f) return true;
            return false;
        }

        /// <summary>Дорожка: крыльцо → калитка (корень)</summary>
        public static readonly (Vector2, Vector2)[] PathSegments =
        {
            (new Vector2(StumpCenter.x, StumpCenter.y - ROut - 2.3f), new Vector2(-0.5f, -10.5f)),
            (new Vector2(-0.5f, -10.5f), GateInside + (GateCenter - GateInside) * 0.8f),
        };

        public static bool InsideYard(Vector2 p) => p.magnitude < YardR;
        /// <summary>Насколько точка за плетнём, м (отрицательное — во дворе)</summary>
        public static float OutsideDistance(Vector2 p) => p.magnitude - YardR;

        // --- Детали ------------------------------------------------------------------------------

        private static Rect Expand(Rect r, float m) => new Rect(r.xMin - m, r.yMin - m, r.width + 2f * m, r.height + 2f * m);

        /// <summary>Станок вдоль дуги: по касательной на угле a, радиусе r</summary>
        private static GameObject Tang(Transform parent, string name, float a, float r, float w, float d, float h, float y, Material m)
        {
            var p = P(a, r);
            var go = Box(parent, name, new Vector3(p.x, y + h * 0.5f, p.y), new Vector3(w, h, d), m, true);
            go.transform.localRotation = Quaternion.Euler(0f, 90f - a, 0f);
            go.layer = wallLayer;
            return go;
        }

        private static GameObject Station(Transform parent, string name, Vector2 p, float w, float d, float h, float y, Material m)
        {
            var go = Box(parent, name, new Vector3(p.x, y + h * 0.5f, p.y), new Vector3(w, h, d), m, true);
            go.layer = wallLayer;
            return go;
        }

        private static void Ghost(Transform parent, int id, string note, Vector2 p, float y, float diameter)
        {
            var disk = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            Object.DestroyImmediate(disk.GetComponent<Collider>());
            disk.name = $"Место сестры {id}: {note}";
            disk.transform.SetParent(parent, false);
            disk.transform.localPosition = new Vector3(p.x, y + 0.02f, p.y);
            disk.transform.localScale = new Vector3(diameter, 0.005f, diameter);
            // Метка без вида: рендерер выключен (2026-12-04) — белый диск под Рябиной не нужен, место видно в редакторе по метке
            var diskRenderer = disk.GetComponent<Renderer>();
            diskRenderer.sharedMaterial = Mat("Manor_GhostPlace", new Color(0.75f, 0.85f, 1f));
            diskRenderer.enabled = false;
            Mark(disk, LevelMarker3D.Kind.GhostPlace, id, note);
        }

        private static void Prologue(Transform parent, string note, Vector2 p, float y)
        {
            var go = Box(parent, note, new Vector3(p.x, y + 0.1f, p.y), new Vector3(0.35f, 0.15f, 0.25f), Mat("Manor_Prologue", new Color(0.9f, 0.7f, 0.25f)), false);
            Mark(go, LevelMarker3D.Kind.Prologue, 0, note);
        }

        private static void Room(Transform parent, string name, Vector2 p, float y)
        {
            var go = Marker(parent, "Room: " + name, p);
            go.localPosition = new Vector3(p.x, y, p.y);
            Mark(go.gameObject, LevelMarker3D.Kind.Room, 0, name);
        }

        private static void Mark(GameObject go, LevelMarker3D.Kind kind, int id, string note)
        {
            var m = go.AddComponent<LevelMarker3D>();
            m.kind = kind; m.id = id; m.note = note;
        }

        private static Transform Group(Transform parent, string name)
        {
            var go = new GameObject(name).transform;
            go.SetParent(parent, false);
            return go;
        }

        private static Transform Marker(Transform parent, string name, Vector2 local)
        {
            var go = new GameObject(name).transform;
            go.SetParent(parent, false);
            go.localPosition = new Vector3(local.x, 0f, local.y);
            return go;
        }

        private static GameObject Wall(Transform parent, string name, Vector2 p, Vector3 size, WallBlock3D.Style style) =>
            WallBlocks3D.Create(parent, name, new Vector3(p.x, 0f, p.y), size, style, wallLayer, false).gameObject;

        private static GameObject Box(Transform parent, string name, Vector3 local, Vector3 size, Material m, bool collider, PrimitiveType type = PrimitiveType.Cube)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = local;
            go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = m;
            if (!collider) Object.DestroyImmediate(go.GetComponent<Collider>());
            else if (type == PrimitiveType.Cylinder || type == PrimitiveType.Sphere)
            {
                // Сплющенный цилиндр получает капсулу-шар: коллайдер — по сетке
                Object.DestroyImmediate(go.GetComponent<Collider>());
                go.AddComponent<MeshCollider>().sharedMesh = go.GetComponent<MeshFilter>().sharedMesh;
            }
            return go;
        }

        private static GameObject Cylinder(Transform parent, string name, Vector2 floor, float diameter, float height, Material m)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(floor.x, height * 0.5f, floor.y);
            go.transform.localScale = new Vector3(diameter, height * 0.5f, diameter);
            go.GetComponent<Renderer>().sharedMaterial = m;
            return go;
        }

        private static Material Mat(string name, Color color) => EditorUtil3D.Lit(name, color);
    }
}
