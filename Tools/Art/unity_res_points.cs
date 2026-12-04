// Точки сбора (02 §13, В11): блик FX_ResourceGlint и префабы точек ResourcePoint_<Kind> для левелдизайна.
// Запуск в открытом редакторе (не во время Play): unity command script eval_file --file Tools/Art/unity_res_points.cs
// Модели Res<Kind> / Res<Kind>_Empty — Tools/Blender/furniture/res_points.py → меню Build Furniture (Blender).
// Пересобирает только эти префабы (поверх, GUID прежний). Дальше их правят в инспекторе; файл — рецепт первой сборки.
// eval оборачивает код в метод: using нельзя, UnityEngine уже подключён — остальное полными именами
if (UnityEditor.EditorApplication.isPlaying || UnityEditor.EditorApplication.isCompiling) return "editor busy (Play/compile) — ждать";

const string FXF = "Assets/Prefabs/Isometric3D/FX";
const string PROPS = "Assets/Prefabs/Isometric3D/Props";
const string OUT = "Assets/Prefabs/Isometric3D/Props/Resources";
const string MATF = "Assets/Art/Generated/Materials/FX";
var log = new System.Collections.Generic.List<string>();
if (!UnityEditor.AssetDatabase.IsValidFolder(OUT)) UnityEditor.AssetDatabase.CreateFolder(PROPS, "Resources");

ParticleSystem.MinMaxCurve R2(float a, float b) => new ParticleSystem.MinMaxCurve(a, b);

// ================= Блик (решение автора 2026-12-04: блик вместо пульса) =================
// Почему так: 02 §13 — «точка читается в тумане бликом». Две-три тёплые звёздочки вспыхивают и гаснут над полной точкой
// в случайных местах; рисуются поверх тумана (sortingFudge, как узелок), без света — точек в лесу десятки.
// У собранной точки блика нет: видно, что брать нечего.
{
    string texPath = "Assets/Art/Generated/Textures/FX/FX_Twinkle.png";
    var imp = (UnityEditor.TextureImporter)UnityEditor.AssetImporter.GetAtPath(texPath);
    if (imp != null && (!imp.alphaIsTransparency || imp.wrapMode != TextureWrapMode.Clamp)) { imp.alphaIsTransparency = true; imp.wrapMode = TextureWrapMode.Clamp; imp.SaveAndReimport(); }
    var tex = UnityEditor.AssetDatabase.LoadAssetAtPath<Texture2D>(texPath);
    string matPath = $"{MATF}/M_FX_Twinkle.mat";
    var mat = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>(matPath);
    if (mat == null) { mat = new Material(Shader.Find("Universal Render Pipeline/Particles/Unlit")) { name = "M_FX_Twinkle" }; UnityEditor.AssetDatabase.CreateAsset(mat, matPath); }
    StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.SetupTransparent(mat, true);
    mat.SetTexture("_BaseMap", tex); mat.SetColor("_BaseColor", Color.white);
    UnityEditor.EditorUtility.SetDirty(mat);

    var root = new GameObject("FX_ResourceGlint");
    var ps = StealthCastle.Isometric3D.EditorTools.FxPrefabs3D.Ps(root.transform, "Twinkle", mat, false);
    var m = ps.main; m.startLifetime = R2(0.7f, 1.1f); m.startSpeed = 0f; m.startSize = R2(0.34f, 0.5f);
    m.startColor = new ParticleSystem.MinMaxGradient(new Color(1f, 0.93f, 0.7f), new Color(1f, 0.8f, 0.45f));
    m.startRotation = R2(0f, 0.6f); m.prewarm = true; m.maxParticles = 6;
    var e = ps.emission; e.rateOverTime = 3f;
    var sh = ps.shape; sh.enabled = true; sh.shapeType = ParticleSystemShapeType.Sphere; sh.radius = 0.28f;
    var sz = ps.sizeOverLifetime; sz.enabled = true;   // вспыхнула → погасла
    sz.size = new ParticleSystem.MinMaxCurve(1f, new AnimationCurve(new Keyframe(0f, 0f), new Keyframe(0.3f, 1f), new Keyframe(1f, 0f)));
    var rot = ps.rotationOverLifetime; rot.enabled = true; rot.z = R2(-0.6f, 0.6f);
    ps.GetComponent<ParticleSystemRenderer>().sortingFudge = -150f;
    UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, $"{FXF}/FX_ResourceGlint.prefab");
    UnityEngine.Object.DestroyImmediate(root);
    log.Add("FX_ResourceGlint");
}

