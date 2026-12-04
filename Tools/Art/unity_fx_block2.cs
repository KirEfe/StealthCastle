// Блок 2, визуал: FX кружения (В2), вспышка запуска искры (fireCast), узелок (В8), зарубка на дубе (В4).
// Запуск в открытом редакторе: unity command script eval_file --file Tools/Art/unity_fx_block2.cs
// Пересобирает ТОЛЬКО перечисленные ниже префабы (поверх, GUID прежний) — дальше их правят в инспекторе,
// а этот файл остаётся рецептом первой сборки. Ссылки FxLibrary3D не трогает (подключает код).
// eval оборачивает код в метод: using нельзя, UnityEngine уже подключён — остальное полными именами

const string PF = "Assets/Prefabs/Isometric3D/FX";
const string PROPS = "Assets/Prefabs/Isometric3D/Props";
const string MATF = "Assets/Art/Generated/Materials/FX";
var log = new System.Collections.Generic.List<string>();

Texture2D Tex(string path, bool clampMip = false)
{
    var imp = (UnityEditor.TextureImporter)UnityEditor.AssetImporter.GetAtPath(path);
    if (imp != null && (!imp.alphaIsTransparency || imp.wrapMode != TextureWrapMode.Clamp))
    {
        imp.alphaIsTransparency = true; imp.wrapMode = TextureWrapMode.Clamp; imp.SaveAndReimport();
    }
    return UnityEditor.AssetDatabase.LoadAssetAtPath<Texture2D>(path);
}
Material M(string name) => UnityEditor.AssetDatabase.LoadAssetAtPath<Material>($"{MATF}/{name}.mat");
Material NewMat(string name, string shader, Texture tex, Color color, bool additive)
{
    string path = $"{MATF}/{name}.mat";
    var m = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>(path);
    if (m == null) { m = new Material(Shader.Find(shader)) { name = name }; UnityEditor.AssetDatabase.CreateAsset(m, path); }
    m.shader = Shader.Find(shader);
    if (shader.Contains("Particles")) { StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.SetupTransparent(m, additive); m.SetTexture("_BaseMap", tex); m.SetColor("_BaseColor", color); }
    UnityEditor.EditorUtility.SetDirty(m);
    return m;
}
GameObject Save(GameObject root, string path)
{
    // Поверх старого: GUID префаба сохраняется — ссылки FxLibrary3D и сцен целы
    var p = UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, path);
    UnityEngine.Object.DestroyImmediate(root);
    log.Add(System.IO.Path.GetFileNameWithoutExtension(path));
    return p;
}
ParticleSystem.MinMaxCurve C(float v) => new ParticleSystem.MinMaxCurve(v);
ParticleSystem.MinMaxCurve R2(float a, float b) => new ParticleSystem.MinMaxCurve(a, b);
ParticleSystem.MinMaxCurve Curve(float mul, params float[] tv)
{
    var keys = new Keyframe[tv.Length / 2];
    for (int i = 0; i < keys.Length; i++) keys[i] = new Keyframe(tv[i * 2], tv[i * 2 + 1]);
    var ac = new AnimationCurve(keys);
    for (int i = 0; i < keys.Length; i++) ac.SmoothTangents(i, 0f);
    return new ParticleSystem.MinMaxCurve(mul, ac);
}
void Burst(ParticleSystem ps, int n)
{
    var e = ps.emission; e.rateOverTime = 0f; e.SetBursts(new[] { new ParticleSystem.Burst(0f, (short)n) });
    var m = ps.main; m.loop = false;
}
// Кольцо по краю луга: круг в горизонтали, радиус R, полоса thickness (доля радиуса), разброс высоты
void Ring(ParticleSystem ps, float R, float thick, float y, float jitter)
{
    var sh = ps.shape; sh.enabled = true; sh.shapeType = ParticleSystemShapeType.Circle;
    sh.radius = R; sh.radiusThickness = thick; sh.arc = 360f;
    sh.rotation = new Vector3(90f, 0f, 0f); sh.position = new Vector3(0f, y, 0f);
    sh.randomPositionAmount = jitter;
}
// Скорости: все кривые модуля в одном режиме (иначе ошибка «Particle Velocity curves…» каждый кадр)
void Orbit(ParticleSystem ps, ParticleSystem.MinMaxCurve orbitY, ParticleSystem.MinMaxCurve radial, float upMin, float upMax)
{
    var v = ps.velocityOverLifetime; v.enabled = true; v.space = ParticleSystemSimulationSpace.Local;
    v.x = R2(0f, 0f); v.y = R2(upMin, upMax); v.z = R2(0f, 0f);
    var zero = orbitY.mode == ParticleSystemCurveMode.Curve ? Curve(0f, 0f, 0f, 1f, 0f) : C(0f);
    v.orbitalX = zero; v.orbitalY = orbitY; v.orbitalZ = zero;
    v.radial = radial;
}

