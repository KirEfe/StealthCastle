using System.Collections.Generic;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// L9.2: дом v4 — ведьмина изба с башней (LEVEL_DESIGN_RULES.md, «Дом v4»; схема Concepts/LevelDesign/Home_plan_v4.svg).
    /// Корпус 12 × 9,5 м: 1-й этаж — один зал (котёл на «круге года», очаг с гримуаром, лечебница, лестница вдоль восточной
    /// стены); мансарда под крутой крышей (50°, конёк с юга на север): светёлка, галерея, проём в два света над залом;
    /// восьмигранная башня у северной стены (внизу кладовая, наверху кабинет Омелы) под кривой шатровой крышей;
    /// погреб Калины под западной половиной — вход со двора. Участок 28 × 24 м.
    /// Координаты — корня (центр участка); дом — от его юго-западного угла (H). Этажность и «стены вниз» — HouseFloors3D.
    /// interior = false — только наружность (фасад в лесу): без полов, мебели, погреба и HouseFloors3D.
    /// </summary>
    public static class HomeCottage3D
    {
        // --- Участок ---------------------------------------------------------------------------
        public const float HalfW = 14f, HalfD = 12f;                       // 28 × 24 м
        public static readonly Vector2 GateCenter = new Vector2(-5f, -HalfD);
        public const float GateWidth = 3f;
        public static readonly Vector2 GateInside = new Vector2(-5f, -HalfD + 2.2f);
        public static readonly Rect GardenRect = new Rect(4f, -6f, 7f, 6f);
        public static readonly Vector2 SpringCenter = new Vector2(8f, 3f);
        public static readonly Vector2 RitualCenter = new Vector2(8f, 8f);
        public static readonly Vector2 GraveCenter = new Vector2(12.2f, 10.6f);
        public static readonly Vector2 BeehiveCenter = new Vector2(6.5f, -9f);
        public static readonly Rect WoodpileRect = new Rect(-13.3f, -1f, 1.4f, 4f);
        public static readonly Rect HerbRackRect = new Rect(-13f, -8.5f, 0.4f, 3f);

        // --- Дом -------------------------------------------------------------------------------
        public static readonly Vector2 HouseOrigin = new Vector2(-10f, -5.5f);   // Юго-западный угол корпуса
        public const float HouseW = 12f, HouseD = 9.5f;
        public const float FloorH = 3.4f, WallH = 3.0f;                       // Этаж = стены 3,0 + перекрытие 0,4 (уютнее и меньше прячет пол)
        public const float CellarH = 2.8f;
        public const float StairAngle = 28f, StairWidth = 2f;
        public const float RoofPitch = 50f, Knee = 1.5f, Overhang = 0.6f; // Колено 1,5 м: над лестницей и галереей у восточной стены — высота ≥ 2 м
        public static readonly Vector2 TowerCenter = new Vector2(10f, 12.5f);    // Координаты дома: башня у северной стены
        public const float TowerApothem = 3f;                                  // Восьмигранник 6 м между гранями
        public static readonly (float from, float to) TowerDoor = (9.1f, 10.9f);
        public static readonly (float from, float to) FrontDoor = (4f, 6f);
        public static readonly (float from, float to) CellarDoor = (1.5f, 3.5f);
        private const float KitWallH = 3.2f;                                   // Высота модулей кита стен (масштаб по Y = h / KitWallH)

        public static Rect HouseRect => new Rect(HouseOrigin.x, HouseOrigin.y, HouseW, HouseD);
        public static Vector2 H(float x, float z) => HouseOrigin + new Vector2(x, z);
        public static Vector2 DoorCenter => H((FrontDoor.from + FrontDoor.to) * 0.5f, 0f);
        public static Vector2 WakePoint => H(1.7f, 7.6f);                     // У лавки у очага
        private static float StairRun(float rise) => rise / Mathf.Tan(StairAngle * Mathf.Deg2Rad);
        private static float Slope => Mathf.Tan(RoofPitch * Mathf.Deg2Rad);
        /// <summary>Спуск в погреб со двора (координаты дома): над ним в земле — дыра</summary>
        public static Rect CellarRampRect => new Rect(1.3f, HouseD, 2.4f, StairRun(CellarH) - 0.1f); // Земля чуть заходит на верх пандуса — без щели
        /// <summary>Где в земле нужны дыры (координаты корня): корпус и спуск в погреб</summary>
        public static Rect[] HoleRects => new[] { HouseRect, Shift(CellarRampRect) };

        private static int wallLayer, groundLayer;
        private static bool kitOn, interiorOn;

        public class Parts
        {
            public Transform root, gate, gateInside, wake, ritual, house;
            public GameObject bed, chest, board;
        }

        public static Parts Build(Transform root, bool interior = true)
        {
            var kit = LevelKit3D.Find();
            wallLayer = PieceAuthoring3D.LayerOrDefault(kit.wallLayer);
            groundLayer = PieceAuthoring3D.LayerOrDefault(kit.groundLayer);
            kitOn = KitPrefab("Wall_Ext_2m") != null;
            interiorOn = interior;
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
            for (int i = 0; i < 4; i++) Wall(fence, $"Fence_N{i}", new Vector2(-HalfW + 3.5f + i * 7f, HalfD), 0f, new Vector3(7f, 1f, 0.2f), st);
            for (int i = 0; i < 3; i++)
            {
                Wall(fence, $"Fence_W{i}", new Vector2(-HalfW, -HalfD + 4f + i * 8f), 0f, new Vector3(0.2f, 1f, 8f), st);
                Wall(fence, $"Fence_E{i}", new Vector2(HalfW, -HalfD + 4f + i * 8f), 0f, new Vector3(0.2f, 1f, 8f), st);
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
            var house = Group(root, "House");
            parts.house = house;
            var floors = interiorOn ? house.gameObject.AddComponent<HouseFloors3D>() : null;
            var floorMat = Mat("Manor_Floor", new Color(0.45f, 0.33f, 0.22f));
            var cellarMat = Mat("Manor_CellarFloor", new Color(0.3f, 0.28f, 0.26f));
            var stairMat = Mat("Manor_Stairs", new Color(0.55f, 0.4f, 0.26f));

            var cellar = interiorOn ? Level(house, floors, "Cellar (погреб Калины)", -CellarH) : null;
            var f1 = Level(house, floors, "Floor1 (зал)", 0f);
            var f2 = Level(house, floors, "Mansard (мансарда и кабинет в башне)", FloorH);

            if (interiorOn)
            {
                // Перекрытия (слой Ground — по ним ходят)
                Slab(cellar.root, "Floor", Shift(new Rect(0f, 0f, 6f, HouseD)), -CellarH, 0.3f, cellarMat);
                // Под восточной половиной погреба нет — земля (иначе из погреба видна пустота под домом)
                Box(cellar.root, "Земля под залом", ToLocal(9.1f, HouseD * 0.5f, -1.5f), new Vector3(5.8f, 2.6f, HouseD), Mat("Manor_Earth", new Color(0.2f, 0.16f, 0.12f)), true);
                Slab(f1.root, "Floor", HouseRect, 0f, 0.15f, floorMat);
                Slab(f2.root, "Floor_Svetyolka", Shift(new Rect(0f, 0f, 6f, HouseD)), FloorH, 0.4f, floorMat);
                float gz = 1.2f + StairRun(FloorH);                                     // Верх лестницы — край галереи
                Slab(f2.root, "Floor_Gallery", Shift(new Rect(6f, gz, HouseW - 6f, HouseD - gz)), FloorH, 0.4f, floorMat);
                Disc(f1.root, "Tower_Floor1", TowerCenter, 0.03f, 0.1f, floorMat);
                Disc(f2.root, "Tower_Floor2 (кабинет)", TowerCenter, FloorH, 0.4f, floorMat);
                var sill = Box(f2.root, "Порог в башню", ToLocal(10f, HouseD + 0.25f, FloorH - 0.2f), new Vector3(2.2f, 0.4f, 0.9f), floorMat, true);
                sill.layer = groundLayer;
                // Лестница вдоль восточной стены — вглубь, на север (Д23); снизу подход сбоку, с запада
                Ramp(f1.root, "Stairs (на мансарду)", H(11f, 1.2f), 0f, +1, StairWidth, FloorH, stairMat);
                var guard = Box(f1.root, "Обшивка лестницы (под маршем не пройти)", ToLocal(9.92f, 5.3f, 0.55f), new Vector3(0.15f, 1.1f, 4.6f), stairMat, true);
                guard.layer = wallLayer;
                var wood = Mat("Manor_Wood", new Color(0.5f, 0.35f, 0.22f));
                Box(f2.root, "Перила галереи", ToLocal(7.95f, gz, FloorH + 0.5f), new Vector3(3.9f, 1f, 0.12f), wood, true).layer = wallLayer;
                Box(f2.root, "Перила светёлки (над залом)", ToLocal(6f, gz * 0.5f, FloorH + 0.5f), new Vector3(0.12f, 1f, gz - 0.2f), wood, true).layer = wallLayer;
                Ramp(cellar.root, "Спуск в погреб (со двора)", H(2.5f, HouseD), -CellarH, +1, StairWidth, CellarH, stairMat);
            }

            // Стены корпуса, 1-й этаж: южная и западная — опускаются до цоколя (Д19), северная и восточная — всегда
            Seg(f1.lowWalls, "Out_S", new Vector2(0f, 0f), new Vector2(HouseW, 0f), 0f, WallH, Vector2.down, new[] { FrontDoor }, true);
            Seg(f1.lowWalls, "Out_W", new Vector2(0f, 0f), new Vector2(0f, HouseD), 0f, WallH, Vector2.left, null, true);
            Seg(f1.keep, "Out_N", new Vector2(0f, HouseD), new Vector2(HouseW, HouseD), 0f, WallH, Vector2.up, new[] { TowerDoor }, true);
            Seg(f1.keep, "Out_E", new Vector2(HouseW, 0f), new Vector2(HouseW, HouseD), 0f, WallH, Vector2.right, null, true);
            if (kitOn)
            {
                KitPost(f1.lowWalls, "Corner_SW", 0f, 0f, 0f, WallH);
                KitPost(f1.keep, "Corner_SE", HouseW, 0f, 0f, WallH);
                KitPost(f1.keep, "Corner_NW", 0f, HouseD, 0f, WallH);
                KitPost(f1.keep, "Corner_NE", HouseW, HouseD, 0f, WallH);
            }
            // Мансарда: коленные стены у карнизов, фронтоны на юге (окно светёлки) и на севере (дверь в башню)
            Seg(f2.lowWalls, "Knee_W", new Vector2(0f, 0f), new Vector2(0f, HouseD), FloorH, Knee, Vector2.left, null, false);
            Seg(f2.keep, "Knee_E", new Vector2(HouseW, 0f), new Vector2(HouseW, HouseD), FloorH, Knee, Vector2.right, null, false);
            Gable(f2.lowWalls, "Gable_S", 0f, null);
            Gable(f2.lowWalls, "Gable_N", HouseD, TowerDoor);                               // Тоже опускается: иначе закрывает кабинет в башне
            if (interiorOn)
            {
                // Погреб: камень ниже земли; дверь — в северной стене, к спуску со двора
                float ch = CellarH - 0.15f;
                Seg(cellar.lowWalls, "Cellar_S", new Vector2(0f, 0f), new Vector2(6f, 0f), -CellarH, ch, Vector2.down, null, false, true);
                Seg(cellar.lowWalls, "Cellar_W", new Vector2(0f, 0f), new Vector2(0f, HouseD), -CellarH, ch, Vector2.left, null, false, true);
                Seg(cellar.keep, "Cellar_N", new Vector2(0f, HouseD), new Vector2(6f, HouseD), -CellarH, ch, Vector2.up, new[] { CellarDoor }, false, true);
                Seg(cellar.keep, "Cellar_E", new Vector2(6f, 0f), new Vector2(6f, HouseD), -CellarH, ch, Vector2.right, null, false, true);
            }
            var roof = BuildRoof(house);
            BuildTower(f1, f2, roof);
            if (floors != null) floors.roof = roof;
            if (interiorOn) BuildRooms(parts, f1.root, f2.root, cellar.root);
            BuildWindowMarkers(f1.root, f2.root);

            if (floors != null)
            {
                // Площадь этажности — корпус с башней (иначе в кладовой башни над головой оставался бы её 2-й этаж)
                var a = house.parent.TransformPoint(new Vector3(HouseOrigin.x, 0f, HouseOrigin.y));
                float top = TowerCenter.y + TowerApothem / Mathf.Cos(22.5f * Mathf.Deg2Rad);
                floors.footprint = new Rect(a.x, a.z, Mathf.Max(HouseW, TowerCenter.x + TowerApothem + 0.4f), top);
            }
        }

        /// <summary>Башня: восемь граней (южная — общая со стеной корпуса), два яруса по этажу, шатёр-«шляпа» с надломом</summary>
        public const float TowerTopH = 2.6f;                                     // Декоративный 3-й ярус: шатёр поднимается над коньком (с камеры башню видно)

        private static void BuildTower(Lvl f1, Lvl f2, Transform roof)
        {
            float R = TowerApothem / Mathf.Cos(22.5f * Mathf.Deg2Rad);
            for (int i = 0; i < 8; i++)
            {
                float a0 = (-90f + 45f * i - 22.5f) * Mathf.Deg2Rad, a1 = (-90f + 45f * i + 22.5f) * Mathf.Deg2Rad, an = (-90f + 45f * i) * Mathf.Deg2Rad;
                var p0 = TowerCenter + new Vector2(Mathf.Cos(a0), Mathf.Sin(a0)) * R;
                var p1 = TowerCenter + new Vector2(Mathf.Cos(a1), Mathf.Sin(a1)) * R;
                var n = new Vector2(Mathf.Cos(an), Mathf.Sin(an));
                bool lowered = n.x + n.y < -0.1f;                                     // К камере (запад, юго-запад) — опускаются
                bool omelaWindow = i == 6 || i == 7;                                  // Окна кабинета Омелы — на видимые грани
                Seg(roof, $"Tower3_{i}", p0, p1, FloorH + WallH, TowerTopH, n, null, false, false, i == 6 || i == 7 || i == 0);
                if (kitOn) KitPost(roof, $"Tower_Post3_{i}", p1.x, p1.y, FloorH + WallH, TowerTopH);
                if (i == 0) continue;                                                 // Южная грань ниже — общая со стеной корпуса
                Seg(lowered ? f1.lowWalls : f1.keep, $"Tower1_{i}", p0, p1, 0f, WallH, n, null, true, false, false);
                Seg(lowered ? f2.lowWalls : f2.keep, $"Tower2_{i}", p0, p1, FloorH, WallH, n, null, false, false, omelaWindow);
                if (kitOn)
                {
                    KitPost(f1.keep, $"Tower_Post1_{i}", p1.x, p1.y, 0f, WallH);
                    KitPost(f2.keep, $"Tower_Post2_{i}", p1.x, p1.y, FloorH, WallH);
                }
            }
        }

        // --- Крыша --------------------------------------------------------------------------------

        private static Transform BuildRoof(Transform house)
        {
            var roof = Group(house, "Roof");
            var roofMat = KitMaterial("Roof_Panel_2x2", "roof_shingles") ?? Mat("Manor_Roof", new Color(0.3f, 0.26f, 0.36f));
            float eaveY = FloorH + Knee, half = HouseW * 0.5f + Overhang;
            float edgeY = eaveY - Overhang * Slope, ridgeY = eaveY + HouseW * 0.5f * Slope;
            float slopeLen = half / Mathf.Cos(RoofPitch * Mathf.Deg2Rad), depth = HouseD + Overhang * 2f;
            foreach (int side in new[] { -1, 1 }) // −1 — западный скат (поднимается к востоку), +1 — восточный
            {
                var c = H(HouseW * 0.5f + side * half * 0.5f, HouseD * 0.5f);
                var pitch = Group(roof, side < 0 ? "Roof_W" : "Roof_E");
                pitch.localPosition = new Vector3(c.x, (edgeY + ridgeY) * 0.5f, c.y);
                pitch.localRotation = Quaternion.Euler(-RoofPitch, side < 0 ? 90f : -90f, 0f);
                if (kitOn)
                {
                    int nx = Mathf.RoundToInt(depth / 2f), nz = Mathf.Max(1, Mathf.RoundToInt(slopeLen / 2f));
                    for (int ix = 0; ix < nx; ix++)
                    for (int iz = 0; iz < nz; iz++)
                        Kit(pitch, "Roof_Panel_2x2", $"Panel_{ix}_{iz}", new Vector3(-depth * 0.5f + (ix + 0.5f) * depth / nx, 0.15f, -slopeLen * 0.5f + (iz + 0.5f) * slopeLen / nz),
                            0f, new Vector3(depth / nx / 2f, 1f, slopeLen / nz / 2f));
                }
                else Box(pitch, "Slab", new Vector3(0f, 0.15f, 0f), new Vector3(depth, 0.3f, slopeLen), roofMat, false);
            }
            if (kitOn)
            {
                int n = Mathf.RoundToInt(depth / 2f);
                for (int i = 0; i < n; i++)
                {
                    var p = H(HouseW * 0.5f, -Overhang + (i + 0.5f) * depth / n);
                    Kit(roof, "Roof_Ridge_2m", $"Ridge_{i}", new Vector3(p.x, ridgeY + 0.12f, p.y), 90f, new Vector3(depth / n / 2f, 1f, 1f));
                }
                var door = DoorCenter;
                Kit(roof, "Porch_Canopy", "Крыльцо (козырёк над входом)", new Vector3(door.x, 0f, door.y), 180f, Vector3.one);
                var ch = H(HouseW * 0.5f, HouseD - 0.5f);
                Kit(roof, "Chimney", "Труба очага (Рябина)", new Vector3(ch.x, ridgeY - 1.0f, ch.y), 0f, Vector3.one);
            }
            // Шатёр башни: восьмигранная «шляпа» с надломом — силуэт ведьминого дома
            var tc = H(TowerCenter.x, TowerCenter.y);
            var spire = new GameObject("Tower_Spire (шатёр)");
            spire.transform.SetParent(roof, false);
            spire.transform.localPosition = new Vector3(tc.x, FloorH + WallH + TowerTopH, tc.y);
            spire.AddComponent<MeshFilter>().sharedMesh = SpireMesh(TowerApothem / Mathf.Cos(22.5f * Mathf.Deg2Rad) + 0.5f, 7f, new Vector3(0.7f, 0f, 0.5f));
            spire.AddComponent<MeshRenderer>().sharedMaterial = roofMat;
            return roof;
        }

        /// <summary>Восьмигранный шатёр: основание радиуса r, высота h, вершина сдвинута на tilt (надлом); середина — с изгибом</summary>
        private static Mesh SpireMesh(float r, float h, Vector3 tilt)
        {
            var v = new List<Vector3>(); var uv = new List<Vector2>(); var t = new List<int>();
            Vector3 Ring(int i, float k)
            {
                float a = (-90f + 45f * i - 22.5f) * Mathf.Deg2Rad;
                float rr = r * (1f - k) * (k > 0.01f ? 0.82f : 1f);                 // Вогнутый скат: середина уже
                return new Vector3(Mathf.Cos(a) * rr, h * k, Mathf.Sin(a) * rr) + tilt * (k * k);
            }
            var apex = new Vector3(0f, h, 0f) + tilt;
            for (int i = 0; i < 8; i++)
            {
                var a0 = Ring(i, 0f); var a1 = Ring(i + 1, 0f); var m0 = Ring(i, 0.45f); var m1 = Ring(i + 1, 0.45f);
                int b = v.Count;
                v.AddRange(new[] { a0, a1, m1, m0, apex });
                uv.AddRange(new[] { new Vector2(0f, 0f), new Vector2(1.5f, 0f), new Vector2(1.2f, 1.6f), new Vector2(0.3f, 1.6f), new Vector2(0.75f, 3.5f) });
                t.AddRange(new[] { b, b + 3, b + 2, b, b + 2, b + 1, b + 3, b + 4, b + 2 });
            }
            var mesh = new Mesh { name = "Tower_Spire" };
            mesh.SetVertices(v); mesh.SetUVs(0, uv); mesh.SetTriangles(t, 0);
            mesh.RecalculateNormals(); mesh.RecalculateBounds();
            return mesh;
        }

        /// <summary>Фронтон под скат 50°: столбцы-трапеции (верх по скату), проём двери door — снизу до 2,4 м. Коллайдер — сеткой</summary>
        private static void Gable(Transform parent, string name, float z, (float from, float to)? door)
        {
            var cuts = new List<float> { 0f, HouseW * 0.5f, HouseW };
            if (door != null) { cuts.Add(door.Value.from); cuts.Add(door.Value.to); }
            cuts.Sort();
            const float t = 0.3f, doorH = 2.4f;
            float Top(float x) => Knee + Mathf.Min(x, HouseW - x) * Slope;
            var v = new List<Vector3>(); var uv = new List<Vector2>(); var tri = new List<int>();
            void Quad(Vector3 a, Vector3 b, Vector3 c, Vector3 d, Vector2 ua, Vector2 ub, Vector2 uc, Vector2 ud)
            {
                int i = v.Count;
                v.AddRange(new[] { a, b, c, d }); uv.AddRange(new[] { ua, ub, uc, ud });
                tri.AddRange(new[] { i, i + 1, i + 2, i, i + 2, i + 3 });
            }
            for (int k = 0; k + 1 < cuts.Count; k++)
            {
                float x0 = cuts[k], x1 = cuts[k + 1];
                if (x1 - x0 < 0.01f) continue;
                bool inDoor = door != null && x0 >= door.Value.from - 0.01f && x1 <= door.Value.to + 0.01f;
                float yb = inDoor ? doorH : 0f, y0 = Top(x0), y1 = Top(x1);
                if (y0 <= yb && y1 <= yb) continue;
                y0 = Mathf.Max(y0, yb); y1 = Mathf.Max(y1, yb);
                float zf = -t * 0.5f, zb = t * 0.5f;
                // Лицо (к −Z), тыл (+Z), верх по скату, торцы
                Quad(new Vector3(x0, yb, zf), new Vector3(x0, y0, zf), new Vector3(x1, y1, zf), new Vector3(x1, yb, zf),
                    new Vector2(x0, yb) * 0.5f, new Vector2(x0, y0) * 0.5f, new Vector2(x1, y1) * 0.5f, new Vector2(x1, yb) * 0.5f);
                Quad(new Vector3(x1, yb, zb), new Vector3(x1, y1, zb), new Vector3(x0, y0, zb), new Vector3(x0, yb, zb),
                    new Vector2(x1, yb) * 0.5f, new Vector2(x1, y1) * 0.5f, new Vector2(x0, y0) * 0.5f, new Vector2(x0, yb) * 0.5f);
                Quad(new Vector3(x0, y0, zf), new Vector3(x0, y0, zb), new Vector3(x1, y1, zb), new Vector3(x1, y1, zf),
                    new Vector2(x0, 0f) * 0.5f, new Vector2(x0, t) * 0.5f, new Vector2(x1, t) * 0.5f, new Vector2(x1, 0f) * 0.5f);
                Quad(new Vector3(x0, yb, zb), new Vector3(x0, y0, zb), new Vector3(x0, y0, zf), new Vector3(x0, yb, zf),
                    new Vector2(0f, yb) * 0.5f, new Vector2(0f, y0) * 0.5f, new Vector2(t, y0) * 0.5f, new Vector2(t, yb) * 0.5f);
                Quad(new Vector3(x1, yb, zf), new Vector3(x1, y1, zf), new Vector3(x1, y1, zb), new Vector3(x1, yb, zb),
                    new Vector2(0f, yb) * 0.5f, new Vector2(0f, y1) * 0.5f, new Vector2(t, y1) * 0.5f, new Vector2(t, yb) * 0.5f);
            }
            var mesh = new Mesh { name = name };
            mesh.SetVertices(v); mesh.SetUVs(0, uv); mesh.SetTriangles(tri, 0);
            mesh.RecalculateNormals(); mesh.RecalculateBounds();
            var p = H(0f, z);
            var go = new GameObject(name) { layer = wallLayer };
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(p.x, FloorH, p.y);
            go.AddComponent<MeshCollider>().sharedMesh = mesh;
            var vis = new GameObject("Visual_Upper") { layer = wallLayer };         // Опускается целиком, когда героиня на мансарде (Д19)
            vis.transform.SetParent(go.transform, false);
            vis.AddComponent<MeshFilter>().sharedMesh = mesh;
            vis.AddComponent<MeshRenderer>().sharedMaterial = KitMaterial("Wall_Ext_2m", "boards_ext") ?? Mat("Manor_Gable", new Color(0.55f, 0.45f, 0.35f));
        }

        // --- Стены: отрезок модулями кита (или серыми блоками без кита) ----------------------------

        /// <summary>Окна сестёр на стенах корпуса (координаты дома, y — пол этажа): ночью горят, когда сестра дома (Д14)</summary>
        private static readonly (string who, Vector2 at, float y)[] Windows =
        {
            ("Рябина — зал", new Vector2(2f, 0f), 0f),
            ("Земляника — рассада", new Vector2(8.4f, 0f), 0f),
            ("Зал — над лавкой героини", new Vector2(0f, 8.2f), 0f),
            ("Зал — у лестницы", new Vector2(12f, 4.5f), 0f),
        };

        /// <summary>Отрезок стены a→b (координаты дома) высотой h от y; outward — наружу (поворот модулей), doors — по длине от a</summary>
        private static void Seg(Transform parent, string name, Vector2 a, Vector2 b, float y, float h, Vector2 outward, (float from, float to)[] doors,
            bool plinth, bool stone = false, bool windowHere = false)
        {
            var dir = (b - a).normalized;
            float len = Vector2.Distance(a, b);
            bool axis = Mathf.Abs(dir.x) > 0.99f || Mathf.Abs(dir.y) > 0.99f;
            float trim = axis && h > 2.5f && !stone ? 0.2f : 0f;                     // Прямые стены — до угловых столбов
            float s0 = trim, s1 = len - trim;
            var segs = new List<(float a, float b, bool door)>();
            float cur = s0;
            if (doors != null)
                foreach (var (from, to) in doors)
                {
                    // Проём задан по координате вдоль оси дома — переводим в длину от a
                    float f = Along(a, dir, from), tt = Along(a, dir, to);
                    if (f > tt) (f, tt) = (tt, f);
                    segs.Add((cur, f, false)); segs.Add((f, tt, true)); cur = tt;
                }
            segs.Add((cur, s1, false));
            float rot = Mathf.Atan2(outward.x, outward.y) * Mathf.Rad2Deg;
            int idx = 0;
            foreach (var (c0, c1, door) in segs)
            {
                float l = c1 - c0;
                if (l < 0.05f) continue;
                if (!kitOn)
                {
                    if (door) continue;
                    var mid = a + dir * ((c0 + c1) * 0.5f);
                    var size = Mathf.Abs(dir.x) > Mathf.Abs(dir.y) ? new Vector3(l, h, 0.4f) : new Vector3(0.4f, h, l);
                    Wall(parent, $"{name}_{idx++}", H(mid.x, mid.y), y, size, stone ? WallBlock3D.Style.Stone : WallBlock3D.Style.Wood);
                    continue;
                }
                float kitT = stone ? 0.5f : 0.4f;
                if (door)
                {
                    if (stone) continue;                                              // Погреб: проём без перемычки
                    var mid = a + dir * ((c0 + c1) * 0.5f);
                    Kit(parent, "Wall_Ext_Door_2m", $"{name}_{idx++} (проём)", ToLocal(mid.x, mid.y, y), rot, new Vector3(l / 2f, h / KitWallH, 1f));
                    continue;
                }
                int n = Mathf.Max(1, Mathf.RoundToInt(l / 2f));
                float ml = l / n;
                for (int k = 0; k < n; k++)
                {
                    var c = a + dir * (c0 + (k + 0.5f) * ml);
                    bool win = h > 2.5f && !stone && (windowHere || HasWindow(c, y, ml));
                    var wall = Kit(parent, win ? "Wall_Ext_Window_2m" : stone ? "Wall_Stone_2m" : "Wall_Ext_2m", $"{name}_{idx++}", ToLocal(c.x, c.y, y), rot,
                        new Vector3(ml / 2f, h / KitWallH, 0.4f / kitT));
                    if (win)
                    {
                        var upper = wall.transform.Find("Visual_Upper") ?? wall.transform;
                        Kit(upper, "Window_Nalichnik", "Наличник", Vector3.zero, 0f, Vector3.one);
                        Kit(upper, "Window_Boarded", "State_Boarded (дом пуст)", Vector3.zero, 0f, Vector3.one);
                        Kit(upper, "Shutters_Open", "State_Open (сестра дома)", Vector3.zero, 0f, Vector3.one).SetActive(false);
                    }
                    if (plinth) Kit(parent, "Plinth_2m", $"{name}_Plinth_{k}", ToLocal(c.x, c.y, y), rot, new Vector3(ml / 2f, 1f, 1f));
                }
            }
        }

        private static float Along(Vector2 a, Vector2 dir, float coord) =>
            Mathf.Abs(dir.x) > Mathf.Abs(dir.y) ? (coord - a.x) / dir.x : (coord - a.y) / dir.y;

        private static bool HasWindow(Vector2 c, float y, float l)
        {
            foreach (var w in Windows)
                if (Mathf.Abs(w.y - y) < 0.01f && Vector2.Distance(w.at, c) <= l * 0.5f + 0.01f) return true;
            return false;
        }

        private static void BuildWindowMarkers(Transform f1, Transform f2)
        {
            foreach (var w in Windows)
                Mark(Marker(f1, $"Window ({w.who})", H(w.at.x, w.at.y)).gameObject, LevelMarker3D.Kind.Window, 0, $"Окно: {w.who} (Д14)");
            var glass = AssetDatabase.LoadAssetAtPath<Material>("Assets/Art/Generated/Materials/House/MI_WindowGlass_House.mat") ?? Mat("Manor_WindowDark", new Color(0.12f, 0.16f, 0.22f));
            // Фронтон светёлки — окно на юг; продух погреба Калины — в цоколе; кабинет Омелы — грани башни (модули кита)
            Mark(Box(f2, "Window (светёлка — Земляника)", ToLocal(3f, -0.18f, FloorH + 1.5f), new Vector3(1f, 1.2f, 0.06f), glass, false), LevelMarker3D.Kind.Window, 0, "Окно светёлки во фронтоне (Д14)");
            Mark(Box(f1, "Window (Калина — продух погреба)", ToLocal(2.5f, -0.22f, 0.3f), new Vector3(0.7f, 0.3f, 0.05f), glass, false), LevelMarker3D.Kind.Window, 0, "Продух погреба: холодный свет, когда Калина дома (Д14)");
            Mark(Marker(f2, "Window (Омела — кабинет в башне)", H(TowerCenter.x - 2.6f, TowerCenter.y - 1.2f)).gameObject, LevelMarker3D.Kind.Window, 0, "Окна кабинета Омелы на западных гранях башни (Д14)");
        }

        // --- Комнаты: места сестёр, станки, пролог ---------------------------------------------------

        private static void BuildRooms(Parts parts, Transform f1, Transform f2, Transform cellar)
        {
            var wood = Mat("Manor_Wood", new Color(0.5f, 0.35f, 0.22f));
            var stone = Mat("Manor_Stone", new Color(0.48f, 0.47f, 0.47f));
            var cloth = Mat("Manor_Cloth", new Color(0.55f, 0.28f, 0.26f));
            var paper = Mat("Manor_Paper", new Color(0.85f, 0.8f, 0.68f));
            float y1 = 0f, y2 = FloorH, yc = -CellarH;

            Room(f1, "Зал-очаг", 5f, 5.5f, y1); Room(f1, "Кладовая (башня)", TowerCenter.x, TowerCenter.y, y1);
            Room(f2, "Светёлка", 3f, 4.5f, y2); Room(f2, "Галерея", 8f, 8.6f, y2); Room(f2, "Кабинет Омелы (башня)", TowerCenter.x, TowerCenter.y, y2);
            Room(cellar, "Погреб Калины", 3f, 6f, yc);

            // Зал: сердце — котёл на «круге года», очаг с гримуаром у северной стены (вверху экрана, Д13)
            Station(f1, "Очаг (Рябина)", 6f, HouseD - 0.5f, 3.2f, 0.9f, 1.6f, y1, stone);
            Station(f1, "Дымоход очага", 6f, HouseD - 0.25f, 1.4f, 0.5f, WallH, y1, stone);
            Prologue(f1, "Ниша очага — гримуар (пролог)", 6.9f, HouseD - 0.55f, y1 + 1.0f);
            var wheel = Box(f1, "Колесо года над очагом (стена рода)", ToLocal(6f, HouseD - 0.2f, y1 + 2.35f), new Vector3(1.6f, 0.06f, 1.6f), paper, false, PrimitiveType.Cylinder);
            wheel.transform.localRotation = Quaternion.Euler(90f, 0f, 0f);
            Mark(wheel, LevelMarker3D.Kind.Prologue, 0, "Колесо года: 4 сезона-сестры и омела в центре; сектор оживает, когда сестра дома (Д18)");
            Station(f1, "Котёл (Рябина)", 6f, 5.2f, 1.2f, 1.2f, 0.9f, y1, stone);                // Д21: у двери свободно 4 м вглубь
            var rug = Box(f1, "Круг года (ковёр под котлом)", ToLocal(6f, 5.2f, y1 + 0.01f), new Vector3(3.2f, 0.005f, 3.2f), cloth, false, PrimitiveType.Cylinder);
            Mark(rug, LevelMarker3D.Kind.Room, 0, "Круг года: в обряде сёстры стоят по сезонам, героиня — в центре");
            Ghost(f1, 1, "Рябина (Огонь, Исцеление) — очаг, котёл, лечебница", 8.6f, 7.6f, y1, 2f);
            parts.bed = Station(f1, "Лавка у очага (постель героини)", 1.7f, HouseD - 0.75f, 2.4f, 0.8f, 0.5f, y1, wood);
            parts.wake = Marker(f1, "WakePoint", WakePoint);
            Station(f1, "Полки лечебницы (Рябина)", 0.45f, 5.6f, 0.6f, 3.6f, 2.2f, y1, wood);
            parts.chest = Station(f1, "Сундук у входа", 2f, 0.6f, 1.2f, 0.7f, 0.8f, y1, wood);
            Prologue(f1, "Дневник с медальоном на сундуке (пролог)", 2f, 0.6f, y1 + 0.85f);
            parts.board = Station(f1, "Доска заданий (до уборки S5)", 2f, 0.12f, 1.2f, 0.1f, 1.2f, y1 + 1.3f, wood);
            Station(f1, "Карта леса на стене", 0.12f, 2.6f, 0.1f, 2f, 1.4f, y1 + 0.9f, paper);
            Station(f1, "Рассада на окне (Земляника)", 8.4f, 0.35f, 2.6f, 0.5f, 0.9f, y1, wood);
            Station(f1, "Полки кладовой", TowerCenter.x, TowerCenter.y + 2.45f, 2.4f, 0.5f, 2f, y1, wood);

            // Мансарда: светёлка (прялка, зеркало, потом детская), галерея с травами Ветреницы над залом, кабинет Омелы в башне
            Station(f2, "Старая прялка", 1.8f, 1.6f, 1f, 0.5f, 1f, y2, wood);
            Prologue(f2, "Прялка — нити для первой свечи (пролог)", 1.8f, 1.6f, y2 + 1.05f);
            Station(f2, "Зеркало обличий (Земляника)", 4.6f, HouseD - 0.3f, 1.2f, 0.2f, 2f, y2, paper);
            Ghost(f2, 2, "Земляника (Земля, Превращение) — зеркало; огород и рассада", 3.8f, 7.8f, y2, 2f);
            Mark(Station(f2, "Кровать светёлки", 1f, 5.5f, 0.9f, 1.9f, 0.5f, y2, cloth), LevelMarker3D.Kind.Prologue, 0, "Светёлка — потом спальня героини (решение автора)");
            var herbs = Mat("Manor_Herbs", new Color(0.45f, 0.55f, 0.3f));
            for (int i = 0; i < 3; i++) Box(f2, $"Травы Ветреницы над залом {i}", ToLocal(8f, 2.2f + i * 1.8f, y2 + 2.2f), new Vector3(3.6f, 0.12f, 0.12f), herbs, false);
            Ghost(f2, 3, "Ветреница (Вода, Воздух) — травы над залом; родник во дворе", 7.8f, 8.6f, y2, 1.6f);
            Station(f2, "Стол обряда (Омела)", TowerCenter.x, TowerCenter.y + 1.1f, 2f, 1f, 0.85f, y2, wood);
            Ghost(f2, 5, "Омела (Сотворение) — стол обряда в башне", TowerCenter.x, TowerCenter.y - 0.9f, y2, 2f);

            // Погреб: важное — у северной стены (южную полосу закрывает от камеры земля двора)
            Station(cellar, "Алтарь памяти (Калина)", 4.6f, HouseD - 0.6f, 2f, 0.8f, 1.1f, yc, stone);
            Ghost(cellar, 4, "Калина (Психокинез, Навь) — алтарь памяти, мастерская", 4.4f, 7.2f, yc, 2f);
            Station(cellar, "Верстак мастерской (вещи летают сами)", 5.4f, 4.5f, 0.8f, 2.4f, 0.9f, yc, wood);
        }

        // --- Двор --------------------------------------------------------------------------------

        private static void BuildYard(Transform root, Parts parts)
        {
            var yard = Group(root, "Yard");
            var stoneMat = Mat("World_Rock", new Color(0.45f, 0.45f, 0.48f));
            for (int i = 0; i < 3; i++)
                Wall(yard, $"GardenBed_{i}", new Vector2(GardenRect.xMin + 1.2f + i * 2.3f, GardenRect.center.y), 0f,
                    new Vector3(1.4f, 0.3f, GardenRect.height - 0.6f), WallBlock3D.Style.Wood);
            Mark(Marker(yard, "Огород (Земляника)", GardenRect.center).gameObject, LevelMarker3D.Kind.GhostPlace, 2, "Огород — место Земляники во дворе");
            var spring = Cylinder(yard, "Родник (Ветреница)", SpringCenter, 1.6f, 0.9f, stoneMat);
            spring.layer = wallLayer;
            Mark(spring, LevelMarker3D.Kind.GhostPlace, 3, "Родник у огорода; бьёт, когда Ветреница дома");
            var stones = Group(yard, "RitualStones");
            for (int i = 0; i < 9; i++)
            {
                float a = i * 40f * Mathf.Deg2Rad;
                var p = RitualCenter + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * 3f;
                float h = 1.2f + 0.5f * Mathf.Abs(Mathf.Sin(i * 1.7f));
                var s = Box(stones, $"Stone_{i}", new Vector3(p.x, h * 0.5f, p.y), new Vector3(0.6f, h, 0.4f), stoneMat, true);
                s.transform.localRotation = Quaternion.Euler(0f, -a * Mathf.Rad2Deg + 90f, 0f);
                s.layer = wallLayer;
            }
            parts.ritual = Marker(yard, "RitualCircle (круг обряда)", RitualCenter);
            Mark(parts.ritual.gameObject, LevelMarker3D.Kind.Prologue, 0, "Круг обряда (пролог: призыв Рябины)");
            var grave = Box(yard, "Могила Рябины", new Vector3(GraveCenter.x, 0.55f, GraveCenter.y), new Vector3(0.9f, 1.1f, 0.3f), Mat("Z1_StoneDark", new Color(0.22f, 0.22f, 0.25f)), true);
            grave.layer = wallLayer;
            Mark(grave, LevelMarker3D.Kind.Grave, 1, "Могила Рябины (страница Огня, пролог)");
            var hive = Box(yard, "Разбитый улей (пролог)", new Vector3(BeehiveCenter.x, 0.45f, BeehiveCenter.y), new Vector3(0.8f, 0.9f, 0.8f), Mat("World_Hay", new Color(0.78f, 0.66f, 0.33f)), true);
            Mark(hive, LevelMarker3D.Kind.Prologue, 0, "Разбитый улей — воск для первой свечи (пролог)");
            var logs = Mat("World_Shed", new Color(0.42f, 0.3f, 0.2f));
            Box(yard, "Дровник", new Vector3(WoodpileRect.center.x, 0.8f, WoodpileRect.center.y), new Vector3(WoodpileRect.width, 1.6f, WoodpileRect.height), logs, true).layer = wallLayer;
            Box(yard, "Сушка трав", new Vector3(HerbRackRect.center.x, 0.9f, HerbRackRect.center.y), new Vector3(HerbRackRect.width, 1.8f, HerbRackRect.height), Mat("Manor_Herbs", new Color(0.45f, 0.55f, 0.3f)), true).layer = wallLayer;
            if (interiorOn)
            {
                // Спуск в погреб со двора: подпорные стены с парапетом 1 м (в яму сбоку не упасть)
                var r = CellarRampRect;
                foreach (float x in new[] { r.xMin - 0.15f, r.xMax + 0.15f })
                {
                    var w = Box(yard, "Стенка спуска в погреб", ToLocal(x, r.center.y, (1f - CellarH) * 0.5f), new Vector3(0.3f, CellarH + 1f, r.height), stoneMat, true);
                    w.layer = wallLayer;
                }
                Mark(Marker(yard, "Вход в погреб (со двора)", H(r.center.x, r.yMax)).gameObject, LevelMarker3D.Kind.Room, 0, "Арка погреба Калины: холодный свет из щели");
            }
        }

        /// <summary>Свободные места участка для декора (координаты корня)</summary>
        public static bool IsReserved(Vector2 p)
        {
            if (Expand(HouseRect, 1.5f).Contains(p) || Expand(GardenRect, 0.8f).Contains(p) || Expand(Shift(CellarRampRect), 1f).Contains(p)) return true;
            if ((p - H(TowerCenter.x, TowerCenter.y)).sqrMagnitude < 4.6f * 4.6f) return true;
            if ((p - RitualCenter).sqrMagnitude < 4.5f * 4.5f || (p - SpringCenter).sqrMagnitude < 2.5f * 2.5f) return true;
            if ((p - GraveCenter).sqrMagnitude < 2f * 2f || (p - BeehiveCenter).sqrMagnitude < 1.5f * 1.5f) return true;
            if (Expand(WoodpileRect, 1f).Contains(p) || Expand(HerbRackRect, 1f).Contains(p)) return true;
            foreach (var (a, b) in PathSegments) if (HomeLayout3D.DistToSegment(p, a, b) < 1.8f) return true;
            return false;
        }

        /// <summary>Дорожка из плит: крыльцо → калитка (корень)</summary>
        public static readonly (Vector2, Vector2)[] PathSegments =
        {
            (new Vector2(-5f, -6.5f), new Vector2(-5f, -9f)),
            (new Vector2(-5f, -9f), new Vector2(-5f, -HalfD + 0.5f)),
        };

        public static bool InsideYard(Vector2 p) => Mathf.Abs(p.x) < HalfW && Mathf.Abs(p.y) < HalfD;

        // --- Детали ------------------------------------------------------------------------------

        private static Rect Shift(Rect houseLocal) => new Rect(houseLocal.x + HouseOrigin.x, houseLocal.y + HouseOrigin.y, houseLocal.width, houseLocal.height);
        private static Rect Expand(Rect r, float m) => new Rect(r.xMin - m, r.yMin - m, r.width + 2f * m, r.height + 2f * m);
        private static Vector3 ToLocal(float hx, float hz, float y) { var p = H(hx, hz); return new Vector3(p.x, y, p.y); }

        private static GameObject KitPrefab(string n) => AssetDatabase.LoadAssetAtPath<GameObject>($"{HouseKit3D.PrefabFolder}/{n}.prefab");

        /// <summary>Материал модуля кита: первый, в имени которого есть prefer (иначе первый)</summary>
        private static Material KitMaterial(string prefab, string prefer = "")
        {
            var p = KitPrefab(prefab);
            if (p == null) return null;
            foreach (var r in p.GetComponentsInChildren<Renderer>())
                foreach (var m in r.sharedMaterials)
                    if (m != null && prefer.Length > 0 && m.name.Contains(prefer)) return m;
            var any = p.GetComponentInChildren<Renderer>();
            return any != null ? any.sharedMaterial : null;
        }

        private static GameObject Kit(Transform parent, string prefab, string name, Vector3 local, float rotY, Vector3 scale)
        {
            var go = (GameObject)PrefabUtility.InstantiatePrefab(KitPrefab(prefab), parent);
            go.name = name;
            go.transform.localPosition = local;
            go.transform.localRotation = Quaternion.Euler(0f, rotY, 0f);
            go.transform.localScale = scale;
            return go;
        }

        private static void KitPost(Transform parent, string name, float x, float z, float y, float h) =>
            Kit(parent, "Corner_Post", name, ToLocal(x, z, y), 0f, new Vector3(1f, h / KitWallH, 1f));

        /// <summary>Перекрытие (верх — top); с китом — плитки 2 × 2, растянутые до целого числа</summary>
        private static void Slab(Transform parent, string name, Rect r, float top, float thick, Material m)
        {
            if (kitOn)
            {
                string tile = m != null && m.name.Contains("Cellar") ? "Floor_Stone_2x2" : "Floor_Planks_2x2";
                int nx = Mathf.Max(1, Mathf.RoundToInt(r.width / 2f)), nz = Mathf.Max(1, Mathf.RoundToInt(r.height / 2f));
                float tw = r.width / nx, td = r.height / nz;
                var strip = Group(parent, name);
                for (int ix = 0; ix < nx; ix++)
                for (int iz = 0; iz < nz; iz++)
                    Kit(strip, tile, $"Tile_{ix}_{iz}", new Vector3(r.xMin + (ix + 0.5f) * tw, top, r.yMin + (iz + 0.5f) * td), 0f,
                        new Vector3(tw / 2f, thick / 0.4f, td / 2f)).layer = groundLayer;
                return;
            }
            Box(parent, name, new Vector3(r.center.x, top - thick * 0.5f, r.center.y), new Vector3(r.width, thick, r.height), m, true).layer = groundLayer;
        }

        /// <summary>Пол башни — диск по вписанному кругу восьмигранника</summary>
        private static void Disc(Transform parent, string name, Vector2 houseLocal, float top, float thick, Material m)
        {
            var floorMat = KitMaterial("Floor_Planks_2x2", "plank") ?? m;
            var go = Box(parent, name, ToLocal(houseLocal.x, houseLocal.y, top - thick * 0.5f), new Vector3(TowerApothem * 2f, thick * 0.5f, TowerApothem * 2f), floorMat, false, PrimitiveType.Cylinder);
            go.AddComponent<MeshCollider>().sharedMesh = go.GetComponent<MeshFilter>().sharedMesh; // Не капсула: у сплющенного цилиндра она становится шаром
            go.layer = groundLayer;
        }

        /// <summary>Пандус-лестница 28° (слой Ground): от start (низ, высота baseY) на север (+1) или юг (−1) на высоту rise</summary>
        private static void Ramp(Transform parent, string name, Vector2 start, float baseY, int dir, float width, float rise, Material m)
        {
            float run = StairRun(rise);
            const float tail = 0.4f;
            float len = Mathf.Sqrt(run * run + rise * rise) + tail;
            var go = Box(parent, name, Vector3.zero, new Vector3(width, 0.2f, len), m, true);
            go.layer = groundLayer;
            go.transform.localRotation = Quaternion.Euler(0f, dir > 0 ? 0f : 180f, 0f) * Quaternion.Euler(-StairAngle, 0f, 0f);
            float a = StairAngle * Mathf.Deg2Rad;
            go.transform.localPosition = new Vector3(start.x, baseY + rise * 0.5f - 0.1f - tail * 0.5f * Mathf.Sin(a),
                start.y + dir * (run * 0.5f - tail * 0.5f * Mathf.Cos(a)));
            Mark(go, LevelMarker3D.Kind.Room, 0, name + " — пандус 28°, ступени — моделью позже");
        }

        private static GameObject Station(Transform parent, string name, float hx, float hz, float w, float d, float h, float y, Material m)
        {
            var go = Box(parent, name, ToLocal(hx, hz, y + h * 0.5f), new Vector3(w, h, d), m, true);
            go.layer = wallLayer;
            return go;
        }

        /// <summary>Сцена призрака: круг на полу + метка (Д16)</summary>
        private static void Ghost(Transform parent, int id, string note, float hx, float hz, float y, float diameter)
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
