// Кадры для утверждения UI блока 3 (Concepts/UI/hud_v2/): префабы на холсте 1920×1080 поверх кадра из игры.
// Рисуется в preview-сцене — открытые сцены не трогает. Компоненты кода в эдиторе не работают, поэтому состояния
// (уровень маны, свеча, подсветки) выставляются здесь руками — как их будет ставить код.
// Запуск (не в Play): unity command script eval_file --file Tools/Art/unity_ui_block3_shots.cs
if (UnityEditor.EditorApplication.isPlaying) { Debug.LogError("[UI блок 3] редактор в Play — кадры не снимаю"); return "Play"; }
const string PF = "Assets/Prefabs/Isometric3D/UI";
const string OUT = "Concepts/UI/hud_v2";
System.IO.Directory.CreateDirectory(OUT);
var shots = new System.Collections.Generic.List<string>();

Texture2D LoadPng(string path)
{
    var t = new Texture2D(2, 2, TextureFormat.RGBA32, false);
    t.LoadImage(System.IO.File.ReadAllBytes(path));
    return t;
}
void Shot(string file, string bgPath, System.Action<RectTransform> fill)
{
    var scene = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
    var camGo = new GameObject("Cam"); UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(camGo, scene);
    var cam = camGo.AddComponent<Camera>(); cam.scene = scene; cam.clearFlags = CameraClearFlags.SolidColor; cam.backgroundColor = Color.black;
    cam.orthographic = true; cam.cullingMask = ~0;
    var rt = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32); cam.targetTexture = rt;
    var cGo = new GameObject("Canvas", typeof(RectTransform)); UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(cGo, scene);
    cGo.layer = LayerMask.NameToLayer("UI");
    var canvas = cGo.AddComponent<Canvas>(); canvas.renderMode = RenderMode.ScreenSpaceCamera; canvas.worldCamera = cam; canvas.planeDistance = 1f;
    var sc = cGo.AddComponent<UnityEngine.UI.CanvasScaler>(); sc.uiScaleMode = UnityEngine.UI.CanvasScaler.ScaleMode.ScaleWithScreenSize;
    sc.referenceResolution = new Vector2(1920, 1080); sc.matchWidthOrHeight = 1f;
    var root = (RectTransform)cGo.transform;
    if (bgPath != null)
    {
        var bg = new GameObject("BG", typeof(RectTransform)); bg.transform.SetParent(root, false);
        var bgt = (RectTransform)bg.transform; bgt.anchorMin = Vector2.zero; bgt.anchorMax = Vector2.one; bgt.offsetMin = bgt.offsetMax = Vector2.zero;
        var tex = LoadPng(bgPath);
        var raw = bg.AddComponent<UnityEngine.UI.RawImage>(); raw.texture = tex;
        float a = tex.width / (float)tex.height, want = 16f / 9f; // обрезка «cover» под 16:9
        raw.uvRect = a > want ? new Rect((1 - want / a) / 2, 0, want / a, 1) : new Rect(0, (1 - a / want) / 2, 1, a / want);
    }
    fill(root);
    Canvas.ForceUpdateCanvases();
    foreach (var t in root.GetComponentsInChildren<TMPro.TMP_Text>(true)) t.ForceMeshUpdate();
    foreach (var l in root.GetComponentsInChildren<UnityEngine.UI.LayoutGroup>(true)) UnityEngine.UI.LayoutRebuilder.ForceRebuildLayoutImmediate((RectTransform)l.transform);
    Canvas.ForceUpdateCanvases();
    cam.Render(); cam.Render();
    var prev = RenderTexture.active; RenderTexture.active = rt;
    var img = new Texture2D(1920, 1080, TextureFormat.RGB24, false); img.ReadPixels(new Rect(0, 0, 1920, 1080), 0, 0); img.Apply();
    RenderTexture.active = prev;
    System.IO.File.WriteAllBytes($"{OUT}/{file}", img.EncodeToPNG());
    cam.targetTexture = null; UnityEngine.Object.DestroyImmediate(rt);
    UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(scene);
    shots.Add(file);
}
GameObject Put(RectTransform parent, string prefab)
{
    var p = UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>($"{PF}/{prefab}.prefab");
    var go = (GameObject)UnityEngine.Object.Instantiate(p, parent, false); go.name = prefab;
    return go;
}
void Alpha(GameObject go, string child, float a) { var t = child == null ? go.transform : go.transform.Find(child); if (t != null) t.GetComponent<CanvasGroup>().alpha = a; }
void Active(GameObject go, string child, bool on) { var t = go.transform.Find(child); if (t != null) t.gameObject.SetActive(on); }

