using System.Collections.Generic;
using UnityEngine;
using UnityEngine.AI;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Нить светлячка к дому (G): светящаяся нить над землёй от героини по дороге к дому — по навигационной
    /// сетке, если она есть, иначе напрямую. Текстура GuideThread_Strip повторяется по длине и течёт к дому.
    /// Видна, пока светлячок ведёт, потом тает. Своя лента из треугольников лицом к камере: UV и прозрачность
    /// по длине задаём сами (шейдер частиц URP не сдвигает текстуру материала). Создаёт Firefly3D из префаба FX_GuideThread.
    /// Вид — в префабе: материал ленты M_FX_GuideThread (текстура, смешивание, цвет и прозрачность), огоньки — FX_GuideMote.
    /// Форма пути (ширина, высота, повтор, течение, проявление) — WitchcraftProfile3D
    /// </summary>
    [RequireComponent(typeof(MeshFilter), typeof(MeshRenderer))]
    public class GuideThread3D : MonoBehaviour
    {
        [Tooltip("Огонёк-крошка для вида нити «огоньки»; пусто — из FxLibrary3D")]
        [SerializeField] private GameObject motePrefab;

        private static readonly int BaseMapId = Shader.PropertyToID("_BaseMap");
        private MaterialPropertyBlock block;
        private Texture baseTexture;
        private Mesh mesh;
        private MeshRenderer meshRenderer;
        private Transform hero;
        private readonly List<Vector3> points = new List<Vector3>();
        private readonly List<Vector3> verts = new List<Vector3>();
        private readonly List<Vector2> uvs = new List<Vector2>();
        private readonly List<Color> colors = new List<Color>();
        private readonly List<int> tris = new List<int>();
        private NavMeshPath navPath; // Создаётся в Init: в инициализаторе поля Unity не разрешает
        private Vector3? goal;
        private float alpha;
        private float repathAt;
        private float scroll;
        private readonly List<Transform> motes = new List<Transform>();
        private Texture2D glowTexture;
        private string glowKey;

        /// <summary>Нить показывается (ведёт); false — тает</summary>
        public bool Showing { get; set; }
        /// <summary>Есть ли путь (точки нити)</summary>
        public bool HasPath => points.Count > 1;

        public void Init(Transform heroTransform)
        {
            hero = heroTransform;
            navPath = new NavMeshPath();
            // Лента — живая геометрия по пути (как у LineRenderer); материал и рендерер — из префаба
            mesh = new Mesh { name = "GuideThread" };
            mesh.MarkDynamic();
            GetComponent<MeshFilter>().sharedMesh = mesh;
            meshRenderer = GetComponent<MeshRenderer>();
            meshRenderer.enabled = false;
            block = new MaterialPropertyBlock();
            baseTexture = meshRenderer.sharedMaterial != null ? meshRenderer.sharedMaterial.GetTexture(BaseMapId) : null;
        }

        /// <summary>Куда вести (даёт светлячок); путь пересчитается</summary>
        public void SetGoal(Vector3? value) { goal = value; repathAt = 0f; }

        private void LateUpdate()
        {
            if (mesh == null || hero == null) return;
            var p = WitchcraftProfile3D.Default;
            alpha = Mathf.MoveTowards(alpha, Showing ? 1f : 0f, Time.deltaTime / Mathf.Max(0.05f, p.threadFadeSeconds));
            bool visible = alpha > 0.01f;
            bool ribbon = p.threadStyle != WitchcraftProfile3D.ThreadStyle.Motes;
            meshRenderer.enabled = visible && ribbon;
            if (!visible) { HideMotes(0); return; }
            if (Showing && Time.time >= repathAt) { repathAt = Time.time + p.threadRepathSeconds; Rebuild(p); }
            scroll += p.threadScroll * Time.deltaTime;
            if (ribbon)
            {
                HideMotes(0);
                // Волнистая — текстура материала префаба; остальные виды — рисованная в коде полоса
                var tex = p.threadStyle == WitchcraftProfile3D.ThreadStyle.Wavy ? baseTexture : GlowTexture(p);
                meshRenderer.GetPropertyBlock(block);
                if (tex != null) block.SetTexture(BaseMapId, tex);
                meshRenderer.SetPropertyBlock(block);
                if (tex != null) BuildRibbon(p, tex);
            }
            else Motes(p);
        }

        private void Rebuild(WitchcraftProfile3D p)
        {
            points.Clear();
            if (goal == null) return;
            var from = hero.position;
            var to = goal.Value;
            var corners = new List<Vector3>();
            if (NavMesh.SamplePosition(from, out var a, p.threadNavSnap, NavMesh.AllAreas)
                && NavMesh.SamplePosition(to, out var b, p.threadNavSnap, NavMesh.AllAreas)
                && NavMesh.CalculatePath(a.position, b.position, NavMesh.AllAreas, navPath)
                && navPath.status != NavMeshPathStatus.PathInvalid && navPath.corners.Length > 1)
                corners.AddRange(navPath.corners);
            else { corners.Add(from); corners.Add(to); }

            // Равные шаги по пути, не дальше threadMaxLength, высота — над землёй
            float total = 0f;
            for (int i = 0; i + 1 < corners.Count && total < p.threadMaxLength; i++)
            {
                var s = corners[i]; var e = corners[i + 1];
                float len = Vector3.Distance(s, e);
                for (float d = 0f; d < len && total < p.threadMaxLength; d += p.threadPointStep, total += p.threadPointStep)
                    points.Add(Lift(Vector3.Lerp(s, e, d / Mathf.Max(0.001f, len)), p));
            }
            if (total < p.threadMaxLength) points.Add(Lift(corners[corners.Count - 1], p));
            if (points.Count > 0) points[0] = Lift(from, p); // Начало — у героини, а не на сетке под ней
        }

        /// <summary>Лента лицом к камере: UV по длине (повтор текстуры) со сдвигом — узор течёт к дому</summary>
        private void BuildRibbon(WitchcraftProfile3D p, Texture tex)
        {
            verts.Clear(); uvs.Clear(); colors.Clear(); tris.Clear();
            if (points.Count < 2) { mesh.Clear(); return; }
            var cam = Camera.main;
            bool ground = p.threadStyle == WitchcraftProfile3D.ThreadStyle.GroundLine;
            // Линия на земле лежит плашмя; остальные — лицом к камере
            var view = ground ? Vector3.up : cam != null ? cam.transform.forward : Vector3.down;
            float width = ground ? p.groundLineWidth : p.threadWidth;
            var drop = ground ? Vector3.up * (p.threadHeight - p.groundLineHeight) : Vector3.zero;
            float half = width * 0.5f;
            float aspect = tex.height > 0 ? (float)tex.width / tex.height : 4f;
            // Метров на один повтор: задано отдельно — тогда ширина не растягивается вместе с длиной
            float tile = p.threadTileLength > 0f ? p.threadTileLength : width * aspect;
            float length = 0f;
            for (int i = 1; i < points.Count; i++) length += Vector3.Distance(points[i - 1], points[i]);
            float dist = 0f;
            for (int i = 0; i < points.Count; i++)
            {
                if (i > 0) dist += Vector3.Distance(points[i - 1], points[i]);
                var tangent = (points[Mathf.Min(i + 1, points.Count - 1)] - points[Mathf.Max(i - 1, 0)]).normalized;
                var side = Vector3.Cross(tangent, view).normalized * half;
                verts.Add(points[i] - drop - side);
                verts.Add(points[i] - drop + side);
                float u = dist / tile - scroll;
                uvs.Add(new Vector2(u, 0f));
                uvs.Add(new Vector2(u, 1f));
                // Растёт из-под ног и теряется вдали
                float t = length > 0f ? dist / length : 0f;
                float fade = Mathf.Clamp01(dist / Mathf.Max(0.01f, p.threadFadeIn)) * Mathf.Clamp01((1f - t) / Mathf.Max(0.01f, p.threadFadeOut));
                var c = new Color(1f, 1f, 1f, fade * alpha); // Цвет и прозрачность нити — _BaseColor материала
                colors.Add(c); colors.Add(c);
                if (i > 0)
                {
                    int v = i * 2;
                    tris.Add(v - 2); tris.Add(v); tris.Add(v - 1);
                    tris.Add(v); tris.Add(v + 1); tris.Add(v - 1);
                }
            }
            mesh.Clear();
            mesh.SetVertices(verts);
            mesh.SetUVs(0, uvs);
            mesh.SetColors(colors);
            mesh.SetTriangles(tris, 0);
            mesh.RecalculateBounds();
        }

        /// <summary>Огоньки-крошки вдоль пути: текут к дому, проявляются у ног и тают вдали</summary>
        private void Motes(WitchcraftProfile3D p)
        {
            var prefab = FxLibrary3D.Pick(motePrefab, FxLibrary3D.Default.guideMote);
            if (prefab == null || points.Count < 2) { HideMotes(0); return; }
            float length = 0f;
            for (int i = 1; i < points.Count; i++) length += Vector3.Distance(points[i - 1], points[i]);
            float offset = Mathf.Repeat(Time.time * p.motesFlow, p.motesSpacing);
            int count = Mathf.FloorToInt(length / p.motesSpacing) + 1;
            for (int i = 0; i < count; i++)
            {
                if (i >= motes.Count)
                {
                    motes.Add(FxLibrary3D.Spawn(prefab, "огонёк нити", transform, Vector3.zero, Quaternion.identity).transform);
                }
                var mote = motes[i];
                float d = offset + i * p.motesSpacing;
                if (d > length || !PointAt(d, out var at)) { mote.gameObject.SetActive(false); continue; }
                float t = d / Mathf.Max(0.01f, length);
                float fade = Mathf.Clamp01(d / Mathf.Max(0.01f, p.threadFadeIn)) * Mathf.Clamp01((1f - t) / Mathf.Max(0.01f, p.threadFadeOut));
                mote.gameObject.SetActive(true);
                mote.position = at - Vector3.up * (p.motesSize * 0.5f);   // Низ огонька (pivot префаба) — на полвысоты ниже нити
                mote.localScale = Vector3.one * (p.motesSize * fade * alpha); // Кадры, мерцание — в префабе
            }
            HideMotes(count);
        }

        private void HideMotes(int from)
        {
            for (int i = Mathf.Max(0, from); i < motes.Count; i++)
                if (motes[i].gameObject.activeSelf) motes[i].gameObject.SetActive(false);
        }

        /// <summary>
        /// Текстура прямой нити, рисуется в коде: яркая сердцевина, мягкий ореол к краям и бегущие искорки.
        /// Пересоздаётся, когда меняются её настройки в профиле
        /// </summary>
        private Texture2D GlowTexture(WitchcraftProfile3D p)
        {
            string key = $"{p.threadCoreWidth}|{p.threadGlowFalloff}|{p.threadCoreColor}|{p.threadGlowColor}|{p.threadSparkles}|{p.threadSparkleSharpness}|{p.threadGlowAlpha}";
            if (glowTexture != null && key == glowKey) return glowTexture;
            glowKey = key;
            if (glowTexture != null) Destroy(glowTexture);
            const int w = 256, h = 64;
            glowTexture = new Texture2D(w, h, TextureFormat.RGBA32, false) { name = "GuideThreadGlow", wrapModeU = TextureWrapMode.Repeat, wrapModeV = TextureWrapMode.Clamp };
            var px = new Color[w * h];
            for (int y = 0; y < h; y++)
            {
                float v = Mathf.Abs((y + 0.5f) / h * 2f - 1f); // 0 — середина, 1 — край
                float core = 1f - Smooth(p.threadCoreWidth * 0.5f, p.threadCoreWidth, v);
                float glow = Mathf.Pow(Mathf.Clamp01(1f - v), p.threadGlowFalloff);
                for (int x = 0; x < w; x++)
                {
                    float u = (x + 0.5f) / w;
                    float spark = 0f;
                    for (int k = 0; k < p.threadSparkles; k++)
                    {
                        // Расстояние до искорки по длине — в «высотах» полосы, чтобы искорка была круглой
                        float du = Mathf.Abs(Mathf.Repeat(u - (k + 0.5f) / p.threadSparkles + 0.5f, 1f) - 0.5f) * w / h;
                        spark = Mathf.Max(spark, Mathf.Exp(-(du * du + v * v) * p.threadSparkleSharpness));
                    }
                    float a = Mathf.Clamp01(Mathf.Max(core, glow * p.threadGlowAlpha) + spark);
                    var c = Color.Lerp(p.threadGlowColor, p.threadCoreColor, Mathf.Max(core, spark));
                    c.a = a;
                    px[y * w + x] = c;
                }
            }
            glowTexture.SetPixels(px);
            glowTexture.Apply();
            return glowTexture;
        }

        /// <summary>Плавная ступенька 0 → 1 между e0 и e1 (Mathf.SmoothStep — это другое: смешивание двух чисел)</summary>
        private static float Smooth(float e0, float e1, float x)
        {
            float t = Mathf.Clamp01((x - e0) / Mathf.Max(0.0001f, e1 - e0));
            return t * t * (3f - 2f * t);
        }

        private static Vector3 Lift(Vector3 point, WitchcraftProfile3D p)
        {
            float y = FogParticles3D.Ground(point, out float h) ? h : point.y;
            return new Vector3(point.x, y + p.threadHeight, point.z);
        }

        /// <summary>Точка на нити в distance метрах от начала (для светлячка); false — нити нет</summary>
        public bool PointAt(float distance, out Vector3 point)
        {
            point = Vector3.zero;
            if (points.Count < 2) return false;
            for (int i = 0; i + 1 < points.Count; i++)
            {
                float len = Vector3.Distance(points[i], points[i + 1]);
                if (distance <= len) { point = Vector3.Lerp(points[i], points[i + 1], distance / Mathf.Max(0.001f, len)); return true; }
                distance -= len;
            }
            point = points[points.Count - 1];
            return true;
        }

        private void OnDestroy()
        {
            if (mesh != null) Destroy(mesh);
            if (glowTexture != null) Destroy(glowTexture);
        }
    }
}