// ================= Кружение Лешего (В2) =================
// Почему так: кружение — это «лес водит по кругу». Его должно быть видно с камеры 38°/15 м и без слов:
// по краю луга (радиус SliceProfile3D.circle.radius = 8 м) ходят против солнца листья, клочья тумана и
// тонкие струи ветра — движение по кругу читается раньше, чем отдельный лист. Против солнца — потому что
// в поверьях так водит нечистое. Туман — тем же шейдером, что поле тумана (FogParticle3D): цвет суток,
// пузырь у героини и островки света он соблюдает сам.
float RAD = 8f, W = 0.26f;   // радиус луга, угловая скорость (рад/с): у края ≈ 2 м/с
var leafTex = Tex("Assets/Art/Generated/Textures/FX/FX_Leaves_4x4.png");
var mLeaf = NewMat("M_FX_WhirlLeaves", "Universal Render Pipeline/Particles/Simple Lit", leafTex, Color.white, false);
var mMist = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>($"{MATF}/M_FX_WhirlMist.mat");
var fogSrc = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>($"{PF}/FX_FogPuffs.prefab").GetComponent<ParticleSystemRenderer>().sharedMaterial;
if (mMist == null) { mMist = new Material(fogSrc) { name = "M_FX_WhirlMist" }; UnityEditor.AssetDatabase.CreateAsset(mMist, $"{MATF}/M_FX_WhirlMist.mat"); }
mMist.SetFloat("_AlphaScale", 1.8f); UnityEditor.EditorUtility.SetDirty(mMist);
var mWind = NewMat("M_FX_WhirlWind", "Universal Render Pipeline/Particles/Unlit", StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Tex("FX_SoftDot.png"), new Color(0.88f, 0.94f, 0.92f, 0.45f), false);

ParticleSystem Leaves(Transform parent, bool loop)
{
    var ps = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(parent, "Leaves", mLeaf, false);
    var m = ps.main;
    m.startLifetime = loop ? R2(6f, 8f) : R2(4.5f, 6f);
    m.startSpeed = 0f; m.startSize = R2(0.26f, 0.4f);
    m.startRotation = R2(0f, Mathf.PI * 2f);
    m.startColor = new ParticleSystem.MinMaxGradient(Color.white, new Color(0.82f, 0.8f, 0.74f));
    m.maxParticles = 520; m.prewarm = loop;
    var e = ps.emission; e.rateOverTime = 60f;
    // Листья рисуются поверх тумана (как узелок): в тумане свеча открывает лишь 1,5 м, а круг 8 м —
    // без этого кружение не заметить, а механику игрок должен прочитать издалека.
    ps.GetComponent<ParticleSystemRenderer>().sortingFudge = -120f;
    Ring(ps, RAD, 0.14f, 0.95f, 0.7f);
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Sheet(ps, 4, 4);
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(ps, 0.08f, 0.85f);
    var rot = ps.rotationOverLifetime; rot.enabled = true; rot.z = R2(-4f, 4f);   // лист кувыркается
    var n = ps.noise; n.enabled = true; n.separateAxes = true;   // вверх-вниз слабо: лист не уходит под землю
    n.strengthX = C(0.35f); n.strengthY = C(0.06f); n.strengthZ = C(0.35f);
    n.frequency = 0.45f; n.scrollSpeed = 0.3f; n.quality = ParticleSystemNoiseQuality.Medium;
    return ps;
}
ParticleSystem Mist(Transform parent, bool loop)
{
    var ps = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(parent, "Mist", mMist, false);
    var m = ps.main;
    m.startLifetime = loop ? R2(8f, 11f) : R2(3f, 4f);
    m.startSpeed = 0f; m.startSize = R2(2.4f, 3.8f);
    m.startRotation = R2(0f, Mathf.PI * 2f);
    m.maxParticles = 80; m.prewarm = loop;
    var e = ps.emission; e.rateOverTime = 6f;
    Ring(ps, RAD + 0.5f, 0.2f, 0.7f, 0.4f);
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(ps, 0.2f, 0.75f);
    var r = ps.GetComponent<ParticleSystemRenderer>(); r.sortingFudge = 10f;   // туман позади листьев
    return ps;
}

