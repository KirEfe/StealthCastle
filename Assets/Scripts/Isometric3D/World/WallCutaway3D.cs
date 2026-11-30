using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// «Окно» в том, что закрывает героиню (шейдер StealthCastle/OccluderLit, Assets/Shaders/OccluderCut.hlsl).
    /// Как в BG3: каждый кадр лучи от камеры к точкам на теле героини (ноги, бёдра, грудь, макушка, плечи);
    /// открывается только объект, в чей габарит попал луч, и только окно по форме тела. Ничего не закрывает —
    /// ничего не режется. Углы стен и домов не режутся — там героиню показывает силуэт сквозь стену.
    /// Проверка — по габаритам моделей (Renderer.bounds), а не по коллайдерам: крона и крыша больше коллайдера.
    /// Только картинка: коллайдеры и зрение стражей не меняются. На общем плане срезано всё выше цоколя.
    /// Деревья (CutawayOccluder3D, режим «крона») не режутся окном, а растворяются целиком до crownMinOpacity:
    /// у крупной кроны узкое окно оставляло тёмные осколки ветвей. Проверка для них — эллипсоид кроны.
    /// Все числа — в CutawayProfile3D (Resources), правятся в инспекторе и в Play mode.
    /// </summary>
    public class WallCutaway3D : MonoBehaviour
    {
        /// <summary>Бит рендер-слоя «может открываться»; = SC_OCCLUDER_LAYER в OccluderCut.hlsl</summary>
        public const uint OccluderRenderingLayer = 1u << 7;

        [Tooltip("Настройки (по умолчанию — Resources/CutawayProfile3D)")]
        [SerializeField] private CutawayProfile3D profile;

        private CutawayProfile3D P => profile != null ? profile : profile = CutawayProfile3D.Default;

        private static readonly int OriginId = Shader.PropertyToID("_SC_CutOrigin");
        private static readonly int AxisId = Shader.PropertyToID("_SC_CutAxis");
        private static readonly int ParamsId = Shader.PropertyToID("_SC_CutParams");
        private static readonly int ExtraId = Shader.PropertyToID("_SC_CutExtra");
        private static readonly int ShapeId = Shader.PropertyToID("_SC_CutShape");
        private static readonly int AmountId = Shader.PropertyToID("_SC_CutAmount");
        private static readonly int Corner01Id = Shader.PropertyToID("_SC_Corner01");
        private static readonly int Corner23Id = Shader.PropertyToID("_SC_Corner23");
        private static readonly int FadeId = Shader.PropertyToID("_SC_Fade");
        private static readonly Vector4 FarCorners = new Vector4(1e5f, 1e5f, 1e5f, 1e5f);

        /// <summary>Объект, который может открываться: его рендереры, их габариты, углы</summary>
        private class Occluder
        {
            public GameObject root;
            public Renderer[] renderers;
            public Bounds[] bounds;
            public Bounds total;
            public Vector4 corners01 = FarCorners, corners23 = FarCorners;
            public bool cornersReady;
            public bool crown; // Растворяется целиком (дерево), а не окном
            public CrownGrid[] grids; // Форма кроны на рендерер (null — модель без Read/Write, тогда эллипсоид)
            public bool hasGrids;
            public int gridKey = -1;
            public float amount, lastBlocked = -100f;
        }

        /// <summary>
        /// Форма кроны модели (в её локальных координатах): N×N столбиков, в каждом — от низа до верха вершин
        /// выше crownStart. Точнее габарита: у несимметричной кроны луч над пустым краем не считается попаданием
        /// </summary>
        private class CrownGrid
        {
            public Bounds box;
            public int n;
            public float cellX, cellZ;
            public float[] lo, hi;
        }

        private static readonly Dictionary<(Mesh, int), CrownGrid> gridCache = new();

        private static WallCutaway3D instance;
        private static readonly List<Occluder> occluders = new();
        private static readonly Dictionary<GameObject, Occluder> byRoot = new();

        private readonly List<Occluder> open = new();
        private readonly Vector3[] probes = new Vector3[6];
        private MaterialPropertyBlock block;
        private Camera cachedCamera;
        private Core.CameraSystem3D cameraSystem;
        private Transform player;
        private Collider playerCollider;
        private float searchTimer;
        private float strength;
        private float overview;

        /// <summary>Контроллер на сцену (создаётся при первом помеченном объекте)</summary>
        public static void Ensure()
        {
            if (instance != null || !Application.isPlaying) return;
            instance = new GameObject("WallCutaway3D").AddComponent<WallCutaway3D>();
        }

        /// <summary>Пометить объект (рендереры свои и детей): он может открываться, когда закрывает героиню</summary>
        /// <param name="crown">true — растворять целиком (дерево), false — окно по форме тела (стены, дома)</param>
        public static void MarkOccluder(GameObject root, bool crown = false)
        {
            if (byRoot.ContainsKey(root)) return;
            var renderers = new List<Renderer>();
            foreach (var r in root.GetComponentsInChildren<Renderer>(true))
            {
                r.renderingLayerMask |= OccluderRenderingLayer;
                if (r.gameObject.activeInHierarchy && r.enabled) renderers.Add(r);
            }
            if (renderers.Count == 0) return;
            var entry = new Occluder { root = root, renderers = renderers.ToArray(), bounds = new Bounds[renderers.Count], crown = crown };
            for (int i = 0; i < renderers.Count; i++)
            {
                entry.bounds[i] = renderers[i].bounds;
                if (i == 0) entry.total = entry.bounds[i];
                else entry.total.Encapsulate(entry.bounds[i]);
            }
            occluders.Add(entry);
            byRoot[root] = entry;
            Ensure();
        }

        private void Awake()
        {
            block = new MaterialPropertyBlock();
            Shader.SetGlobalFloat(AmountId, 0f);
            Shader.SetGlobalVector(Corner01Id, FarCorners);
            Shader.SetGlobalVector(Corner23Id, FarCorners);
            Shader.SetGlobalVector(FadeId, Vector4.zero); // По умолчанию — окно (стены, дома)
        }

        private void OnDestroy()
        {
            if (instance != this) return;
            instance = null;
            occluders.Clear();
            byRoot.Clear();
            gridCache.Clear();
            Shader.SetGlobalVector(ParamsId, Vector4.zero); // Без контроллера ничего не режем
        }

        private void LateUpdate()
        {
            FindTargets();
            var p = P;
            float dt = Time.unscaledDeltaTime * p.fadeSpeed;
            bool overviewOn = cameraSystem != null && cameraSystem.IsOverview;
            strength = Mathf.MoveTowards(strength, player != null && !overviewOn ? 1f : 0f, dt);
            overview = Mathf.MoveTowards(overview, overviewOn ? 1f : 0f, dt);

            if (cachedCamera == null)
            {
                Shader.SetGlobalVector(ParamsId, Vector4.zero);
                return;
            }

            var cam = cachedCamera.transform;
            Vector3 feet = player != null ? player.position : cam.position + cam.forward * 10f;
            if (playerCollider != null) feet.y = playerCollider.bounds.min.y; // Пивот героини — центр капсулы
            Vector3 origin = feet + Vector3.up * p.chestHeight;
            bool ortho = cachedCamera.orthographic;
            Vector3 axis = ortho ? cam.forward : (origin - cam.position).normalized;
            float distance = Vector3.Dot(origin - cam.position, axis);
            var flat = new Vector3(cam.forward.x, 0f, cam.forward.z);
            flat = flat.sqrMagnitude > 0.0001f ? flat.normalized : Vector3.forward;

            if (player != null && !overviewOn) Probe(cam, ortho, feet, origin);
            UpdateAmounts();

            Shader.SetGlobalVector(OriginId, new Vector4(origin.x, origin.y, origin.z, feet.y + p.plinthHeight));
            Shader.SetGlobalVector(AxisId, new Vector4(axis.x, axis.y, axis.z, p.windowHalfWidth));
            Shader.SetGlobalVector(ParamsId, new Vector4(p.softEdge, strength, overview, distance));
            Shader.SetGlobalVector(ExtraId, new Vector4(ortho ? 1f : 0f, p.frontMargin, flat.x, flat.z));
            Shader.SetGlobalVector(ShapeId, new Vector4(p.feetBelow, p.headAbove, p.cornerKeep, p.cornerSoft));
        }

        /// <summary>Лучи от камеры к точкам на теле; объект, в чей габарит попал луч, — «мешает сейчас»</summary>
        private void Probe(Transform cam, bool ortho, Vector3 feet, Vector3 chest)
        {
            var side = cam.right * 0.28f;
            probes[0] = feet + Vector3.up * 0.15f;
            probes[1] = feet + Vector3.up * 0.6f;
            probes[2] = chest;
            probes[3] = feet + Vector3.up * 1.6f;
            probes[4] = chest + Vector3.up * 0.2f + side;
            probes[5] = chest + Vector3.up * 0.2f - side;

            var p = P;
            float now = Time.unscaledTime;
            float range2 = p.probeRange * p.probeRange;
            foreach (var o in occluders)
            {
                if (o.root == null) continue;
                if ((o.total.ClosestPoint(chest) - chest).sqrMagnitude > range2) continue;
                // Крона — эллипсоид от crownStart высоты до макушки, с запасом crownRadius (коробка-габарит ловит пустоту у углов)
                Vector3 crownCenter = default, crownInv = default;
                if (o.crown)
                {
                    float bottom = o.total.min.y + o.total.size.y * p.crownStart, top = o.total.max.y;
                    crownCenter = new Vector3(o.total.center.x, (bottom + top) * 0.5f, o.total.center.z);
                    var e = new Vector3(o.total.extents.x * p.crownWidth, (top - bottom) * 0.5f, o.total.extents.z * p.crownWidth)
                            + Vector3.one * p.crownRadius;
                    crownInv = new Vector3(1f / Mathf.Max(e.x, 0.01f), 1f / Mathf.Max(e.y, 0.01f), 1f / Mathf.Max(e.z, 0.01f));
                }
                for (int k = 0; k < probes.Length; k++)
                {
                    var target = probes[k];
                    var from = ortho ? target - cam.forward * 200f : cam.position;
                    var ray = new Ray(from, target - from);
                    float max = Vector3.Distance(from, target) - 0.15f; // Габарит, в котором стоит сама героиня, не считаем «перед»
                    if (o.crown)
                    {
                        if (k < 2) continue; // Крона, что прячет только ноги, героине не мешает: проверяем грудь, плечи, голову
                        if (!CrownHit(o, ray, max, crownCenter, crownInv, p)) continue;
                        o.lastBlocked = now;
                        if (!open.Contains(o)) open.Add(o);
                        break;
                    }
                    if (!o.total.IntersectRay(ray, out float d) || d > max) continue;
                    bool hit = false;
                    foreach (var b in o.bounds)
                    {
                        if (b.IntersectRay(ray, out d) && d < max) { hit = true; break; }
                    }
                    if (!hit) continue;
                    o.lastBlocked = now;
                    if (!open.Contains(o)) open.Add(o);
                    break;
                }
            }
        }

        /// <summary>Луч задевает крону (по форме модели; без Read/Write — по эллипсоиду) раньше, чем через max метров</summary>
        private static bool CrownHit(Occluder o, Ray ray, float max, Vector3 center, Vector3 inv, CutawayProfile3D p)
        {
            int key = p.crownGridCells * 1000 + Mathf.RoundToInt(p.crownStart * 100f);
            if (o.gridKey != key) BuildGrids(o, p, key);
            if (!o.hasGrids) return RayEllipsoid(ray, center, inv, max);
            for (int i = 0; i < o.renderers.Length; i++)
            {
                var g = o.grids[i];
                var r = o.renderers[i];
                if (g != null && r != null && RayGrid(ray, max, r.transform, g, p.crownRadius)) return true;
            }
            return false;
        }

        private static void BuildGrids(Occluder o, CutawayProfile3D p, int key)
        {
            o.gridKey = key;
            o.hasGrids = false;
            o.grids = new CrownGrid[o.renderers.Length];
            for (int i = 0; i < o.renderers.Length; i++)
            {
                var mf = o.renderers[i] != null ? o.renderers[i].GetComponent<MeshFilter>() : null;
                var mesh = mf != null ? mf.sharedMesh : null;
                if (mesh == null || !mesh.isReadable) continue;
                if (!gridCache.TryGetValue((mesh, key), out var g))
                {
                    g = BuildGrid(mesh, p.crownGridCells, p.crownStart);
                    gridCache[(mesh, key)] = g;
                }
                o.grids[i] = g;
                o.hasGrids |= g != null;
            }
        }

        private static CrownGrid BuildGrid(Mesh mesh, int n, float start)
        {
            var b = mesh.bounds;
            var g = new CrownGrid { n = n, cellX = Mathf.Max(b.size.x / n, 1e-4f), cellZ = Mathf.Max(b.size.z / n, 1e-4f), lo = new float[n * n], hi = new float[n * n] };
            for (int i = 0; i < g.lo.Length; i++) { g.lo[i] = float.MaxValue; g.hi[i] = float.MinValue; }
            float yMin = b.min.y + b.size.y * start;
            var min = new Vector3(float.MaxValue, float.MaxValue, float.MaxValue);
            var maxV = new Vector3(float.MinValue, float.MinValue, float.MinValue);
            foreach (var v in mesh.vertices)
            {
                if (v.y < yMin) continue;
                int ix = Mathf.Clamp((int)((v.x - b.min.x) / g.cellX), 0, n - 1);
                int iz = Mathf.Clamp((int)((v.z - b.min.z) / g.cellZ), 0, n - 1);
                int c = iz * n + ix;
                if (v.y < g.lo[c]) g.lo[c] = v.y;
                if (v.y > g.hi[c]) g.hi[c] = v.y;
                min = Vector3.Min(min, v);
                maxV = Vector3.Max(maxV, v);
            }
            if (min.x > maxV.x) return null; // Нет вершин выше начала кроны
            g.box = new Bounds();
            g.box.SetMinMax(new Vector3(b.min.x, min.y, b.min.z), new Vector3(b.max.x, maxV.y, b.max.z));
            return g;
        }

        /// <summary>Шаги вдоль луча в локальных координатах модели: точка внутри столбика (с запасом pad, м) — попадание</summary>
        private static bool RayGrid(Ray worldRay, float worldMax, Transform tr, CrownGrid g, float padWorld)
        {
            var m = tr.worldToLocalMatrix;
            var origin = m.MultiplyPoint3x4(worldRay.origin);
            var dir = m.MultiplyVector(worldRay.direction);
            float scale = dir.magnitude;
            if (scale < 1e-6f) return false;
            dir /= scale;
            float max = worldMax * scale, pad = padWorld * scale;
            var box = g.box;
            box.Expand(pad * 2f);
            var ray = new Ray(origin, dir);
            if (!box.IntersectRay(ray, out float t0)) return false;
            t0 = Mathf.Max(t0, 0f);
            float step = Mathf.Min(g.cellX, g.cellZ) * 0.5f;
            for (float t = t0; t < max; t += step)
            {
                var q = origin + dir * t;
                if (t > t0 && !box.Contains(q)) break;
                int ix = Mathf.Clamp(Mathf.FloorToInt((q.x - g.box.min.x) / g.cellX), 0, g.n - 1);
                int iz = Mathf.Clamp(Mathf.FloorToInt((q.z - g.box.min.z) / g.cellZ), 0, g.n - 1);
                int c = iz * g.n + ix;
                if (g.lo[c] <= g.hi[c] && q.y >= g.lo[c] - pad && q.y <= g.hi[c] + pad) return true;
            }
            return false;
        }

        /// <summary>Луч пересекает эллипсоид (центр, 1/полуоси) раньше, чем через max метров</summary>
        private static bool RayEllipsoid(Ray ray, Vector3 center, Vector3 inv, float max)
        {
            var o = Vector3.Scale(ray.origin - center, inv);
            var d = Vector3.Scale(ray.direction, inv);
            float a = Vector3.Dot(d, d), b = Vector3.Dot(o, d), c = Vector3.Dot(o, o) - 1f;
            float disc = b * b - a * c;
            if (disc < 0f) return false;
            float sq = Mathf.Sqrt(disc);
            return (-b + sq) / a > 0f && (-b - sq) / a < max;
        }

        /// <summary>Плавно открыть мешающие и закрыть остальные (с задержкой — без мигания на краю)</summary>
        private void UpdateAmounts()
        {
            var p = P;
            float now = Time.unscaledTime, step = Time.unscaledDeltaTime;
            for (int i = open.Count - 1; i >= 0; i--)
            {
                var o = open[i];
                if (o.root == null) { open.RemoveAt(i); continue; }
                if (!o.cornersReady) FindCorners(o);
                float target = now - o.lastBlocked < (o.crown ? p.crownHoldTime : p.holdTime) ? 1f : 0f;
                float speed = !o.crown ? p.fadeSpeed : target > o.amount ? p.crownFadeOutSpeed : p.crownFadeInSpeed;
                float next = Mathf.MoveTowards(o.amount, target, step * speed);
                // Крона — каждый кадр, пока открыта: правки профиля в Play mode видны сразу
                if (!Mathf.Approximately(next, o.amount) || o.amount == 0f || o.crown) Apply(o, next);
                o.amount = next;
                if (next <= 0f && target <= 0f) open.RemoveAt(i);
            }
        }

        /// <summary>Значения на объект — на каждый слот материала (не затирая чужое, напр. свет окон WindowGlow3D)</summary>
        private void Apply(Occluder o, float amount)
        {
            var p = P;
            // Крона: x — режим, y — до этой высоты (мир) ствол цел, z — переход, м; w — насколько раствориться (1 − мин. видимость)
            var fade = o.crown
                ? new Vector4(1f, o.total.min.y + p.trunkKeep, p.trunkKeepSoft, 1f - p.crownMinOpacity)
                : Vector4.zero;
            foreach (var r in o.renderers)
            {
                if (r == null) continue;
                int slots = r.sharedMaterials.Length;
                for (int i = 0; i < slots; i++)
                {
                    r.GetPropertyBlock(block, i);
                    block.SetFloat(AmountId, amount);
                    block.SetVector(Corner01Id, o.corners01);
                    block.SetVector(Corner23Id, o.corners23);
                    block.SetVector(FadeId, fade);
                    r.SetPropertyBlock(block, i);
                }
            }
        }

        /// <summary>
        /// Углы: у дома (BoxCollider на корне, не стена) — 4 угла коробки; у стены WallBlock3D — те концы,
        /// к которым примыкает поперечная стена. Стык двух стен по одной линии углом не считается
        /// </summary>
        private static void FindCorners(Occluder o)
        {
            o.cornersReady = true;
            if (o.crown) return; // Крона растворяется целиком — углов нет
            var box = o.root.GetComponent<BoxCollider>();
            if (box == null) return;
            var b = box.bounds;
            var corners = new List<Vector2>();
            if (o.root.GetComponent<WallBlock3D>() == null)
            {
                corners.Add(new Vector2(b.min.x, b.min.z));
                corners.Add(new Vector2(b.max.x, b.min.z));
                corners.Add(new Vector2(b.min.x, b.max.z));
                corners.Add(new Vector2(b.max.x, b.max.z));
            }
            else
            {
                bool alongX = b.size.x >= b.size.z;
                var ends = alongX
                    ? new[] { new Vector2(b.min.x, b.center.z), new Vector2(b.max.x, b.center.z) }
                    : new[] { new Vector2(b.center.x, b.min.z), new Vector2(b.center.x, b.max.z) };
                foreach (var end in ends)
                {
                    foreach (var other in occluders)
                    {
                        if (other == o || other.root == null) continue;
                        var otherWall = other.root.GetComponent<WallBlock3D>();
                        var otherBox = other.root.GetComponent<BoxCollider>();
                        if (otherWall == null || otherBox == null) continue;
                        var ob = otherBox.bounds;
                        if (ob.size.x >= ob.size.z == alongX) continue; // Та же ориентация — продолжение стены
                        ob.Expand(new Vector3(0.7f, 0f, 0.7f));
                        if (end.x < ob.min.x || end.x > ob.max.x || end.y < ob.min.z || end.y > ob.max.z) continue;
                        corners.Add(end);
                        break;
                    }
                }
            }
            var c = new Vector2[4];
            for (int i = 0; i < 4; i++) c[i] = i < corners.Count ? corners[i] : new Vector2(1e5f, 1e5f);
            o.corners01 = new Vector4(c[0].x, c[0].y, c[1].x, c[1].y);
            o.corners23 = new Vector4(c[2].x, c[2].y, c[3].x, c[3].y);
        }

        private void FindTargets()
        {
            if (cachedCamera != null && player != null) return;
            searchTimer -= Time.unscaledDeltaTime;
            if (searchTimer > 0f) return;
            searchTimer = 0.5f;

            if (cachedCamera == null)
            {
                cachedCamera = Camera.main;
                cameraSystem = cachedCamera != null ? cachedCamera.GetComponent<Core.CameraSystem3D>() : null;
            }
            if (player == null)
            {
                var controller = FindFirstObjectByType<Player.PlayerController3D>();
                player = controller != null ? controller.transform : null;
                playerCollider = controller != null ? controller.GetComponent<Collider>() : null;
            }
        }
    }
}
