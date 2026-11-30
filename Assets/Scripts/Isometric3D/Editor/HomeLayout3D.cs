using System.Collections.Generic;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Раскладка дома и участка — одна на обе сцены (S2): сцена «Дом и участок» строит её с интерьером,
    /// сцена леса (S3) — как вид снаружи. Всё в координатах корня (центр участка): сдвинуть или повернуть
    /// дом в лесу = сдвинуть корень; поменять облик = поменять код здесь, обе сцены пересобрать.
    ///
    /// Композиция — по арту автора с учётом камеры (смотрит на северо-восток, yaw 45°):
    /// дом — в глубине слева (север участка), дверь на юг — к огороду и калитке;
    /// калитка — на ближней правой стороне забора (юг), тропа от неё уходит вправо-вниз в лес;
    /// огород — между домом и калиткой; камни обряда — за огородом у дальнего забора (северо-восток);
    /// сено, бочки, ящики, колодец — у ближней левой стороны (запад); сарай — справа у калитки (восток).
    /// Видимые камерой стены дома — южная и западная, дальние (северная, восточная) не загораживают двор
    /// </summary>
    public static class HomeLayout3D
    {
        public const float HalfW = 16f, HalfD = 11f;               // Участок 32 × 22 м
        public static readonly Vector2 GateCenter = new Vector2(2f, -HalfD);
        public const float GateWidth = 3f;
        public static readonly Rect HouseRect = new Rect(-14.5f, 1.5f, 11f, 8f);   // x, z, ширина, глубина
        public static readonly Vector2 DoorCenter = new Vector2(-6f, 1.5f);
        public static readonly Vector2 RitualCenter = new Vector2(9.5f, 6.5f);
        public static readonly Rect GardenRect = new Rect(0f, -1.2f, 7.2f, 5.4f);
        public static readonly Vector2 WellCenter = new Vector2(-11.5f, -5f);
        public static readonly Rect ShedRect = new Rect(10.7f, -8f, 3.6f, 3f);
        /// <summary>Куда ставим героиню, пришедшую из леса (сразу за калиткой)</summary>
        public static readonly Vector2 GateInside = new Vector2(2f, -8.8f);
        /// <summary>Где героиня просыпается (у кровати)</summary>
        public static readonly Vector2 WakePoint = new Vector2(-11f, 6f);

        public class Parts
        {
            public Transform root;
            public Transform gate;
            public GameObject bed, chest, board;
            public Transform wake, gateInside, ritual;
            public List<GameObject> gardenBeds = new List<GameObject>();
        }

        /// <summary>Построить участок под root. interior = кровать, сундук, доска внутри (сцена дома)</summary>
        public static Parts Build(Transform root, bool interior)
        {
            var kit = LevelKit3D.Find();
            int wallLayer = PieceAuthoring3D.LayerOrDefault(kit.wallLayer);
            var parts = new Parts { root = root };

            // --- Забор с калиткой ------------------------------------------------------------
            var fence = Group(root, "Fence");
            for (int i = 0; i < 4; i++) Wall(fence, $"Fence_N{i}", new Vector2(-12f + i * 8f, HalfD), new Vector3(8f, 1f, 0.2f), WallBlock3D.Style.Wood, wallLayer);
            for (int i = 0; i < 2; i++)
            {
                Wall(fence, $"Fence_W{i}", new Vector2(-HalfW, -5.5f + i * 11f), new Vector3(0.2f, 1f, 11f), WallBlock3D.Style.Wood, wallLayer);
                Wall(fence, $"Fence_E{i}", new Vector2(HalfW, -5.5f + i * 11f), new Vector3(0.2f, 1f, 11f), WallBlock3D.Style.Wood, wallLayer);
            }
            float gateL = GateCenter.x - GateWidth * 0.5f, gateR = GateCenter.x + GateWidth * 0.5f;
            Wall(fence, "Fence_S0", new Vector2((-HalfW + gateL) * 0.5f, -HalfD), new Vector3(gateL + HalfW, 1f, 0.2f), WallBlock3D.Style.Wood, wallLayer);
            Wall(fence, "Fence_S1", new Vector2((gateR + HalfW) * 0.5f, -HalfD), new Vector3(HalfW - gateR, 1f, 0.2f), WallBlock3D.Style.Wood, wallLayer);
            if (WorldVillage3D.Available)
            {
                foreach (var block in fence.GetComponentsInChildren<WallBlock3D>()) WorldVillage3D.SkinFence(block.gameObject, block.Size);
            }
            var postMat = Mat("World_Trunk", new Color(0.35f, 0.25f, 0.17f));
            Box(fence, "GatePost_L", new Vector3(gateL - 0.1f, 0.7f, -HalfD), new Vector3(0.25f, 1.4f, 0.25f), postMat, true).layer = wallLayer;
            Box(fence, "GatePost_R", new Vector3(gateR + 0.1f, 0.7f, -HalfD), new Vector3(0.25f, 1.4f, 0.25f), postMat, true).layer = wallLayer;
            parts.gate = Marker(fence, "Gate (калитка)", GateCenter);

            // --- Дом: дверь на юг, к двору -----------------------------------------------------
            var house = Group(root, "House");
            var stone = WallBlock3D.Style.Stone;
            float x0 = HouseRect.xMin, x1 = HouseRect.xMax, z0 = HouseRect.yMin, z1 = HouseRect.yMax, t = 0.4f;
            float cx = HouseRect.center.x, cz = HouseRect.center.y;
            Wall(house, "House_W", new Vector2(x0 + t * 0.5f, cz), new Vector3(t, 3f, HouseRect.height), stone, wallLayer);
            Wall(house, "House_E", new Vector2(x1 - t * 0.5f, cz), new Vector3(t, 3f, HouseRect.height), stone, wallLayer);
            float innerW = HouseRect.width - 2f * t;
            Wall(house, "House_N", new Vector2(cx, z1 - t * 0.5f), new Vector3(innerW, 3f, t), stone, wallLayer);
            float doorL = DoorCenter.x - 0.8f, doorR = DoorCenter.x + 0.8f, inL = x0 + t, inR = x1 - t;
            Wall(house, "House_Sa", new Vector2((inL + doorL) * 0.5f, z0 + t * 0.5f), new Vector3(doorL - inL, 3f, t), stone, wallLayer);
            Wall(house, "House_Sb", new Vector2((doorR + inR) * 0.5f, z0 + t * 0.5f), new Vector3(inR - doorR, 3f, t), stone, wallLayer);
            if (WorldVillage3D.Available)
            {
                var rng = new System.Random(55);
                var modules = new[] { "Wall_Plaster_Straight", "Wall_Plaster_Straight", "Wall_Plaster_Window_Wide_Round" };
                var center = new Vector3(cx, 0f, cz);
                foreach (var block in house.GetComponentsInChildren<WallBlock3D>())
                {
                    var d = block.transform.localPosition - center;
                    var outward = Mathf.Abs(d.x) / HouseRect.width > Mathf.Abs(d.z) / HouseRect.height
                        ? new Vector3(Mathf.Sign(d.x), 0f, 0f) : new Vector3(0f, 0f, Mathf.Sign(d.z));
                    WorldVillage3D.SkinWall(block.gameObject, block.Size, root.TransformDirection(outward), modules, rng);
                }
            }
            var floor = Box(house, "House_Floor", new Vector3(cx, 0.01f, cz), new Vector3(innerW, 0.02f, HouseRect.height - 2f * t),
                Mat("World_HouseFloor", new Color(0.45f, 0.33f, 0.22f)), false);
            floor.name = "House_Floor";
            if (interior)
            {
                parts.bed = Wall(house, "Bed (кровать)", new Vector2(x0 + 1.6f, z1 - 1.9f), new Vector3(1.4f, 0.5f, 2.4f), WallBlock3D.Style.Wood, wallLayer);
                parts.chest = Wall(house, "Chest (сундук)", new Vector2(x1 - 1.4f, z1 - 1.1f), new Vector3(1.2f, 0.8f, 0.7f), WallBlock3D.Style.Wood, wallLayer);
                parts.board = Wall(house, "Board (доска заданий)", new Vector2(cx + 0.5f, z1 - 0.65f), new Vector3(2f, 1.8f, 0.2f), WallBlock3D.Style.Wood, wallLayer);
                parts.wake = Marker(house, "WakePoint", WakePoint);
            }

            // --- Двор ------------------------------------------------------------------------------
            var yard = Group(root, "Yard");
            for (int i = 0; i < 3; i++)
            {
                var bed = Wall(yard, $"GardenBed_{i}", new Vector2(GardenRect.xMin + 1f + i * 2.6f, GardenRect.center.y),
                    new Vector3(1.4f, 0.3f, GardenRect.height - 0.4f), WallBlock3D.Style.Wood, wallLayer);
                parts.gardenBeds.Add(bed);
            }
            // Камни обряда — полукругом с дальней стороны, как на арте; в центре — место круга (C2)
            var stoneMat = Mat("World_Rock", new Color(0.45f, 0.45f, 0.48f));
            var stones = Group(yard, "RitualStones");
            for (int i = 0; i < 7; i++)
            {
                float a = Mathf.Lerp(-15f, 195f, i / 6f) * Mathf.Deg2Rad;
                var p = RitualCenter + new Vector2(Mathf.Cos(a), Mathf.Sin(a)) * 2.9f;
                float h = 1.3f + 0.5f * Mathf.Abs(Mathf.Sin(i * 1.7f));
                var s = Box(stones, $"Stone_{i}", new Vector3(p.x, h * 0.5f, p.y), new Vector3(0.7f, h, 0.45f), stoneMat, true);
                s.transform.localRotation = Quaternion.Euler(0f, -a * Mathf.Rad2Deg + 90f, (i % 2 == 0 ? 3f : -4f));
                s.layer = wallLayer;
            }
            parts.ritual = Marker(yard, "RitualCircle (круг обряда)", RitualCenter);
            Cylinder(yard, "Well (колодец)", WellCenter, 1.6f, 1f, stoneMat).layer = wallLayer;
            var hay = Mat("World_Hay", new Color(0.78f, 0.66f, 0.33f));
            Box(yard, "Hay_0", new Vector3(-14f, 0.7f, -2.5f), new Vector3(2f, 1.4f, 2f), hay, true, PrimitiveType.Sphere).layer = wallLayer;
            Box(yard, "Hay_1", new Vector3(-13.8f, 0.6f, -9f), new Vector3(1.8f, 1.2f, 1.8f), hay, true, PrimitiveType.Sphere).layer = wallLayer;
            Prop(yard, kit.barrelPrefab, new Vector2(-12.3f, -9.4f));
            Prop(yard, kit.barrelPrefab, new Vector2(-11.1f, -9.6f));
            Prop(yard, kit.cratePrefab, new Vector2(-14.3f, -6.4f));
            Prop(yard, kit.cratePrefab, new Vector2(-13.2f, -5.6f));
            Prop(yard, kit.sackPrefab != null ? kit.sackPrefab : kit.barrelPrefab, new Vector2(-9.8f, -9.7f));
            // Сарай — пока глухой короб (интерьер и инструменты — C8)
            var shedWood = Mat("World_Shed", new Color(0.42f, 0.3f, 0.2f));
            Box(yard, "Shed (сарай, C8)", new Vector3(ShedRect.center.x, 1.2f, ShedRect.center.y), new Vector3(ShedRect.width, 2.4f, ShedRect.height), shedWood, true).layer = wallLayer;
            Box(yard, "Shed_Roof", new Vector3(ShedRect.center.x, 2.6f, ShedRect.center.y), new Vector3(ShedRect.width + 0.5f, 0.3f, ShedRect.height + 0.5f),
                Mat("World_Trunk", new Color(0.35f, 0.25f, 0.17f)), false);

            parts.gateInside = Marker(root, "GateInside", GateInside);
            return parts;
        }

        /// <summary>Свободные от построек места участка — для декора (координаты корня)</summary>
        public static bool IsReserved(Vector2 local)
        {
            if (Expand(HouseRect, 1f).Contains(local) || Expand(GardenRect, 0.8f).Contains(local) || Expand(ShedRect, 1f).Contains(local)) return true;
            if ((local - RitualCenter).sqrMagnitude < 4.2f * 4.2f || (local - WellCenter).sqrMagnitude < 2.2f * 2.2f) return true;
            if (local.x < -12f && local.y < -1.5f) return true; // Сено, бочки, ящики
            // Тропа: дверь → калитка
            return DistToSegment(local, DoorCenter + new Vector2(0f, -0.5f), GateCenter + new Vector2(0f, 0.5f)) < 1.4f;
        }

        public static bool InsideYard(Vector2 local) => Mathf.Abs(local.x) < HalfW && Mathf.Abs(local.y) < HalfD;

        private static Rect Expand(Rect r, float m) => new Rect(r.xMin - m, r.yMin - m, r.width + 2f * m, r.height + 2f * m);

        public static float DistToSegment(Vector2 p, Vector2 a, Vector2 b)
        {
            var ab = b - a;
            float k = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(0.0001f, ab.sqrMagnitude));
            return (p - (a + ab * k)).magnitude;
        }

        // --- Детали (координаты корня) -------------------------------------------------------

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

        private static GameObject Wall(Transform parent, string name, Vector2 p, Vector3 size, WallBlock3D.Style style, int layer)
        {
            return WallBlocks3D.Create(parent, name, new Vector3(p.x, 0f, p.y), size, style, layer, false).gameObject;
        }

        private static GameObject Box(Transform parent, string name, Vector3 local, Vector3 size, Material material, bool collider,
            PrimitiveType type = PrimitiveType.Cube)
        {
            var go = GameObject.CreatePrimitive(type);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = local;
            go.transform.localScale = size;
            go.GetComponent<Renderer>().sharedMaterial = material;
            if (!collider) Object.DestroyImmediate(go.GetComponent<Collider>());
            return go;
        }

        private static GameObject Cylinder(Transform parent, string name, Vector2 floor, float diameter, float height, Material material)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cylinder);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.localPosition = new Vector3(floor.x, height * 0.5f, floor.y);
            go.transform.localScale = new Vector3(diameter, height * 0.5f, diameter);
            go.GetComponent<Renderer>().sharedMaterial = material;
            return go;
        }

        private static void Prop(Transform parent, GameObject prefab, Vector2 floor)
        {
            if (prefab == null) return;
            var go = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            go.transform.localPosition = new Vector3(floor.x, 0f, floor.y);
        }

        private static Material Mat(string name, Color color) => LevelPieces3DBuilder.BuildAssets.Lit(name, color);
    }
}