// --- FX_LoopWhirl: пока кружение не снято ---
{
    var root = new GameObject("FX_LoopWhirl");
    var leaves = Leaves(root.transform, true); Orbit(leaves, C(W), C(0f), -0.03f, 0.05f);
    var mist = Mist(root.transform, true); Orbit(mist, C(W * 0.85f), C(0f), 0f, 0.05f);
    var wind = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(root.transform, "Wind", mWind, false);
    var wm = wind.main; wm.startLifetime = R2(2.2f, 3f); wm.startSpeed = 0f; wm.startSize = R2(0.10f, 0.16f);
    wm.maxParticles = 24; wm.prewarm = true;
    var we = wind.emission; we.rateOverTime = 5f;
    Ring(wind, RAD, 0.1f, 0.8f, 0.5f);
    Orbit(wind, C(W * 1.15f), C(0f), 0f, 0f);
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(wind, 0.2f, 0.7f);
    var wr = wind.GetComponent<ParticleSystemRenderer>(); wr.renderMode = ParticleSystemRenderMode.None; wr.trailMaterial = mWind;
    var tr = wind.trails; tr.enabled = true; tr.mode = ParticleSystemTrailMode.PerParticle; tr.ratio = 1f;
    tr.lifetime = C(0.45f); tr.minVertexDistance = 0.12f; tr.textureMode = ParticleSystemTrailTextureMode.Stretch;
    tr.sizeAffectsWidth = true; tr.inheritParticleColor = true; tr.dieWithParticles = true; tr.worldSpace = false;
    tr.widthOverTrail = Curve(1f, 0f, 0.3f, 0.5f, 1f, 1f, 0.2f);
    Save(root, $"{PF}/FX_LoopWhirl.prefab");
}
// --- FX_LoopWhirlStop: кружение снято — круг останавливается: листья теряют ход и ложатся на траву,
// туманное кольцо расходится наружу и тает (разовый, самоудаление) ---
{
    var root = new GameObject("FX_LoopWhirlStop");
    root.AddComponent<StealthCastle.Isometric3D.World.FxAutoDestroy3D>().lifetime = 7f;
    var leaves = Leaves(root.transform, false); Burst(leaves, 140);
    Orbit(leaves, Curve(W, 0f, 1f, 0.3f, 0.15f, 0.55f, 0f, 1f, 0f), Curve(0f, 0f, 0f, 1f, 0f), -0.05f, 0.05f);
    var lm = leaves.main; lm.gravityModifier = 0.03f;   // ложатся за ~2,5 с: игрок успевает увидеть, что круг встал
    var rot = leaves.rotationOverLifetime; rot.z = Curve(4f, 0f, 1f, 0.5f, 0.1f, 1f, 0f);
    var ln = leaves.noise; ln.strengthX = Curve(0.35f, 0f, 1f, 0.5f, 0.2f, 1f, 0f); ln.strengthY = Curve(0.06f, 0f, 1f, 1f, 0f); ln.strengthZ = Curve(0.35f, 0f, 1f, 0.5f, 0.2f, 1f, 0f);
    var col = leaves.collision; col.enabled = true; col.type = ParticleSystemCollisionType.World; col.mode = ParticleSystemCollisionMode.Collision3D;
    col.dampen = 1f; col.bounce = 0f; col.lifetimeLoss = 0f; col.radiusScale = 0.3f; col.quality = ParticleSystemCollisionQuality.Medium;
    var mist = Mist(root.transform, false); Burst(mist, 18);
    Orbit(mist, Curve(W * 0.85f, 0f, 1f, 0.4f, 0.2f, 1f, 0f), Curve(1.4f, 0f, 0.2f, 0.3f, 1f, 1f, 0.6f), 0f, 0.08f);
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(mist, 0f, 0.3f);
    var ms = mist.sizeOverLifetime; ms.enabled = true; ms.size = Curve(1f, 0f, 1f, 1f, 1.6f);
    Save(root, $"{PF}/FX_LoopWhirlStop.prefab");
}