// ================= Префабы точек: корень ResourceNode3D, дети Full (+ Glint) и Empty =================
// Высота блика — над тем, что собирают (соты в дупле, натёки смолы, завитки бересты). Ось вида — ResourceKind3D.
var kinds = new (string kind, StealthCastle.Isometric3D.World.ResourceKind3D k, Vector3 glint)[]
{
    ("Nettle", StealthCastle.Isometric3D.World.ResourceKind3D.Nettle, new Vector3(0f, 0.85f, 0f)),
    ("Wax", StealthCastle.Isometric3D.World.ResourceKind3D.Wax, new Vector3(0f, 0.72f, -0.5f)),
    ("Wood", StealthCastle.Isometric3D.World.ResourceKind3D.Wood, new Vector3(0f, 0.4f, 0f)),
    ("Herb", StealthCastle.Isometric3D.World.ResourceKind3D.Herb, new Vector3(0f, 0.7f, 0f)),
    ("Mushroom", StealthCastle.Isometric3D.World.ResourceKind3D.Mushroom, new Vector3(0f, 0.45f, 0f)),
    ("Resin", StealthCastle.Isometric3D.World.ResourceKind3D.Resin, new Vector3(0f, 0.55f, -0.35f)),
    ("Berry", StealthCastle.Isometric3D.World.ResourceKind3D.Berry, new Vector3(0f, 0.6f, 0f)),
    ("Birchbark", StealthCastle.Isometric3D.World.ResourceKind3D.Birchbark, new Vector3(0f, 0.6f, 0f)),
    ("Clay", StealthCastle.Isometric3D.World.ResourceKind3D.Clay, new Vector3(0f, 0.35f, 0f)),
};
var glintPf = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>($"{FXF}/FX_ResourceGlint.prefab");
// Масштаб модели внутри префаба (решение автора 2026-12-04): травы и грибы ×1,3 — вид узнаётся с 15 м, а не только блик
var modelScale = new System.Collections.Generic.Dictionary<string, float> { ["Herb"] = 1.3f, ["Mushroom"] = 1.3f };
foreach (var (kind, k, glint) in kinds)
{
    float ms = modelScale.TryGetValue(kind, out var msv) ? msv : 1f;
    var full = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>($"{PROPS}/Res{kind}.prefab");
    var empty = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>($"{PROPS}/Res{kind}_Empty.prefab");
    if (full == null || empty == null) { log.Add($"NO MODEL Res{kind}"); continue; }
    string path = $"{OUT}/ResourcePoint_{kind}.prefab";
    var root = new GameObject($"ResourcePoint_{kind}");
    var fullGo = new GameObject("Full"); fullGo.transform.SetParent(root.transform, false);
    // Лицо модели (−Z) — к игровой камере (yaw 45): поворот 45° внутри префаба, левелдизайн ставит точку без поворота
    fullGo.transform.localRotation = Quaternion.Euler(0f, 45f, 0f);
    var fm = (GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(full); fm.transform.SetParent(fullGo.transform, false); fm.transform.localScale = Vector3.one * ms;
    var g = (GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(glintPf); g.name = "Glint"; g.transform.SetParent(fullGo.transform, false); g.transform.localPosition = glint;
    var emptyGo = new GameObject("Empty"); emptyGo.transform.SetParent(root.transform, false); emptyGo.transform.localRotation = Quaternion.Euler(0f, 45f, 0f);
    var em = (GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(empty); em.transform.SetParent(emptyGo.transform, false); em.transform.localScale = Vector3.one * ms;
    emptyGo.SetActive(false);   // при сборе код включает Empty и выключает Full (Нужно от кода, 07 §2.1); пока ResourceNode3D прячет все рендереры
    var node = root.AddComponent<StealthCastle.Isometric3D.World.ResourceNode3D>();
    var so = new UnityEditor.SerializedObject(node);
    so.FindProperty("kind").intValue = (int)k;
    so.FindProperty("pulse").floatValue = 0f;    // решение автора 2026-12-04: блик вместо пульса
    so.ApplyModifiedPropertiesWithoutUndo();
    UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, path);
    UnityEngine.Object.DestroyImmediate(root);
    log.Add($"ResourcePoint_{kind}");
}
UnityEditor.AssetDatabase.SaveAssets();
return string.Join("\n", log);