string forestDay = "Concepts/Characters/leshy/scene_z1_final_risen_day.png";
string forestNight = "Concepts/Characters/leshy/scene_z1_final_heap_night.png";
string home = "Concepts/Characters/rjabina_v2/unity/home_hearth_day.png";

// 1) HUD в лесу днём: всё, что видно при обычной вылазке
Shot("hud_forest_day.png", forestDay, r =>
{
    Put(r, "UI_Mana"); Put(r, "UI_Candles"); Put(r, "UI_Gifts"); Put(r, "UI_DayDial"); Put(r, "UI_Quest");
    Put(r, "UI_Speech"); var bh = Put(r, "UI_BagHud"); Alpha(bh, "Pickup", 1f);
    var m = Put(r, "UI_Medallion"); Alpha(m, "Bloom", 1f);
});
// 2) Ночь, мало маны, колесо даров открыто, сумка полна
Shot("hud_night_wheel_lowmana.png", forestNight, r =>
{
    var fog = Put(r, "UI_LowManaFog"); Alpha(fog, null, 0.85f);
    var mana = Put(r, "UI_Mana"); mana.transform.Find("Liquid").GetComponent<UnityEngine.UI.Image>().fillAmount = 0.16f;
    var c = Put(r, "UI_Candles"); c.transform.Find("Burning/Body").GetComponent<UnityEngine.UI.Image>().fillAmount = 0.25f;
    var fl = (RectTransform)c.transform.Find("Burning/Flame"); fl.anchorMin = fl.anchorMax = new Vector2(0.5f, 0.25f);
    c.transform.Find("Count").GetComponent<TMPro.TMP_Text>().text = "1";
    var g = Put(r, "UI_Gifts");
    g.transform.Find("Gift_0/Icon").GetComponent<UnityEngine.UI.Image>().sprite = UnityEditor.AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Art/UI/Hud/UI_Gift_Fire_Off.png");
    Alpha(g, "Gift_0/Glow", 0f);
    var d = Put(r, "UI_DayDial"); d.transform.Find("Disc").localEulerAngles = new Vector3(0, 0, -150f);
    Put(r, "UI_Quest");
    var b = Put(r, "UI_BagHud"); Active(b, "Bag", false); Active(b, "BagFull", true); Active(b, "FullLabel", true);
    b.transform.Find("Count/Text").GetComponent<TMPro.TMP_Text>().text = "6/6";
    var m = Put(r, "UI_Medallion"); Alpha(m, "Bloom", 1f);
    Put(r, "UI_GiftWheel");
});
// 3) Окно сумки и окно сундука — дома
Shot("window_bag.png", home, r => { Put(r, "UI_Mana"); Put(r, "UI_DayDial"); Put(r, "UI_BagWindow"); });
Shot("window_chest.png", home, r =>
{
    Put(r, "UI_DayDial");
    var w = Put(r, "UI_ChestWindow");
    Active(w, "ChestPanel/Grid/Slot_0/Select", true);
});
// 4) Конец среза: медальон горит (Burn) + карточка; карточка страницы Земли
Shot("end_card.png", forestDay, r =>
{
    var m = Put(r, "UI_Medallion"); Alpha(m, "Bloom", 1f); Alpha(m, "Burn", 1f);
    Put(r, "UI_EndCard");
});
Shot("medallion_warm_burn.png", forestDay, r =>
{
    var a = Put(r, "UI_Medallion"); Alpha(a, "Bloom", 1f); Alpha(a, "Warm", 1f);
    ((RectTransform)a.transform).anchoredPosition = new Vector2(-560, -300);
    var b = Put(r, "UI_Medallion"); Alpha(b, "Bloom", 1f); Alpha(b, "Burn", 1f);
    ((RectTransform)b.transform).anchoredPosition = new Vector2(-260, -300);
});
Shot("page_card_earth.png", forestDay, r => Put(r, "UI_PageCard_Earth"));
Debug.Log("[UI блок 3] кадры: " + string.Join(", ", shots));
return string.Join(", ", shots);