// ================= Вспышка запуска искры (fireCast) =================
// Почему так: в изометрических ARPG снаряд «рождается» вспышкой у руки — игрок видит, откуда и куда ушёл каст.
// Короткая (0,2 с), направленная вперёд (+Z = направление полёта): язычки огня и искры конусом, кольцо-выдох.
// Тот же огонь, что у искры (M_FX_FireAdd, M_FX_GlowAdd), — читается как «искра родилась здесь».
{
    var root = new GameObject("FX_FireCast");
    root.AddComponent<StealthCastle.Isometric3D.World.FxAutoDestroy3D>().lifetime = 0.9f;
    var warm = new Color(1f, 0.74f, 0.4f);
    var flash = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(root.transform, "Flash", M("M_FX_GlowAdd"), false); Burst(flash, 1);
    var fm = flash.main; fm.startLifetime = 0.16f; fm.startSpeed = 0f; fm.startSize = 0.8f; fm.startColor = warm;
    var fsh = flash.shape; fsh.enabled = false;
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(flash, 0f, 0.1f);
    var fso = flash.sizeOverLifetime; fso.enabled = true; fso.size = Curve(1f, 0f, 0.5f, 0.3f, 1.1f, 1f, 0.7f);

    var flames = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(root.transform, "Flames", M("M_FX_FireAdd"), false); Burst(flames, 5);
    var flm = flames.main; flm.startLifetime = R2(0.16f, 0.26f); flm.startSpeed = R2(1.2f, 2.6f); flm.startSize = R2(0.22f, 0.36f);
    flm.startRotation = R2(0f, Mathf.PI * 2f);
    var flsh = flames.shape; flsh.enabled = true; flsh.shapeType = ParticleSystemShapeType.Cone; flsh.angle = 22f; flsh.radius = 0.04f;
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Sheet(flames, 4, 4); StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(flames, 0f, 0.4f); StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Shrink(flames, 0.3f);

    var embers = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(root.transform, "Embers", M("M_FX_GlowAdd"), true); Burst(embers, 12);
    var em = embers.main; em.startLifetime = R2(0.25f, 0.5f); em.startSpeed = R2(2.5f, 5f); em.startSize = R2(0.035f, 0.07f);
    em.startColor = new Color(1f, 0.68f, 0.32f); em.gravityModifier = 0.25f;
    var esh = embers.shape; esh.enabled = true; esh.shapeType = ParticleSystemShapeType.Cone; esh.angle = 32f; esh.radius = 0.03f;
    var lim = embers.limitVelocityOverLifetime; lim.enabled = true; lim.drag = 3f; lim.limit = 100f;
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(embers, 0f, 0.6f);
    var er = embers.GetComponent<ParticleSystemRenderer>(); er.renderMode = ParticleSystemRenderMode.Stretch; er.velocityScale = 0.035f; er.lengthScale = 1f;

    var ring = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(root.transform, "Ring", M("M_FX_SoftRingAdd"), false); Burst(ring, 1);
    var rm = ring.main; rm.startLifetime = 0.2f; rm.startSpeed = 0f; rm.startSize = 0.3f; rm.startColor = new Color(1f, 0.72f, 0.38f, 0.8f);
    var rsh = ring.shape; rsh.enabled = false;
    var rr = ring.GetComponent<ParticleSystemRenderer>(); rr.alignment = ParticleSystemRenderSpace.Local;   // кольцо — поперёк полёта
    var rso = ring.sizeOverLifetime; rso.enabled = true; rso.size = Curve(1f, 0f, 1f, 1f, 2.8f);
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(ring, 0f, 0.2f);

    var light = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.PointLight(root.transform, "Flash Light", new Color(1f, 0.65f, 0.3f), 3.5f, 4.5f, 0.1f, 10f);
    light.GetComponent<StealthCastle.Isometric3D.World.FxLight3D>().fadeAfterSpawn = 0.25f;
    Save(root, $"{PF}/FX_FireCast.prefab");
}

