// «Дом и опушка в одном облике» (решение автора 2026-12-04): кадры земли за оградой Home и опушки Z1 с одной камеры.
// Сцены открываются как preview-сцены (EditorSceneManager.OpenPreviewScene): открытые сцены не трогаются, слот не нужен.
// Свет одинаковый, без профиля суток и тумана (их ставит игра) — сравнивается только земля и то, что на ней.
//   unity command script eval_file --file Tools/Art/unity_home_vs_z1.cs   → ArtSource/Look/home_vs_z1/*.png
if (UnityEditor.EditorApplication.isPlaying || UnityEditor.EditorApplication.isCompiling) return "editor busy (Play/compile) — ждать";
var log = new System.Text.StringBuilder();
System.IO.Directory.CreateDirectory("ArtSource/Look/home_vs_z1");
void Render(UnityEngine.SceneManagement.Scene sc, Vector3 target, string file, float dist)
{
    var lg = new GameObject("PvSun"); UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(lg, sc);
    var light = lg.AddComponent<Light>(); light.type = LightType.Directional; light.shadows = LightShadows.Soft;
    light.intensity = 1.3f; light.color = new Color(1f, 0.95f, 0.86f); lg.transform.rotation = Quaternion.Euler(48f, -35f, 0f);
    var cg = new GameObject("PvCam"); UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(cg, sc);
    var cam = cg.AddComponent<Camera>(); cam.scene = sc; cam.fieldOfView = 35f; cam.clearFlags = CameraClearFlags.SolidColor;
    cam.backgroundColor = new Color(0.32f, 0.36f, 0.34f); cam.farClipPlane = 200f;
    var rot = Quaternion.Euler(38f, 45f, 0f);
    cam.transform.SetPositionAndRotation(target - rot * Vector3.forward * dist, rot);
    const int W = 1600, H = 1000;
    var rt = new RenderTexture(W, H, 24) { antiAliasing = 4 };
    cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
    var tex = new Texture2D(W, H, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, W, H), 0, 0); tex.Apply();
    RenderTexture.active = null; cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(rt);
    System.IO.File.WriteAllBytes(file, tex.EncodeToPNG()); UnityEngine.Object.DestroyImmediate(tex);
    UnityEngine.Object.DestroyImmediate(lg); UnityEngine.Object.DestroyImmediate(cg);
    log.Append(file + "\n");
}
// Home: граница — плетень. Кадр на ограде (половина — двор, половина — за оградой) и 8 м за ней
{
    var sc = UnityEditor.SceneManagement.EditorSceneManager.OpenPreviewScene("Assets/Scenes/Isometric3D_Home.unity");
    var fence = new System.Collections.Generic.List<Vector3>();
    Bounds all = new Bounds(); bool any = false;
    foreach (var root in sc.GetRootGameObjects())
        foreach (var r in root.GetComponentsInChildren<Renderer>())
        {
            if (!any) { all = r.bounds; any = true; } else all.Encapsulate(r.bounds);
            if (r.name.Contains("Wattle") || r.transform.parent != null && r.transform.parent.name.Contains("Wattle")) fence.Add(r.bounds.center);
        }
    Vector3 c = Vector3.zero; foreach (var p in fence) c += p; if (fence.Count > 0) c /= fence.Count;
    Vector3 far = c; foreach (var p in fence) if (p.x + p.z < far.x + far.z) far = p;   // ближний к камере (yaw 45) край ограды: снаружи — к камере
    log.Append($"Home fence parts {fence.Count}, centre {c}, edge {far}, scene bounds {all}\n");
    var t = new Vector3(far.x, 0f, far.z);
    var terr = Terrain.activeTerrain; foreach (var root in sc.GetRootGameObjects()) { var tt = root.GetComponentInChildren<Terrain>(); if (tt) terr = tt; }
    if (terr) t.y = terr.SampleHeight(t) + terr.transform.position.y;
    Render(sc, t, "ArtSource/Look/home_vs_z1/home_fence.png", 15f);
    var o = t + (t - new Vector3(c.x, t.y, c.z)).normalized * 8f;
    if (terr) o.y = terr.SampleHeight(o) + terr.transform.position.y;
    Render(sc, o, "ArtSource/Look/home_vs_z1/home_outside.png", 15f);
    // Север (ЛД16): кромка двора у северного края плетня — видна ли пустота за террейном
    Vector3 north = c; foreach (var p in fence) if (p.z > north.z) north = p;
    var nt = new Vector3(north.x - 6f, 0f, north.z + 2f); if (terr) nt.y = terr.SampleHeight(nt) + terr.transform.position.y;
    Render(sc, nt, "ArtSource/Look/home_vs_z1/home_north.png", 15f);
    UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(sc);
}
// Z1: опушка у выхода из дома — точка из файла Temp/z1_point.txt (x,z) или центр террейна
{
    var sc = UnityEditor.SceneManagement.EditorSceneManager.OpenPreviewScene("Assets/Scenes/Isometric3D_Z1_v2test.unity");
    Terrain terr = null; foreach (var root in sc.GetRootGameObjects()) { var tt = root.GetComponentInChildren<Terrain>(); if (tt) terr = tt; }
    var t = terr.transform.position + terr.terrainData.size * 0.5f;
    if (System.IO.File.Exists("Temp/z1_point.txt")) { var s = System.IO.File.ReadAllText("Temp/z1_point.txt").Split(','); t = new Vector3(float.Parse(s[0], System.Globalization.CultureInfo.InvariantCulture), 0f, float.Parse(s[1], System.Globalization.CultureInfo.InvariantCulture)); }
    t.y = terr.SampleHeight(t) + terr.transform.position.y;
    log.Append($"Z1 point {t}\n");
    Render(sc, t, "ArtSource/Look/home_vs_z1/z1_edge.png", 15f);
    UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(sc);
}
return log.ToString();
