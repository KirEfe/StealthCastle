using System.Collections.Generic;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// L9: дом рода v2 и участок — по LEVEL_DESIGN_RULES.md («Дом и участок», метрики комнат) и схеме
    /// Concepts/LevelDesign/Home_plan.svg. Дом 23 × 16 м: погреб, 1-й и 2-й этаж по 3,6 м, мансарда, крыша;
    /// лестницы-пандусы 28°; места 12 сестёр и пролога — серые формы с метками LevelMarker3D.
    /// Этажность и «стены вниз» — World/HouseFloors3D. Участок 44 × 32 м.
    /// Координаты — корня (центр участка); дом — от его юго-западного угла (H). Старая раскладка HomeLayout3D
    /// остаётся для фасадов в лесу (Z1, мир) до решения встройки.
    /// </summary>
    public static class HomeManor3D
    {
        // --- Участок ---------------------------------------------------------------------------
        public const float HalfW = 22f, HalfD = 16f;                       // 44 × 32 м
        public static readonly Vector2 GateCenter = new Vector2(2f, -HalfD);
        public const float GateWidth = 3f;
        public static readonly Vector2 GateInside = new Vector2(2f, -HalfD + 2.2f);
        public static readonly Rect GardenRect = new Rect(5f, -4f, 8f, 6f);
        public static readonly Vector2 SpringCenter = new Vector2(15.5f, -1f);
        public static readonly Vector2 RitualCenter = new Vector2(13f, 9f);
        public static readonly Vector2 GraveCenter = new Vector2(18.5f, 13f);
        public static readonly Vector2 TeleportCenter = new Vector2(-5f, -11f);
        public static readonly Vector2 BeehiveCenter = new Vector2(7f, 5f);
        public static readonly Rect ShedRect = new Rect(15f, -14f, 4f, 3f);

        // --- Дом -------------------------------------------------------------------------------
        public static readonly Vector2 HouseOrigin = new Vector2(-21f, -1f);  // Юго-западный угол дома
        public const float HouseW = 23f, HouseD = 16f;
        public const float FloorH = 3.6f, WallH = 3.2f;                     // Этаж = стены 3,2 + перекрытие 0,4
        public const float StairAngle = 28f, StairWidth = 2.5f;             // Запас к пределу склона 30°
        public const float StairZ = 9.5f;                                   // Начало лестничного зала (≥ 8 м от входа, Д23)
        public static Rect HouseRect => new Rect(HouseOrigin.x, HouseOrigin.y, HouseW, HouseD);
        public static Vector2 H(float x, float z) => HouseOrigin + new Vector2(x, z);
        public static Vector2 DoorCenter => H(13f, 0f);
        public static Vector2 WakePoint => H(2.4f, 13.2f);                 // У лавки у камина

        private static int wallLayer, groundLayer;
        private static float StairRun => FloorH / Mathf.Tan(StairAngle * Mathf.Deg2Rad);

        public class Parts
        {
            public Transform root, gate, gateInside, wake, ritual, house;
            public GameObject bed, chest, board;
        }

        public static Parts Build(Transform root)
        {
            var kit = LevelKit3D.Find();
            wallLayer = PieceAuthoring3D.LayerOrDefault(kit.wallLayer);
            groundLayer = PieceAuthoring3D.LayerOrDefault(kit.groundLayer);
            kitOn = KitPrefab("Wall_Ext_2m") != null; // Кит дома (HouseKit3D) — стены, полы, крыша модулями; нет — серые блоки
            kitWindows.Clear();
            var parts = new Parts { root = root };
            BuildFence(root, parts);
            BuildHouse(root, parts);
            BuildYard(root, parts);
            parts.gateInside = Marker(root, "GateInside", GateInside);
            return parts;
        }

        // --- Забор -------------------------------------------------------------------------------

        private static void BuildFence(Transform root, Parts parts)
        {
            var fence = Group(root, "Fence");
            var st = WallBlock3D.Style.Wood;
            for (int i = 0; i < 4; i++) Wall(fence, $"Fence_N{i}", new Vector2(-HalfW + 5.5f + i * 11f, HalfD), 0f, new Vector3(11f, 1f, 0.2f), st);
            for (int i = 0; i < 2; i++)
            {
                Wall(fence, $"Fence_W{i}", new Vector2(-HalfW, -8f + i * 16f), 0f, new Vector3(0.2f, 1f, 16f), st);
                Wall(fence, $"Fence_E{i}", new Vector2(HalfW, -8f + i * 16f), 0f, new Vector3(0.2f, 1f, 16f), st);
            }
            float gl = GateCenter.x - GateWidth * 0.5f, gr = GateCenter.x + GateWidth * 0.5f;
            Wall(fence, "Fence_S0", new Vector2((-HalfW + gl) * 0.5f, -HalfD), 0f, new Vector3(gl + HalfW, 1f, 0.2f), st);
            Wall(fence, "Fence_S1", new Vector2((gr + HalfW) * 0.5f, -HalfD), 0f, new Vector3(HalfW - gr, 1f, 0.2f), st);
            if (WorldVillage3D.Available)
                foreach (var block in fence.GetComponentsInChildren<WallBlock3D>()) WorldVillage3D.SkinFence(block.gameObject, block.Size);
            var post = Mat("World_Trunk", new Color(0.35f, 0.25f, 0.17f));
            Box(fence, "GatePost_L", new Vector3(gl - 0.1f, 0.7f, -HalfD), new Vector3(0.25f, 1.4f, 0.25f), post, true).layer = wallLayer;
            Box(fence, "GatePost_R", new Vector3(gr + 0.1f, 0.7f, -HalfD), new Vector3(0.25f, 1.4f, 0.25f), post, true).layer = wallLayer;
            parts.gate = Marker(fence, "Gate (калитка)", GateCenter);
        }

        // --- Дом ---------------------------------------------------------------------------------

        private static void BuildHouse(Transform root, Parts parts)
        {
            var house = Group(root, "House");
            parts.house = house;
            var floors = house.gameObject.AddComponent<HouseFloors3D>();
            var floorMat = Mat("Manor_Floor", new Color(0.45f, 0.33f, 0.22f));
            var cellarMat = Mat("Manor_CellarFloor", new Color(0.3f, 0.28f, 0.26f));
            var stairMat = Mat("Manor_Stairs", new Color(0.55f, 0.4f, 0.26f));

            var cellar = Level(house, floors, "Cellar (погреб)", -FloorH);
            var f1 = Level(house, floors, "Floor1 (1-й этаж)", 0f);
            var f2 = Level(house, floors, "Floor2 (2-й этаж)", FloorH);
            var attic = Level(house, floors, "Attic (мансарда)", FloorH * 2f);

            // Перекрытия (слой Ground — по ним ходят) с проёмами под лестницы
            // v3 (Д21–Д23): сени у входа свободны, лестница — П-образная в лестничном зале в глубине сеней (z 9,5–16):
            // 1-й марш вдоль восточной стороны на север → площадка на полэтажа у северной стены → 2-й марш на юг →
            // выход на этаж в середину (z 9,5). На чердак — те же марши этажом выше. Погреб — из кладовой.
            var cellarRect = new Rect(16f, 0f, 7f, 16f);                     // Под кухней и кладовой
            Slab(cellar.root, "Floor", Shift(cellarRect), -FloorH, 0.3f, null, cellarMat);
            var hatch = new Rect(20.7f, 7.6f, 2f, 4.9f);                      // Спуск в погреб у восточной стены кладовой: верх — z 12,5, подход с севера; проём до z 7,6 — над спуском ≥ 2,4 м высоты
            Slab(f1.root, "Floor", HouseRect, 0f, 0.15f, Shift(hatch), floorMat);
            var shaft = new Rect(10f, StairZ, 6f, HouseD - StairZ);           // Лестничный зал: шахта насквозь
            // Кит: перекрытие до наружной плоскости стен — торец читается деревянным поясом между этажами (а не тёмной щелью);
            // пол чердака — на всю ширину до коленных стен (иначе у карнизов щели вниз)
            float band = kitOn ? 0.2f : 0f;
            Slab(f2.root, "Floor", Expand(HouseRect, band), FloorH, 0.4f, Shift(shaft), floorMat);
            Slab(attic.root, "Floor", kitOn ? Expand(HouseRect, band) : Shift(new Rect(0f, 1.2f, HouseW, HouseD - 2.4f)), FloorH * 2f, 0.4f,
                Shift(new Rect(10f, StairZ, 6f, HouseD - 1.2f - StairZ)), floorMat);
            UStairs(f1.root, "Stairs_1-2", 0f, stairMat);
            UStairs(f2.root, "Stairs_2-attic", FloorH, stairMat);
            Ramp(cellar.root, "Stairs_Cellar (из кладовой)", H(21.7f, 12.5f - StairRun), -FloorH, +1, 2f, FloorH, stairMat); // Вниз — на юг, под стену кухни

            // Стены этажей: наружные N и E — в полную высоту всегда, остальные на своём этаже — цоколем (Д19)
            foreach (var (lvl, y, door) in new[] { (f1, 0f, true), (f2, FloorH, false) })
            {
                var keep = Group(lvl.root, "Walls_Keep");
                var low = lvl.lowWalls;
                Line(keep, "Out_N", new Vector2(0f, HouseD), new Vector2(HouseW, HouseD), y, WallH, 0.4f, null, +1, door);
                Line(keep, "Out_E", new Vector2(HouseW, 0f), new Vector2(HouseW, HouseD), y, WallH, 0.4f, null, +1, door);
                Line(low, "Out_S", new Vector2(0f, 0f), new Vector2(HouseW, 0f), y, WallH, 0.4f, door ? new[] { (12f, 14f) } : null, -1, door);
                Line(low, "Out_W", new Vector2(0f, 0f), new Vector2(0f, HouseD), y, WallH, 0.4f, null, -1, door);
                if (kitOn)
                {
                    // Углы: юго-западный — с низкими стенами (опускается), остальные — в полную высоту
                    KitPost(low, "Corner_SW", 0f, 0f, y, WallH);
                    KitPost(keep, "Corner_SE", HouseW, 0f, y, WallH);
                    KitPost(keep, "Corner_NW", 0f, HouseD, y, WallH);
                    KitPost(keep, "Corner_NE", HouseW, HouseD, y, WallH);
                }
                // Двери из сеней — до начала лестницы; в 1,5 м от столов и станков (Д22, Д24)
                Line(low, "In_X10", new Vector2(10f, 0f), new Vector2(10f, HouseD), y, WallH, 0.25f, new[] { (1.5f, 3.5f), (7.5f, 9.5f) });
                Line(low, "In_X16", new Vector2(16f, 0f), new Vector2(16f, HouseD), y, WallH, 0.25f, new[] { (1.5f, 3.5f), (7.5f, 9.5f) });
                Line(low, "In_Z7_W", new Vector2(0f, 7f), new Vector2(10f, 7f), y, WallH, 0.25f, new[] { (7f, 9f) });
                Line(low, "In_Z7_E", new Vector2(16f, 7f), new Vector2(HouseW, 7f), y, WallH, 0.25f, new[] { (18.5f, 20.5f) });
            }
            // Мансарда: низкие стены у карнизов, фронтоны на западе и востоке
            var aKeep = Group(attic.root, "Walls_Keep");
            float knee = kitOn ? KneeH : 1f;
            Line(attic.lowWalls, "Knee_S", new Vector2(0f, 0f), new Vector2(HouseW, 0f), FloorH * 2f, knee, 0.4f, null, -1);
            Line(aKeep, "Knee_N", new Vector2(0f, HouseD), new Vector2(HouseW, HouseD), FloorH * 2f, knee, 0.4f, null, +1);
            Gable(attic.lowWalls, "Gable_W", 0f);
            Gable(aKeep, "Gable_E", HouseW);
            // Погреб: стены ниже земли
            Line(cellar.lowWalls, "Cellar_S", new Vector2(16f, 0f), new Vector2(23f, 0f), -FloorH, CellarWallH, 0.4f, null, -1, false, true);
            Line(cellar.lowWalls, "Cellar_W", new Vector2(16f, 0f), new Vector2(16f, HouseD), -FloorH, CellarWallH, 0.4f, null, -1, false, true);
            var cKeep = Group(cellar.root, "Walls_Keep");
            Line(cKeep, "Cellar_N", new Vector2(16f, HouseD), new Vector2(23f, HouseD), -FloorH, CellarWallH, 0.4f, null, +1, false, true);
            Line(cKeep, "Cellar_E", new Vector2(23f, 0f), new Vector2(23f, HouseD), -FloorH, CellarWallH, 0.4f, null, +1, false, true);

            BuildRoof(house, floors);
            if (kitOn)
            {
                var door = H(13f, 0f);
                Kit(floors.roof, "Porch_Canopy", "Крыльцо (козырёк над входом, Д7)", new Vector3(door.x, 0f, door.y), 180f, Vector3.one);
                // Труба — у конька над горницей (камин Рябины — у северной стены; дымоход идёт под крышей): ниже — скат
                float eave = FloorH * 2f + 1f, ridgeY = eave + (HouseD * 0.5f + 0.6f) * Mathf.Tan(35f * Mathf.Deg2Rad);
                float cz = HouseD * 0.5f + 1.6f, roofY = ridgeY - (cz - HouseD * 0.5f) * Mathf.Tan(35f * Mathf.Deg2Rad);
                var ch = H(4f, cz);
                Kit(floors.roof, "Chimney", "Печная труба (камин Рябины)", new Vector3(ch.x, roofY - 1.0f, ch.y), 0f, Vector3.one);
            }
            BuildRooms(parts, f1.root, f2.root, attic.root, cellar.root);
            BuildWindows(f1.lowWalls, f2.lowWalls, attic.lowWalls);

            floors.footprint = HouseRectWorld(house);
        }

        private static Rect HouseRectWorld(Transform house)
        {
            var a = house.parent.TransformPoint(new Vector3(HouseOrigin.x, 0f, HouseOrigin.y));
            return new Rect(a.x, a.z, HouseW, HouseD);
        }

        private class Lvl { public Transform root, lowWalls; }

        private static Lvl Level(Transform house, HouseFloors3D floors, string name, float baseY)
        {
            var root = Group(house, name);
            var low = Group(root, "Walls_Low");
            floors.levels.Add(new HouseFloors3D.Level { name = name, baseY = house.parent.position.y + baseY, root = root, lowWalls = low });
            return new Lvl { root = root, lowWalls = low };
        }

        private static Rect Shift(Rect houseLocal) => new Rect(houseLocal.x + HouseOrigin.x, houseLocal.y + HouseOrigin.y, houseLocal.width, houseLocal.height);

        /// <summary>Перекрытие (верх — top) площадью area минус проём hole: до четырёх полос</summary>
        private static void Slab(Transform parent, string name, Rect area, float top, float thick, Rect? hole, Material m)
        {
            var rects = new List<Rect>();
            if (hole == null) rects.Add(area);
            else
            {
                var h = hole.Value;
                rects.Add(new Rect(area.xMin, area.yMin, area.width, h.yMin - area.yMin));             // юг
                rects.Add(new Rect(area.xMin, h.yMax, area.width, area.yMax - h.yMax));                // север
                rects.Add(new Rect(area.xMin, h.yMin, h.xMin - area.xMin, h.height));                  // запад
                rects.Add(new Rect(h.xMax, h.yMin, area.xMax - h.xMax, h.height));                     // восток
            }
            int i = 0;
            foreach (var r in rects)
            {
                if (r.width <= 0.01f || r.height <= 0.01f) continue;
                if (kitOn)
                {
                    // Плитки 2 × 2 (растянуты до целого числа на полосу): развёртка в метрах — половицы одной ширины
                    string tile = m != null && m.name.Contains("Cellar") ? "Floor_Stone_2x2" : "Floor_Planks_2x2";
                    int nx = Mathf.Max(1, Mathf.RoundToInt(r.width / 2f)), nz = Mathf.Max(1, Mathf.RoundToInt(r.height / 2f));
                    float tw = r.width / nx, td = r.height / nz;
                    var strip = Group(parent, $"{name}_{i++}");
                    for (int ix = 0; ix < nx; ix++)
                    for (int iz = 0; iz < nz; iz++)
                    {
                        var tileGo = Kit(strip, tile, $"Tile_{ix}_{iz}", new Vector3(r.xMin + (ix + 0.5f) * tw, top, r.yMin + (iz + 0.5f) * td), 0f,
                            new Vector3(tw / 2f, thick / 0.4f, td / 2f));
                        tileGo.layer = groundLayer;
                    }
                    continue;
                }
                var go = Box(parent, $"{name}_{i++}", new Vector3(r.center.x, top - thick * 0.5f, r.center.y), new Vector3(r.width, thick, r.height), m, true);
                go.layer = groundLayer;
            }
        }

        /// <summary>Пандус-лестница 28° (слой Ground): от start (низ, высота baseY) на север (+1) или юг (−1) на высоту rise</summary>
        private static void Ramp(Transform parent, string name, Vector2 start, float baseY, int dir, float width, float rise, Material m)
        {
            float run = rise / Mathf.Tan(StairAngle * Mathf.Deg2Rad);
            const float tail = 0.4f; // Нижний конец уходит под пол; верхний — вровень с площадкой (иначе порожек 14 см)
            float len = Mathf.Sqrt(run * run + rise * rise) + tail;
            var go = Box(parent, name, Vector3.zero, new Vector3(width, 0.2f, len), m, true);
            go.layer = groundLayer;
            // Длинная ось пандуса — вверх по ходу: на север (+1) или на юг (−1)
            go.transform.localRotation = Quaternion.Euler(0f, dir > 0 ? 0f : 180f, 0f) * Quaternion.Euler(-StairAngle, 0f, 0f);
            float a = StairAngle * Mathf.Deg2Rad;
            go.transform.localPosition = new Vector3(start.x, baseY + rise * 0.5f - 0.1f - tail * 0.5f * Mathf.Sin(a),
                start.y + dir * (run * 0.5f - tail * 0.5f * Mathf.Cos(a)));
            Mark(go, LevelMarker3D.Kind.Room, 0, name + " — пандус 28°, ступени — моделью позже");
        }

        /// <summary>П-образная лестница на этаж от baseY: 1-й марш (x 14,5) на север до площадки, 2-й (x 11,5) — на юг до z StairZ</summary>
        private static void UStairs(Transform parent, string name, float baseY, Material m)
        {
            float half = FloorH * 0.5f;
            float run = half / Mathf.Tan(StairAngle * Mathf.Deg2Rad);
            Ramp(parent, name + "_1 (на площадку)", H(14.5f, StairZ), baseY, +1, StairWidth, half, m);
            float lz0 = StairZ + run, lz1 = Mathf.Min(HouseD - 0.15f, lz0 + 2.5f);
            var landing = Shift(new Rect(10.15f, lz0, 5.7f, lz1 - lz0));
            Slab(parent, name + "_Landing", landing, baseY + half, 0.2f, null, m);
            Ramp(parent, name + "_2 (на этаж)", H(11.5f, lz0), baseY + half, -1, StairWidth, half, m);
        }

        /// <summary>Стена по линии a→b (координаты дома) с проёмами doors (по координате вдоль линии)</summary>
        /// <param name="outward">наружная стена: куда наружу поперёк линии (−1 — на юг/запад, +1 — на север/восток); 0 — внутренняя</param>
        /// <param name="plinth">каменный цоколь снаружи (первый этаж)</param>
        /// <param name="stone">каменная (погреб)</param>
        private static void Line(Transform parent, string name, Vector2 a, Vector2 b, float y, float h, float t, (float from, float to)[] doors,
            int outward = 0, bool plinth = false, bool stone = false)
        {
            bool alongX = Mathf.Abs(b.x - a.x) > Mathf.Abs(b.y - a.y);
            float s0 = alongX ? a.x : a.y, s1 = alongX ? b.x : b.y;
            if (kitOn)
            {
                KitLine(parent, name, alongX, alongX ? a.y : a.x, s0, s1, y, h, t, doors, outward, plinth, stone);
                return;
            }
            var cuts = new List<(float, float)>();
            float cur = s0;
            if (doors != null)
                foreach (var (from, to) in doors) { cuts.Add((cur, from)); cur = to; }
            cuts.Add((cur, s1));
            int i = 0;
            foreach (var (c0, c1) in cuts)
            {
                if (c1 - c0 < 0.05f) continue;
                float mid = (c0 + c1) * 0.5f, len = c1 - c0;
                var p = alongX ? H(mid, a.y) : H(a.x, mid);
                var size = alongX ? new Vector3(len, h, t) : new Vector3(t, h, len);
                Wall(parent, $"{name}_{i++}", p, y, size, WallBlock3D.Style.Stone);
            }
        }

        /// <summary>Фронтон: треугольник ступенями (серые коробки до моделей)</summary>
        private static void Gable(Transform parent, string name, float x)
        {
            if (kitOn)
            {
                // Цельный фронтон под скат (модуль Gable_Attic: причелины, полотенце, солнце, окно чердака)
                var p = H(x, HouseD * 0.5f);
                var g = Kit(parent, "Gable_Attic", name, new Vector3(p.x, FloorH * 2f, p.y), x < 1f ? -90f : 90f, Vector3.one);
                var upper = g.transform.Find("Visual_Upper") ?? g.transform;
                var lift = new Vector3(0f, GableWindowC - 1.6f, 0f); // Окно фронтона выше окна этажа (модули окна — на 1,6 м)
                Kit(upper, "Window_Nalichnik", "Наличник", lift, 0f, Vector3.one);
                Kit(upper, "Window_Boarded", "State_Boarded (дом пуст)", lift, 0f, Vector3.one);
                Kit(upper, "Shutters_Open", "State_Open (сестра дома)", lift, 0f, Vector3.one).SetActive(false);
                for (int i = 0; i < Windows.Length; i++)
                    if (Windows[i].level == 3 && Mathf.Abs(Windows[i].x - x) < 0.01f) kitWindows.Add(i);
                return;
            }
            float ridge = HouseD * 0.5f * Mathf.Tan(35f * Mathf.Deg2Rad);
            int steps = kitOn ? 12 : 6;
            for (int i = 0; i < steps; i++)
            {
                float hh = ridge / steps;
                // Кит: ширина ступени — по её верху, чтобы угол не торчал над скатом; блоки — по низу, как было
                float w = HouseD * (1f - (float)(kitOn ? i + 1 : i) / steps);
                if (kitOn)
                    Line(parent, $"{name}_{i}", new Vector2(x, (HouseD - w) * 0.5f), new Vector2(x, (HouseD + w) * 0.5f), FloorH * 2f + 1f + i * hh, hh, 0.4f, null, x < 1f ? -1 : +1);
                else
                    Wall(parent, $"{name}_{i}", H(x, HouseD * 0.5f), FloorH * 2f + 1f + i * hh, new Vector3(0.4f, hh, w), WallBlock3D.Style.Stone);
            }
        }

        private static void BuildRoof(Transform house, HouseFloors3D floors)
        {
            var roof = Group(house, "Roof");
            floors.roof = roof;
            var m = Mat("Manor_Roof", new Color(0.32f, 0.36f, 0.3f));
            float eave = FloorH * 2f + 1f, half = HouseD * 0.5f + 0.6f;
            float slope = half / Mathf.Cos(35f * Mathf.Deg2Rad);
            float rise = half * Mathf.Tan(35f * Mathf.Deg2Rad);
            foreach (int side in new[] { -1, 1 }) // −1 — южный скат (поднимается к северу), +1 — северный
            {
                var c = H(HouseW * 0.5f, HouseD * 0.5f + side * half * 0.5f);
                if (kitOn)
                {
                    // Скат из панелей 2 × 2 (дранка с мхом), растянутых до целого числа
                    var pitch = Group(roof, side < 0 ? "Roof_S" : "Roof_N");
                    pitch.localPosition = new Vector3(c.x, eave + rise * 0.5f, c.y);
                    pitch.localRotation = Quaternion.Euler(side < 0 ? -35f : 35f, 0f, 0f);
                    float rw = HouseW + 1.2f;
                    int nx = Mathf.RoundToInt(rw / 2f), nz = Mathf.Max(1, Mathf.RoundToInt(slope / 2f));
                    for (int ix = 0; ix < nx; ix++)
                    for (int iz = 0; iz < nz; iz++)
                        Kit(pitch, "Roof_Panel_2x2", $"Panel_{ix}_{iz}", new Vector3(-rw * 0.5f + (ix + 0.5f) * rw / nx, 0.15f, -slope * 0.5f + (iz + 0.5f) * slope / nz),
                            0f, new Vector3(rw / nx / 2f, 1f, slope / nz / 2f));
                    continue;
                }
                var go = Box(roof, side < 0 ? "Roof_S" : "Roof_N", new Vector3(c.x, eave + rise * 0.5f, c.y), new Vector3(HouseW + 1.2f, 0.3f, slope), m, false);
                go.transform.localRotation = Quaternion.Euler(side < 0 ? -35f : 35f, 0f, 0f);
            }
            if (kitOn)
            {
                float rw = HouseW + 1.2f;
                int n = Mathf.RoundToInt(rw / 2f);
                var ridge = H(0f, HouseD * 0.5f);
                for (int i = 0; i < n; i++)
                    Kit(roof, "Roof_Ridge_2m", $"Ridge_{i}", new Vector3(ridge.x - 0.6f + (i + 0.5f) * rw / n, eave + rise + 0.12f, ridge.y), 0f, new Vector3(rw / n / 2f, 1f, 1f));
            }
        }

        // --- Комнаты: места сестёр, станки, пролог (серые формы + метки) ---------------------------

        private static void BuildRooms(Parts parts, Transform f1, Transform f2, Transform attic, Transform cellar)
        {
            var wood = Mat("Manor_Wood", new Color(0.5f, 0.35f, 0.22f));
            var stone = Mat("Manor_Stone", new Color(0.48f, 0.47f, 0.47f));
            var cloth = Mat("Manor_Cloth", new Color(0.55f, 0.28f, 0.26f));
            var paper = Mat("Manor_Paper", new Color(0.85f, 0.8f, 0.68f));
            float y1 = 0f, y2 = FloorH, ya = FloorH * 2f, yc = -FloorH;

            // Названия комнат на полу (метки)
            Room(f1, "Мастерская", 5f, 3.5f, y1); Room(f1, "Горница", 5f, 11.5f, y1); Room(f1, "Сени", 13f, 5f, y1); Room(f1, "Лестничный зал", 13f, 13f, y1);
            Room(f1, "Кухня", 19.5f, 3.5f, y1); Room(f1, "Кладовая", 19.5f, 11.5f, y1);
            Room(f2, "Библиотека", 5f, 3.5f, y2); Room(f2, "Кабинет", 5f, 11.5f, y2); Room(f2, "Галерея", 13f, 5f, y2);
            Room(f2, "Светлица", 19.5f, 3.5f, y2); Room(f2, "Детская", 19.5f, 11.5f, y2);
            Room(attic, "Сушильня", 5.5f, 8f, ya); Room(attic, "Старьё", 17f, 8f, ya); Room(cellar, "Погреб", 20f, 4.5f, yc);

            // 1-й этаж
            Station(f1, "Камин (Рябина)", 4f, 15.3f, 2.6f, 1.2f, 1.7f, y1, stone);
            Station(f1, "Труба камина", 4f, 15.6f, 1.6f, 0.7f, 3.2f, y1, stone);
            Ghost(f1, 1, "Рябина (огонь) — камин", 4f, 13.3f, y1);
            Prologue(f1, "Ниша камина — гримуар (пролог)", 4.9f, 15.0f, y1 + 1.0f);
            for (int i = 0; i < 12; i++) // Стена рода: 12 рам над камином и вдоль северной стены
                Box(f1, $"Стена рода — рама {i + 1}", ToLocal(1.2f + i * 0.65f, 15.75f, y1 + 2.2f + (i % 2) * 0.5f), new Vector3(0.5f, 0.6f, 0.06f), paper, false);
            Mark(Box(f1, "Стена рода (метка)", ToLocal(5f, 15.7f, y1 + 2.8f), new Vector3(0.1f, 0.1f, 0.1f), paper, false), LevelMarker3D.Kind.Prologue, 0, "Стена рода: 12 рам (роспись древа), рама оживает, когда сестра дома (Д18)");
            parts.bed = Station(f1, "Лавка у камина (постель героини)", 1.4f, 14.6f, 2.0f, 0.8f, 0.5f, y1, wood);
            parts.wake = Marker(f1, "WakePoint", WakePoint);
            Station(f1, "Стол горницы", 5f, 10.5f, 1.8f, 0.9f, 0.78f, y1, wood);
            Station(f1, "Верстак (Чемерица)", 2.75f, 6.3f, 3.5f, 0.9f, 0.9f, y1, wood); // Дверь в горницу — x 7–9, верстак не перекрывает (Д24)
            Ghost(f1, 5, "Чемерица (психокинез) — мастерская", 2.75f, 4.4f, y1);
            Station(f1, "Стол в сенях: дневник (пролог)", 15.45f, 5.5f, 0.7f, 1.0f, 0.8f, y1, wood); // У восточной стены между дверьми, вход свободен (Д21)
            Prologue(f1, "Дневник с медальоном (пролог)", 15.45f, 5.5f, y1 + 0.85f);
            Station(f1, "Карта леса на стене (Подорожница)", 10.2f, 5.5f, 0.1f, 2.4f, 1.6f, y1 + 0.8f, paper);
            Ghost(f1, 11, "Подорожница (телепортация) — карта леса", 11.8f, 5.5f, y1);
            parts.board = Station(f1, "Доска заданий (до уборки S5)", 16.25f, 12.5f, 0.15f, 1.6f, 1.6f, y1, wood);
            Station(f1, "Котёл (Душица)", 21.6f, 4f, 1.1f, 1.1f, 1.0f, y1, stone);
            Ghost(f1, 7, "Душица (зельеварение) — котёл", 20.3f, 2.5f, y1);
            Station(f1, "Рукомойник (Купава)", 22.4f, 6.2f, 0.8f, 0.6f, 1.0f, y1, stone);
            Ghost(f1, 3, "Купава (вода) — рукомойник; родник во дворе", 21.8f, 6f, y1, 1.2f);
            parts.chest = Station(f1, "Сундук (кладовая)", 18.3f, 15.3f, 1.2f, 0.7f, 0.8f, y1, wood);
            Station(f1, "Полки кладовой", 21.3f, 15.4f, 2.6f, 0.6f, 2.2f, y1, wood); // Восточная стена — спуск в погреб
            Station(f1, "Рассада на окне (Земляника)", 0.5f, 11.5f, 0.6f, 2f, 0.9f, y1, wood);
            Ghost(f1, 2, "Земляника (земля) — рассада; огород во дворе", 1.6f, 9.6f, y1, 1.2f);

            // 2-й этаж
            Station(f2, "Книжные полки (Фиалка)", 3.1f, 6.6f, 4.7f, 0.5f, 2.4f, y2, wood); // Дверь в кабинет — x 7–9
            Station(f2, "Кресло у окна", 1.2f, 3.5f, 0.9f, 0.9f, 1.0f, y2, cloth);
            Ghost(f2, 8, "Фиалка (ментальность) — кресло у окна", 2.8f, 3.5f, y2);
            Station(f2, "Стол обряда (Омела)", 5f, 14.8f, 2.4f, 1.1f, 0.85f, y2, wood);
            Ghost(f2, 12, "Омела (сотворение) — стол обряда", 5f, 12.6f, y2);
            Station(f2, "Травы и лечебный стол (Медуница)", 22.4f, 3.5f, 0.8f, 3f, 1.4f, y2, wood);
            Ghost(f2, 10, "Медуница (исцеление) — светлица", 20.2f, 3.5f, y2);
            Station(f2, "Детская кровать", 21.8f, 14.8f, 1.6f, 0.9f, 0.5f, y2, cloth);
            Mark(Station(f2, "Ящик с игрушками", 18f, 15.4f, 0.8f, 0.5f, 0.5f, y2, wood), LevelMarker3D.Kind.Prologue, 0, "Детская — комната-история; потом спальня героини (решение автора)");

            // Мансарда
            for (int i = 0; i < 4; i++) Box(attic, $"Верёвка с травами {i}", ToLocal(5.5f, 4.5f + i * 2.2f, ya + 1.9f), new Vector3(8f, 0.15f, 0.15f), Mat("Manor_Herbs", new Color(0.45f, 0.55f, 0.3f)), false);
            Ghost(attic, 4, "Ветреница (воздух) — сушильня", 5.5f, 8f, ya);
            Station(attic, "Зеркало обличий (Белена)", 21.5f, 12.4f, 1.2f, 0.2f, 2.0f, ya, paper);
            Ghost(attic, 6, "Белена (превращение) — зеркало, «везде и нигде»", 19.5f, 11f, ya);
            Station(attic, "Старая прялка (пролог)", 17f, 6f, 1.0f, 0.5f, 1.0f, ya, wood);
            Prologue(attic, "Прялка — нити для первой свечи (пролог)", 17f, 6f, ya + 1.05f);

            // Погреб
            // У северной стены: южную полосу погреба (~4,6 м = глубина × 1,28) закрывает от камеры земля двора
            Station(cellar, "Алтарь памяти (Калина)", 18.2f, 15.4f, 2.2f, 0.8f, 1.1f, yc, stone);
            Ghost(cellar, 9, "Калина (некромантия) — алтарь памяти", 18.2f, 13.3f, yc);
        }

        /// <summary>Окна: чьё, где (координаты дома, y — пол этажа), на южной (true) или западной стене; level — 1, 2, 3 (мансарда), 0 — продух погреба</summary>
        private static readonly (string who, float x, float z, float y, bool south, int level)[] Windows =
        {
            ("Чемерица", 5f, 0f, 0f, true, 1), ("Чемерица", 0f, 3.5f, 0f, false, 1),
            ("Рябина, Земляника", 0f, 11.5f, 0f, false, 1), ("Душица, Купава", 19.5f, 0f, 0f, true, 1),
            ("Подорожница (сени)", 15.3f, 0f, 0f, true, 1),
            ("Фиалка", 5f, 0f, FloorH, true, 2), ("Фиалка", 0f, 3.5f, FloorH, false, 2),
            ("Омела", 0f, 11.5f, FloorH, false, 2), ("Медуница", 19.5f, 0f, FloorH, true, 2),
            ("Ветреница", 0f, 8f, FloorH * 2f + 1f, false, 3),
            ("Калина (продух погреба)", 20f, 0f, -1.2f, true, 0),
        };

        /// <summary>Окна только кита — на северной и восточной стенах (изнутри это задние стены в кадре: свет из окна оживляет
        /// пустую комнату). Только там, где у стены нет станков, полок и стены рода: x, z — координаты дома, y — пол этажа</summary>
        private static readonly (string room, float x, float z, float y, bool alongX)[] BackWindows =
        {
            ("Кухня", HouseW, 3f, 0f, false), ("Кладовая", HouseW, 14.5f, 0f, false),
            ("Светлица", HouseW, 3.5f, FloorH, false), ("Детская", HouseW, 12f, FloorH, false),
            ("Кабинет", 5f, HouseD, FloorH, true), ("Детская", 19f, HouseD, FloorH, true),
        };

        /// <summary>Окна, ставшие модулем кита (стекло — в стене): метка остаётся без своего стекла</summary>
        private static readonly HashSet<int> kitWindows = new();

        private static void BuildWindows(Transform f1, Transform f2, Transform attic)
        {
            // Стекло на материале MI_WindowGlass* — его зажигает ночью WindowGlow3D (Д8); без кита — прежнее тёмное
            var glass = kitOn ? AssetDatabase.LoadAssetAtPath<Material>("Assets/Art/Generated/Materials/House/MI_WindowGlass_House.mat") : null;
            if (glass == null) glass = Mat("Manor_WindowDark", new Color(0.12f, 0.16f, 0.22f));
            for (int i = 0; i < Windows.Length; i++)
            {
                var (who, x, z, y, south, level) = Windows[i];
                var p = level == 2 ? f2 : level == 3 ? attic : f1;
                var size = south ? new Vector3(1.2f, 1.4f, 0.08f) : new Vector3(0.08f, 1.4f, 1.2f);
                var off = south ? new Vector3(0f, 0f, -0.25f) : new Vector3(-0.25f, 0f, 0f);
                var go = Box(p, $"Window ({who})", ToLocal(x, z, y + 1.6f) + off, size, glass, false);
                if (kitWindows.Contains(i))
                {
                    Object.DestroyImmediate(go.GetComponent<MeshRenderer>());
                    Object.DestroyImmediate(go.GetComponent<MeshFilter>());
                }
                Mark(go, LevelMarker3D.Kind.Window, 0, $"Окно {who}: ночью горит, когда она дома (Д14)");
            }
        }

        // --- Кит дома (HouseKit3D): модули 2 м, развёртка в метрах ----------------------------------

        private static bool kitOn;

        // Должно совпадать с build_house_kit.py (KNEE_H, GABLE_WIN_C): высота стены чердака под низом ската у карниза
        private static float KneeH => 1f + 0.6f * Mathf.Tan(35f * Mathf.Deg2Rad) - 0.15f / Mathf.Cos(35f * Mathf.Deg2Rad);
        private const float GableWindowC = 2.6f;
        private static float CellarWallH => kitOn ? FloorH - 0.15f : FloorH; // Верх — под полом 1-го этажа (не в одной плоскости с ним)

        private static GameObject KitPrefab(string n) => AssetDatabase.LoadAssetAtPath<GameObject>($"{HouseKit3D.PrefabFolder}/{n}.prefab");

        private static GameObject Kit(Transform parent, string prefab, string name, Vector3 local, float rotY, Vector3 scale)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(KitPrefab(prefab), parent);
            go.name = name;
            go.transform.localPosition = local;
            go.transform.localRotation = Quaternion.Euler(0f, rotY, 0f);
            go.transform.localScale = scale;
            return go;
        }

        /// <summary>Стена из модулей: отрезок делится на целое число модулей (чуть растянутых — повтор текстуры остаётся
        /// один на модуль, швов нет); в проёме — модуль-перемычка; где стоит окно из Windows — модуль с окном:
        /// «заколочено» включено (дом пуст), «ставни открыты» — выключенный вариант для возвращения сестры</summary>
        private static void KitLine(Transform parent, string name, bool alongX, float fixedCoord, float s0, float s1, float y, float h, float t,
            (float from, float to)[] doors, int outward, bool plinth, bool stone)
        {
            bool outer = t >= 0.35f;
            // Модуль смотрит наружу +Z: по X — юг 180°, север 0°; по Z — запад −90°, восток 90°
            float rot = alongX ? (outward < 0 ? 180f : 0f) : (outward < 0 ? -90f : 90f);
            string solid = stone ? "Wall_Stone_2m" : outer ? "Wall_Ext_2m" : "Wall_Int_2m";
            float kitT = stone ? 0.5f : outer ? 0.4f : 0.25f;
            // Стыки без наложения (иначе грани в одной плоскости мерцают): наружные — до углового столба, погреб — угол
            // за стенами вдоль X, коленные — до фронтона, внутренние — до лица наружной (0,2) или внутренней (0,125) стены
            float Trim(float end)
            {
                bool boundary = Mathf.Abs(end) < 0.01f || Mathf.Abs(end - HouseW) < 0.01f || Mathf.Abs(end - HouseD) < 0.01f;
                if (stone) return alongX ? 0f : 0.2f;
                if (outer) return h < 2.5f ? 0.2f : boundary ? 0.23f : 0f;
                return boundary ? 0.2f : 0.125f;
            }
            s0 += Trim(s0);
            s1 -= Trim(s1);
            var segs = new List<(float a, float b, bool door)>();
            float cur = s0;
            if (doors != null)
                foreach (var (from, to) in doors) { segs.Add((cur, from, false)); segs.Add((from, to, true)); cur = to; }
            segs.Add((cur, s1, false));
            int i = 0;
            Vector3 At(float c) { var p = alongX ? H(c, fixedCoord) : H(fixedCoord, c); return new Vector3(p.x, y, p.y); }
            foreach (var (a, b, door) in segs)
            {
                float len = b - a;
                if (len < 0.05f) continue;
                if (door)
                {
                    Kit(parent, outer ? "Wall_Ext_Door_2m" : "Wall_Int_Door_2m", $"{name}_{i++} (проём)", At((a + b) * 0.5f), rot,
                        new Vector3(len / 2f, h / WallH, t / kitT));
                    continue;
                }
                int n = Mathf.Max(1, Mathf.RoundToInt(len / 2f));
                float l = len / n;
                for (int k = 0; k < n; k++)
                {
                    float c = a + (k + 0.5f) * l;
                    var scale = new Vector3(l / 2f, h / WallH, t / kitT);
                    int win = outer && !stone ? FindWindow(alongX, fixedCoord, y, c, l, h) : -1;
                    var wall = Kit(parent, win >= 0 ? "Wall_Ext_Window_2m" : solid, $"{name}_{i++}", At(c), rot, scale);
                    if (Mathf.Abs(y - FloorH) < 0.01f) Wallpaper(wall); // 2-й этаж — «ум и забота» (библиотека, кабинет): выцветшие обои
                    if (win >= 0)
                    {
                        if (win < BackWindowBase) kitWindows.Add(win);
                        // Внутри Visual_Upper: когда стена опущена до цоколя (героиня на этаже), доски и ставни прячутся с верхом
                        var upper = wall.transform.Find("Visual_Upper") ?? wall.transform;
                        Kit(upper, "Window_Nalichnik", "Наличник", Vector3.zero, 0f, Vector3.one);
                        Kit(upper, "Window_Boarded", "State_Boarded (дом пуст)", Vector3.zero, 0f, Vector3.one);
                        Kit(upper, "Shutters_Open", "State_Open (сестра дома)", Vector3.zero, 0f, Vector3.one).SetActive(false);
                    }
                    if (plinth) Kit(parent, "Plinth_2m", $"{name}_Plinth_{k}", At(c), rot, new Vector3(l / 2f, 1f, 1f));
                }
            }
        }

        private const int BackWindowBase = 1000; // FindWindow: индексы BackWindows — с этого числа

        /// <summary>Обои вместо побелки на верхней части стены (цоколь — доска)</summary>
        private static void Wallpaper(GameObject wall)
        {
            var upper = wall.transform.Find("Visual_Upper");
            var paper = AssetDatabase.LoadAssetAtPath<Material>("Assets/Art/Generated/Materials/House/M_wallpaper_faded.mat");
            if (upper == null || paper == null) return;
            var r = upper.GetComponent<MeshRenderer>();
            var mats = r.sharedMaterials;
            for (int i = 0; i < mats.Length; i++) if (mats[i] != null && mats[i].name == "M_wall_plaster") mats[i] = paper;
            r.sharedMaterials = mats;
        }

        /// <summary>Индекс окна на этой стене в модуле с центром c и длиной l: Windows — как есть, BackWindows — с BackWindowBase; −1 — нет</summary>
        private static int FindWindow(bool alongX, float fixedCoord, float y, float c, float l, float h)
        {
            if (h < 2.5f) return -1;
            for (int i = 0; i < BackWindows.Length; i++)
            {
                var b = BackWindows[i];
                if (Mathf.Abs(b.y - y) > 0.01f || b.alongX != alongX) continue;
                float bf = alongX ? b.z : b.x, bs = alongX ? b.x : b.z;
                if (Mathf.Abs(bf - fixedCoord) < 0.01f && Mathf.Abs(bs - c) <= l * 0.5f) return BackWindowBase + i;
            }
            for (int i = 0; i < Windows.Length; i++)
            {
                var w = Windows[i];
                if (w.level == 0 || Mathf.Abs(w.y - y) > 0.01f || w.south != alongX) continue;
                float wf = alongX ? w.z : w.x, ws = alongX ? w.x : w.z;
                if (Mathf.Abs(wf - fixedCoord) < 0.01f && Mathf.Abs(ws - c) <= l * 0.5f) return i;
            }
            return -1;
        }

        private static void KitPost(Transform parent, string name, float x, float z, float y, float h)
        {
            var p = H(x, z);
            Kit(parent, "Corner_Post", name, new Vector3(p.x, y, p.y), 0f, new Vector3(1f, h / WallH, 1f));
        }


        // --- Двор --------------------------------------------------------------------------------

        private static void BuildYard(Transform root, Parts parts)
        {
            var yard = Group(root, "Yard");
            var stoneMat = Mat("World_Rock", new Color(0.45f, 0.45f, 0.48f));
            for (int i = 0; i < 3; i++)
                Wall(yard, $"GardenBed_{i}", new Vector2(GardenRect.xMin + 1.3f + i * 2.7f, GardenRect.center.y), 0f,
                    new Vector3(1.5f, 0.3f, GardenRect.height - 0.6f), WallBlock3D.Style.Wood);
            Mark(Marker(yard, "Огород (Земляника)", GardenRect.center).gameObject, LevelMarker3D.Kind.GhostPlace, 2, "Огород — место Земляники во дворе");
            var spring = Cylinder(yard, "Родник / колодец (Купава)", SpringCenter, 1.6f, 0.9f, stoneMat);
            spring.layer = wallLayer;
            Mark(spring, LevelMarker3D.Kind.GhostPlace, 3, "Колодец у огорода; когда Купава дома — родник");
            var stones = Group(yard, "RitualStones");
            for (int i = 0; i < 9; i++)
            {
                float a = i * 40f * Mathf.Deg2Rad;
                var p = RitualCenter + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * 3.5f;
                float h = 1.3f + 0.5f * Mathf.Abs(Mathf.Sin(i * 1.7f));
                var s = Box(stones, $"Stone_{i}", new Vector3(p.x, h * 0.5f, p.y), new Vector3(0.7f, h, 0.45f), stoneMat, true);
                s.transform.localRotation = Quaternion.Euler(0f, -a * Mathf.Rad2Deg + 90f, 0f);
                s.layer = wallLayer;
            }
            parts.ritual = Marker(yard, "RitualCircle (круг обряда)", RitualCenter);
            Mark(parts.ritual.gameObject, LevelMarker3D.Kind.Prologue, 0, "Круг обряда (пролог: призыв Рябины)");
            var grave = Box(yard, "Могила Рябины", new Vector3(GraveCenter.x, 0.55f, GraveCenter.y), new Vector3(0.9f, 1.1f, 0.3f), Mat("Z1_StoneDark", new Color(0.22f, 0.22f, 0.25f)), true);
            grave.layer = wallLayer;
            Mark(grave, LevelMarker3D.Kind.Grave, 1, "Родовая могила Рябины (дар Огня, пролог)");
            for (int i = 0; i < 6; i++)
            {
                float a = i * 60f * Mathf.Deg2Rad;
                var p = TeleportCenter + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * 2f;
                Box(yard, $"Камень путей {i}", new Vector3(p.x, 0.35f, p.y), new Vector3(0.5f, 0.7f, 0.5f), stoneMat, true).layer = wallLayer;
            }
            Mark(Marker(yard, "Камни путей (Подорожница)", TeleportCenter).gameObject, LevelMarker3D.Kind.GhostPlace, 11, "Камни путей — Телепортация, у калитки");
            var hive = Box(yard, "Разбитый улей (пролог)", new Vector3(BeehiveCenter.x, 0.45f, BeehiveCenter.y), new Vector3(0.8f, 0.9f, 0.8f), Mat("World_Hay", new Color(0.78f, 0.66f, 0.33f)), true);
            Mark(hive, LevelMarker3D.Kind.Prologue, 0, "Разбитый улей — воск для первой свечи (пролог)");
            var hay = Mat("World_Hay", new Color(0.78f, 0.66f, 0.33f));
            Box(yard, "Hay_0", new Vector3(-18.5f, 0.7f, -9f), new Vector3(2f, 1.4f, 2f), hay, true, PrimitiveType.Sphere).layer = wallLayer;
            Box(yard, "Hay_1", new Vector3(-16.5f, 0.6f, -12.5f), new Vector3(1.8f, 1.2f, 1.8f), hay, true, PrimitiveType.Sphere).layer = wallLayer;
            var shedWood = Mat("World_Shed", new Color(0.42f, 0.3f, 0.2f));
            Box(yard, "Shed (сарай, C8)", new Vector3(ShedRect.center.x, 1.2f, ShedRect.center.y), new Vector3(ShedRect.width, 2.4f, ShedRect.height), shedWood, true).layer = wallLayer;
            Box(yard, "Shed_Roof", new Vector3(ShedRect.center.x, 2.6f, ShedRect.center.y), new Vector3(ShedRect.width + 0.5f, 0.3f, ShedRect.height + 0.5f), Mat("World_Trunk", new Color(0.35f, 0.25f, 0.17f)), false);
        }

        /// <summary>Свободные места участка для декора (координаты корня)</summary>
        public static bool IsReserved(Vector2 p)
        {
            if (Expand(HouseRect, 1.5f).Contains(p) || Expand(GardenRect, 0.8f).Contains(p) || Expand(ShedRect, 1f).Contains(p)) return true;
            if ((p - RitualCenter).sqrMagnitude < 5f * 5f || (p - SpringCenter).sqrMagnitude < 2.5f * 2.5f || (p - TeleportCenter).sqrMagnitude < 3.2f * 3.2f) return true;
            if ((p - GraveCenter).sqrMagnitude < 2f * 2f || (p - BeehiveCenter).sqrMagnitude < 1.5f * 1.5f) return true;
            if (p.x < -15f && p.y < -6f) return true; // Сено
            foreach (var (a, b) in PathSegments) if (HomeLayout3D.DistToSegment(p, a, b) < 1.8f) return true;
            return false;
        }

        /// <summary>Тропа: дверь → калитка (корень)</summary>
        public static readonly (Vector2, Vector2)[] PathSegments =
        {
            (new Vector2(-8f, -1.5f), new Vector2(-8f, -7f)),
            (new Vector2(-8f, -7f), new Vector2(2f, -13f)),
            (new Vector2(2f, -13f), new Vector2(2f, -HalfD + 0.5f)),
        };

        public static bool InsideYard(Vector2 p) => Mathf.Abs(p.x) < HalfW && Mathf.Abs(p.y) < HalfD;

        // --- Детали ------------------------------------------------------------------------------

        private static Rect Expand(Rect r, float m) => new Rect(r.xMin - m, r.yMin - m, r.width + 2f * m, r.height + 2f * m);
        private static Vector3 ToLocal(float hx, float hz, float y) { var p = H(hx, hz); return new Vector3(p.x, y, p.y); }

        private static GameObject Station(Transform parent, string name, float hx, float hz, float w, float d, float h, float y, Material m)
        {
            var go = Box(parent, name, ToLocal(hx, hz, y + h * 0.5f), new Vector3(w, h, d), m, true);
            go.layer = wallLayer;
            return go;
        }

        /// <summary>Сцена призрака: круг 2,5 м на полу + метка (Д16)</summary>
        private static void Ghost(Transform parent, int id, string note, float hx, float hz, float y, float diameter = 2.5f)
        {
            var disk = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            Object.DestroyImmediate(disk.GetComponent<Collider>());
            disk.name = $"Место сестры {id}: {note}";
            disk.transform.SetParent(parent, false);
            disk.transform.localPosition = ToLocal(hx, hz, y + 0.02f);
            disk.transform.localScale = new Vector3(diameter, 0.005f, diameter);
            disk.GetComponent<Renderer>().sharedMaterial = Mat("Manor_GhostPlace", new Color(0.75f, 0.85f, 1f));
            Mark(disk, LevelMarker3D.Kind.GhostPlace, id, note);
        }

        private static void Prologue(Transform parent, string note, float hx, float hz, float y)
        {
            var go = Box(parent, note, ToLocal(hx, hz, y + 0.1f), new Vector3(0.35f, 0.15f, 0.25f), Mat("Manor_Prologue", new Color(0.9f, 0.7f, 0.25f)), false);
            Mark(go, LevelMarker3D.Kind.Prologue, 0, note);
        }

        private static void Room(Transform parent, string name, float hx, float hz, float y)
        {
            var go = Marker(parent, "Room: " + name, H(hx, hz));
            go.localPosition = new Vector3(go.localPosition.x, y, go.localPosition.z);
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

        private static GameObject Wall(Transform parent, string name, Vector2 p, float y, Vector3 size, WallBlock3D.Style style) =>
            WallBlocks3D.Create(parent, name, new Vector3(p.x, y, p.y), size, style, wallLayer, false).gameObject;

        private static GameObject Box(Transform parent, string name, Vector3 local, Vector3 size, Material m, bool collider, PrimitiveType type = PrimitiveType.Cube)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = local;
            go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = m;
            if (!collider) Object.DestroyImmediate(go.GetComponent<Collider>());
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

        private static Material Mat(string name, Color color) => LevelPieces3DBuilder.BuildAssets.Lit(name, color);
    }
}