// ================= Узелок с добычей (В8) =================
// Почему так: «Светлячок оставил искру» — значит, огонёк цвета Светлячка (не огонь алтаря и не маяк):
// маленькое ядро, широкий мягкий ореол и редкие пылинки вверх. Ореол и ядро рисуются поверх тумана
// (sortingFudge), поэтому узелок виден сквозь туман издалека; свет слабый, чтобы не спорить со свечой героини.
{
    var fly = M("M_FX_FireflyCore");
    var flyCol = fly != null ? fly.GetColor("_BaseColor") : new Color(1f, 0.82f, 0.5f);
    var glow = new Color(Mathf.Max(flyCol.r, 1f), Mathf.Max(flyCol.g, 0.78f), Mathf.Min(flyCol.b, 0.5f), 1f);
    var root = new GameObject("FX_Bundle");
    var model = (GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>($"{PROPS}/BundleKnot.prefab"));
    model.transform.SetParent(root.transform, false);
    model.transform.localRotation = Quaternion.Euler(0f, 25f, 0f);
    var spark = new GameObject("Spark"); spark.transform.SetParent(root.transform, false); spark.transform.localPosition = new Vector3(0f, 0.62f, 0f);

    var core = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(spark.transform, "Core", M("M_FX_GlowAdd"), false);
    var cm = core.main; cm.startLifetime = 0.5f; cm.startSpeed = 0f; cm.startSize = R2(0.16f, 0.22f); cm.startColor = glow; cm.prewarm = true; cm.maxParticles = 8;
    var ce = core.emission; ce.rateOverTime = 8f; var csh = core.shape; csh.enabled = false;
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(core, 0.3f, 0.7f);
    core.GetComponent<ParticleSystemRenderer>().sortingFudge = -200f;

    var halo = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(spark.transform, "Halo", M("M_FX_GlowAdd"), false);
    var hm = halo.main; hm.startLifetime = 2.4f; hm.startSpeed = 0f; hm.startSize = R2(1.5f, 1.9f);
    hm.startColor = new Color(glow.r, glow.g * 0.9f, glow.b * 0.8f, 0.32f); hm.prewarm = true; hm.maxParticles = 6;
    var he = halo.emission; he.rateOverTime = 1.6f; var hsh = halo.shape; hsh.enabled = false;
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(halo, 0.4f, 0.6f);
    var hso = halo.sizeOverLifetime; hso.enabled = true; hso.size = Curve(1f, 0f, 0.8f, 0.5f, 1f, 1f, 0.9f);   // дышит
    halo.GetComponent<ParticleSystemRenderer>().sortingFudge = -150f;

    var motes = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(spark.transform, "Motes", M("M_FX_GlowAdd"), true);
    var mm = motes.main; mm.startLifetime = R2(1.2f, 1.8f); mm.startSpeed = R2(0.15f, 0.35f); mm.startSize = R2(0.03f, 0.05f); mm.startColor = glow; mm.prewarm = true;
    var me = motes.emission; me.rateOverTime = 3f;
    var msh = motes.shape; msh.enabled = true; msh.shapeType = ParticleSystemShapeType.Sphere; msh.radius = 0.12f;
    var mv = motes.velocityOverLifetime; mv.enabled = true; mv.space = ParticleSystemSimulationSpace.World; mv.x = R2(0f, 0f); mv.y = R2(0.15f, 0.3f); mv.z = R2(0f, 0f);
    var mn = motes.noise; mn.enabled = true; mn.strength = 0.25f; mn.frequency = 0.8f;
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Fade(motes, 0.2f, 0.6f);
    motes.GetComponent<ParticleSystemRenderer>().sortingFudge = -150f;

    var l = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.PointLight(spark.transform, "Light", new Color(1f, 0.72f, 0.38f), 1.6f, 3.5f, 0.2f, 2.2f);
    Save(root, $"{PF}/FX_Bundle.prefab");
}

