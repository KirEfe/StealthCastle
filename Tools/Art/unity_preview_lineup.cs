// Проверочные кадры с игровой камеры (38°, yaw 45°, FOV 35) в служебной preview-сцене: открытые сцены не трогаются,
// слот редактора не нужен. Только вне Play.  unity command script eval_file --file Tools/Art/unity_preview_lineup.cs
// MODE = "res": точки сбора — ряд полных и ряд собранных, день и ночь, 15 м и 7 м → ArtSource/Generated/Props/res_points/unity_*.png
// MODE = "leshy": клипы «дела» деда (кандидаты из UAL), по 3 фазы → Concepts/Characters/leshy/chores/<клип>_<фаза>.png
if (UnityEditor.EditorApplication.isPlaying || UnityEditor.EditorApplication.isCompiling) return "editor busy (Play/compile) — ждать";
string MODE = System.IO.File.Exists("Temp/preview_mode.txt") ? System.IO.File.ReadAllText("Temp/preview_mode.txt").Trim() : "res";
var sc = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
var made = new System.Collections.Generic.List<UnityEngine.Object>();
GameObject Put(string path, Vector3 pos, float yaw)
{
    var pf = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(path);
    var go = (GameObject)UnityEngine.Object.Instantiate(pf);
    UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go, sc);
    go.transform.SetPositionAndRotation(pos, Quaternion.Euler(0f, yaw, 0f));
    return go;
}
var floor = GameObject.CreatePrimitive(PrimitiveType.Plane);
UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(floor, sc);
floor.transform.localScale = Vector3.one * 6f;
var fm = new Material(Shader.Find("Universal Render Pipeline/Lit")); made.Add(fm);
floor.GetComponent<Renderer>().sharedMaterial = fm;
var lg = new GameObject("Sun"); UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(lg, sc);
var light = lg.AddComponent<Light>(); light.type = LightType.Directional; light.shadows = LightShadows.Soft;
lg.transform.rotation = Quaternion.Euler(48f, -35f, 0f);
var cg = new GameObject("Cam"); UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(cg, sc);
var cam = cg.AddComponent<Camera>(); cam.scene = sc; cam.fieldOfView = 35f; cam.clearFlags = CameraClearFlags.SolidColor;
var shots = new System.Collections.Generic.List<string>();
float pitch = 38f;   // игровая камера; для поз Лешего — сбоку, почти на уровне глаз
void Shot(Vector3 target, float dist, string file, int W, int H)
{
    var rot = Quaternion.Euler(pitch, 45f, 0f);
    cam.transform.SetPositionAndRotation(target - rot * Vector3.forward * dist, rot);
    var rt = new RenderTexture(W, H, 24) { antiAliasing = 4 };
    cam.targetTexture = rt; cam.Render();
    RenderTexture.active = rt;
    var tex = new Texture2D(W, H, TextureFormat.RGB24, false);
    tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
    RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(rt);
    System.IO.Directory.CreateDirectory(System.IO.Path.GetDirectoryName(file));
    System.IO.File.WriteAllBytes(file, tex.EncodeToPNG());
    UnityEngine.Object.DestroyImmediate(tex);
    shots.Add(file);
}
void Day(bool day)
{
    light.intensity = day ? 1.3f : 0.18f;
    light.color = day ? new Color(1f, 0.95f, 0.86f) : new Color(0.55f, 0.65f, 0.95f);
    cam.backgroundColor = day ? new Color(0.32f, 0.36f, 0.34f) : new Color(0.04f, 0.05f, 0.07f);
    fm.SetColor("_BaseColor", day ? new Color(0.36f, 0.42f, 0.26f) : new Color(0.12f, 0.15f, 0.12f));
}
if (MODE == "res")
{
    // вдоль экранной горизонтали (камера смотрит по yaw 45): ось (1,0,−1); ряды — вглубь (1,0,1). Префаб без поворота
    var kinds = new[] { "Nettle", "Wax", "Wood", "Herb", "Mushroom", "Resin", "Berry", "Birchbark", "Clay" };
    var ax = new Vector3(1f, 0f, -1f).normalized; var dp = new Vector3(1f, 0f, 1f).normalized;
    for (int i = 0; i < kinds.Length; i++)
    {
        var p = ax * ((i - 4) * 1.7f);
        var full = Put($"Assets/Prefabs/Isometric3D/Props/Resources/ResourcePoint_{kinds[i]}.prefab", p + dp * 1.6f, 0f);
        var empty = Put($"Assets/Prefabs/Isometric3D/Props/Resources/ResourcePoint_{kinds[i]}.prefab", p - dp * 1.6f, 0f);
        empty.transform.Find("Full").gameObject.SetActive(false); empty.transform.Find("Empty").gameObject.SetActive(true);
        foreach (var ps in full.GetComponentsInChildren<ParticleSystem>()) ps.Simulate(1.5f, true, true);
    }
    var hero = Put("Assets/Prefabs/Isometric3D/PlayerModel.prefab", ax * 8.2f, 225f);   // масштаб
    foreach (bool day in new[] { true, false })
    {
        Day(day);
        Shot(Vector3.zero, 15f, $"ArtSource/Generated/Props/res_points/unity_{(day ? "day" : "night")}_game.png", 1800, 1000);
        Shot(ax * -4f, 7f, $"ArtSource/Generated/Props/res_points/unity_{(day ? "day" : "night")}_close_a.png", 1400, 900);
        Shot(ax * 3.5f, 7f, $"ArtSource/Generated/Props/res_points/unity_{(day ? "day" : "night")}_close_b.png", 1400, 900);
    }
}
else
{
    Day(true); pitch = 8f;
    var lib = new System.Collections.Generic.Dictionary<string, AnimationClip>();
    foreach (var f in new[] { "UAL1_Standard", "UAL2_Standard" })
        foreach (var a in UnityEditor.AssetDatabase.LoadAllAssetsAtPath($"Assets/ThirdParty/Quaternius/UniversalAnimationLibrary/{f}.fbx"))
            if (a is AnimationClip c && !c.name.StartsWith("__preview__")) lib[c.name] = c;
    var dad = Put("Assets/Prefabs/Isometric3D/Characters/Leshy.prefab", Vector3.zero, 100f);   // в три четверти: поза читается сбоку, лицо видно
    var anim = dad.GetComponentInChildren<Animator>();
    if (!UnityEditor.AnimationMode.InAnimationMode()) UnityEditor.AnimationMode.StartAnimationMode();
    string info = "";
    var clipList = System.IO.File.Exists("Temp/preview_clips.txt") ? System.IO.File.ReadAllText("Temp/preview_clips.txt").Trim().Split(',')
        : new[] { "Farm_Harvest", "Farm_PlantSeed", "Fixing_Kneeling", "PickUp_Table", "Interact", "Farm_Watering" };
    foreach (var clipName in clipList)
    {
        if (!lib.TryGetValue(clipName, out var clip)) { info += $"no {clipName}; "; continue; }
        info += $"{clipName} {clip.length:0.0}s loop={clip.isLooping}; ";
        foreach (var ph in new[] { 0.2f, 0.5f, 0.8f })
        {
            UnityEditor.AnimationMode.BeginSampling();
            UnityEditor.AnimationMode.SampleAnimationClip(anim.gameObject, clip, ph * clip.length);
            UnityEditor.AnimationMode.EndSampling();
            // Скиннинг в preview-сцене сам не обновляется (сетка стоит в старой позе, кости ушли) — запекаем позу в копии
            var baked = new System.Collections.Generic.List<GameObject>();
            foreach (var smr in dad.GetComponentsInChildren<SkinnedMeshRenderer>())
            {
                if (!smr.enabled) continue;
                var mesh = new Mesh(); smr.BakeMesh(mesh, true); made.Add(mesh);
                var go = new GameObject("baked"); UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go, sc);
                go.transform.SetPositionAndRotation(smr.transform.position, smr.transform.rotation);
                go.AddComponent<MeshFilter>().sharedMesh = mesh; go.AddComponent<MeshRenderer>().sharedMaterials = smr.sharedMaterials;
                smr.enabled = false; baked.Add(go);
            }
            Shot(new Vector3(0f, 1.1f, 0f), 7f, $"Concepts/Characters/leshy/chores/{clipName}_{(int)(ph * 10)}.png", 700, 700);
            foreach (var go in baked) UnityEngine.Object.DestroyImmediate(go);
            foreach (var smr in dad.GetComponentsInChildren<SkinnedMeshRenderer>(true)) smr.enabled = true;
        }
    }
    shots.Add(info);
    if (UnityEditor.AnimationMode.InAnimationMode()) UnityEditor.AnimationMode.StopAnimationMode();
}
UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(sc);
foreach (var o in made) UnityEngine.Object.DestroyImmediate(o);
return string.Join("\n", shots);