// ================= Зарубка на дубе (В4) =================
// Затёс 0,8 × 1,0 м, чуть выгнут по стволу; материал OccluderLit (вырез у дерева работает и для зарубки),
// с отсечкой альфы по краю наплыва. Свет НЕ светится сам: заметна, только когда её освещает огонь алтаря рядом,
// в тумане — тёмная и невидная (так и нужно по В4). Лицо — +Z префаба (метка 14_notch смотрит от ствола к камере).
{
    var tex = Tex("Assets/Art/Generated/Textures/Props/OakNotch.png");
    string matPath = "Assets/Art/Generated/Materials/Props/M_OakNotch.mat";
    if (!UnityEditor.AssetDatabase.IsValidFolder("Assets/Art/Generated/Materials/Props")) UnityEditor.AssetDatabase.CreateFolder("Assets/Art/Generated/Materials", "Props");
    var mat = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>(matPath);
    if (mat == null) { mat = new Material(Shader.Find("StealthCastle/OccluderLit")); UnityEditor.AssetDatabase.CreateAsset(mat, matPath); }
    mat.shader = Shader.Find("StealthCastle/OccluderLit");
    mat.SetTexture("_BaseMap", tex); mat.SetColor("_BaseColor", Color.white);
    mat.SetFloat("_AlphaClip", 1f); mat.EnableKeyword("_ALPHATEST_ON"); mat.SetFloat("_Cutoff", 0.5f);
    mat.SetFloat("_Smoothness", 0.1f); mat.SetFloat("_SpecularHighlights", 0f); mat.EnableKeyword("_SPECULARHIGHLIGHTS_OFF");
    mat.SetFloat("_EnvironmentReflections", 0f); mat.EnableKeyword("_ENVIRONMENTREFLECTIONS_OFF");
    mat.renderQueue = (int)UnityEngine.Rendering.RenderQueue.AlphaTest;
    UnityEditor.EditorUtility.SetDirty(mat);

    // Сетка: 6×6 квадов, изгиб по окружности ствола (радиус bend), лицом к +Z
    float w = 0.8f, h = 1.0f, bend = 1.7f;   // изгиб — по радиусу ствола у зарубки (~1,7 м)
    int nx = 6, ny = 6;
    var verts = new System.Collections.Generic.List<Vector3>(); var uvs = new System.Collections.Generic.List<Vector2>(); var nrm = new System.Collections.Generic.List<Vector3>(); var tris = new System.Collections.Generic.List<int>();
    for (int j = 0; j <= ny; j++)
        for (int i = 0; i <= nx; i++)
        {
            float u = (float)i / nx, v = (float)j / ny;
            float a = (0.5f - u) * w / bend;   // лицом к +Z: справа на экране — больший u (надпись не зеркальна)
            verts.Add(new Vector3(Mathf.Sin(a) * bend, (v - 0.5f) * h, (Mathf.Cos(a) - 1f) * bend));
            nrm.Add(new Vector3(Mathf.Sin(a), 0f, Mathf.Cos(a)));
            uvs.Add(new Vector2(u, v));
        }
    for (int j = 0; j < ny; j++)
        for (int i = 0; i < nx; i++)
        {
            int a0 = j * (nx + 1) + i, a1 = a0 + 1, b0 = a0 + nx + 1, b1 = b0 + 1;
            tris.AddRange(new[] { a0, b0, a1, a1, b0, b1 });   // лицо — +Z (проверено снимком Game-вида; OccluderLit отбрасывает изнанку)
        }
    var mesh = new Mesh { name = "OakNotch" };
    mesh.SetVertices(verts); mesh.SetNormals(nrm); mesh.SetUVs(0, uvs); mesh.SetTriangles(tris, 0); mesh.RecalculateBounds(); mesh.RecalculateTangents();
    if (!UnityEditor.AssetDatabase.IsValidFolder("Assets/Art/Generated/Furniture/OakNotch")) UnityEditor.AssetDatabase.CreateFolder("Assets/Art/Generated/Furniture", "OakNotch");
    string meshPath = "Assets/Art/Generated/Furniture/OakNotch/OakNotch_Mesh.asset";
    var old = UnityEditor.AssetDatabase.LoadAssetAtPath<Mesh>(meshPath);
    if (old != null) { UnityEditor.EditorUtility.CopySerialized(mesh, old); mesh = old; } else UnityEditor.AssetDatabase.CreateAsset(mesh, meshPath);

    var root = new GameObject("OakNotch");
    var carve = new GameObject("Carving"); carve.transform.SetParent(root.transform, false);
    carve.AddComponent<MeshFilter>().sharedMesh = mesh;
    var mr = carve.AddComponent<MeshRenderer>(); mr.sharedMaterial = mat;
    mr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off; mr.receiveShadows = true;
    Save(root, $"{PROPS}/OakNotch.prefab");
}

UnityEditor.AssetDatabase.SaveAssets();
return "built: " + string.Join(", ", log);
