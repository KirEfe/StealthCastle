// Блок 3, визуал: HUD на префабах (02 §16, 06 §7.1), окна сумки и сундука (В12), конец среза (В15).
// Запуск в открытом редакторе (не в Play): unity command script eval_file --file Tools/Art/unity_ui_block3.cs
// Собирает ТОЛЬКО префабы ниже, поверх (GUID прежний). Компонентов кода не ставит — их ставит код (07 §12).
// UI_Medallion и UI_PageCard_Earth не пересобираются: в медальон добавляется слой Burn, карточка Земли — копия
// UI_PageCard_Fire с чистым листом и эмблемой (компонент PageCard3D и ссылки сохраняются).
// eval оборачивает код в метод: using нельзя, UnityEngine уже подключён — остальное полными именами

if (UnityEditor.EditorApplication.isPlaying) { Debug.LogError("[UI блок 3] редактор в Play — не собираю"); return "Play"; }
UnityEditor.AssetDatabase.Refresh();
const string ART = "Assets/Art/UI";
const string PF = "Assets/Prefabs/Isometric3D/UI";
var log = new System.Collections.Generic.List<string>();
var scene = UnityEditor.SceneManagement.EditorSceneManager.NewPreviewScene();
var font = TMPro.TMP_Settings.defaultFontAsset;
// Шрифт заголовков на ленте — Lora SemiBold (ассет делает unity_ui_ribbon_title.cs); нет — стандартный
var ribbonFont = UnityEditor.AssetDatabase.LoadAssetAtPath<TMPro.TMP_FontAsset>("Assets/Art/UI/Fonts/Lora-SemiBold SDF.asset") ?? font;

// ---------- ассеты ----------
Sprite Spr(string path, Vector4 border = default)
{
    var imp = (UnityEditor.TextureImporter)UnityEditor.AssetImporter.GetAtPath(path);
    if (imp == null) { Debug.LogError("[UI блок 3] нет " + path); return null; }
    bool dirty = imp.textureType != UnityEditor.TextureImporterType.Sprite || imp.spriteImportMode != UnityEditor.SpriteImportMode.Single
                 || imp.mipmapEnabled || !imp.alphaIsTransparency || imp.spriteBorder != border || imp.wrapMode != TextureWrapMode.Clamp;
    if (dirty)
    {
        imp.textureType = UnityEditor.TextureImporterType.Sprite;
        imp.spriteImportMode = UnityEditor.SpriteImportMode.Single;
        imp.mipmapEnabled = false; imp.alphaIsTransparency = true; imp.wrapMode = TextureWrapMode.Clamp;
        imp.spriteBorder = border;
        imp.SaveAndReimport();
    }
    return UnityEditor.AssetDatabase.LoadAssetAtPath<Sprite>(path);
}
Sprite H(string n, Vector4 b = default) => Spr($"{ART}/Hud/{n}.png", b);
Sprite Wn(string n, Vector4 b = default) => Spr($"{ART}/Window/{n}.png", b);

Material OutlineMat()
{
    string path = $"{ART}/Hud/TMP_Hud_Outline.mat";
    var m = UnityEditor.AssetDatabase.LoadAssetAtPath<Material>(path);
    if (m == null) { m = new Material(font.material) { name = "TMP_Hud_Outline" }; UnityEditor.AssetDatabase.CreateAsset(m, path); }
    m.shader = font.material.shader;
    m.SetTexture("_MainTex", font.material.GetTexture("_MainTex"));
    m.EnableKeyword("OUTLINE_ON"); m.SetFloat("_OutlineWidth", 0.24f); m.SetColor("_OutlineColor", new Color(0.13f, 0.08f, 0.05f, 1f));
    m.EnableKeyword("UNDERLAY_ON"); m.SetColor("_UnderlayColor", new Color(0f, 0f, 0f, 0.55f));
    m.SetFloat("_UnderlayOffsetX", 0.4f); m.SetFloat("_UnderlayOffsetY", -0.5f); m.SetFloat("_UnderlaySoftness", 0.35f);
    m.SetFloat("_FaceDilate", 0.1f);
    UnityEditor.EditorUtility.SetDirty(m);
    return m;
}
var outline = OutlineMat();
// Спрайты, которые ставит код (в префабах их нет): серые дары, портреты дающих задания
foreach (var n in new[] { "UI_Gift_Fire_Off", "UI_Gift_Earth_Off", "UI_Gift_Fire", "UI_Gift_Earth" }) H(n);
foreach (var n in new[] { "Leshy", "Rjabina", "Zemlyanika", "Medallion" }) Spr($"{ART}/Portraits/UI_Portrait_{n}.png");
foreach (var g in UnityEditor.AssetDatabase.FindAssets("t:Texture2D", new[] { $"{ART}/Resources" })) Spr(UnityEditor.AssetDatabase.GUIDToAssetPath(g));

// ---------- построители ----------
RectTransform Node(string name, Transform parent)
{
    var go = new GameObject(name, typeof(RectTransform));
    go.layer = LayerMask.NameToLayer("UI");
    if (parent == null) UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go, scene);
    else go.transform.SetParent(parent, false);
    return (RectTransform)go.transform;
}
// Угол: ax, ay — якорь и опора (0/0.5/1), pos — сдвиг от якоря, size — размер
RectTransform At(string name, Transform parent, float ax, float ay, Vector2 pos, Vector2 size, float px = -1, float py = -1)
{
    var rt = Node(name, parent);
    rt.anchorMin = rt.anchorMax = new Vector2(ax, ay);
    rt.pivot = new Vector2(px < 0 ? ax : px, py < 0 ? ay : py);
    rt.anchoredPosition = pos; rt.sizeDelta = size;
    return rt;
}
RectTransform Fill(string name, Transform parent, float x0 = 0, float y0 = 0, float x1 = 1, float y1 = 1)
{
    var rt = Node(name, parent);
    rt.anchorMin = new Vector2(x0, y0); rt.anchorMax = new Vector2(x1, y1);
    rt.offsetMin = rt.offsetMax = Vector2.zero;
    return rt;
}
UnityEngine.UI.Image Img(RectTransform rt, Sprite s, bool keepAspect = true, Color? c = null, bool ray = false)
{
    var im = rt.gameObject.AddComponent<UnityEngine.UI.Image>();
    im.sprite = s; im.preserveAspect = keepAspect && s != null && s.border == Vector4.zero;
    if (s != null && s.border != Vector4.zero) { im.type = UnityEngine.UI.Image.Type.Sliced; im.preserveAspect = false; }
    // мягкий край уже в низкой плашке, чтобы осталась плотная середина: множитель растёт, когда плашка ниже ~55 px
    if (s != null && s.name == "UI_SpeechBack") { float h = Mathf.Min(rt.rect.height, rt.rect.width); im.pixelsPerUnitMultiplier = h > 1f ? Mathf.Max(2f, 120f / h) : 2f; }
    im.color = c ?? Color.white; im.raycastTarget = ray;
    return im;
}
TMPro.TextMeshProUGUI Txt(RectTransform rt, string text, float size, Color c, TMPro.TextAlignmentOptions al, bool hud = false, bool wrap = false)
{
    var t = rt.gameObject.AddComponent<TMPro.TextMeshProUGUI>();
    t.font = font; if (hud) t.fontSharedMaterial = outline;
    t.text = text; t.fontSize = size; t.color = c; t.alignment = al;
    t.textWrappingMode = wrap ? TMPro.TextWrappingModes.Normal : TMPro.TextWrappingModes.NoWrap; t.overflowMode = TMPro.TextOverflowModes.Overflow; t.raycastTarget = false;
    return t;
}
CanvasGroup Group(RectTransform rt, float alpha) { var g = rt.gameObject.AddComponent<CanvasGroup>(); g.alpha = alpha; g.interactable = false; g.blocksRaycasts = false; return g; }
RectTransform Glow(Transform parent, Color c, float grow = 0.35f, float alpha = 0f)
{
    var g = Fill("Glow", parent, -grow, -grow, 1 + grow, 1 + grow);
    Img(g, Spr($"{ART}/UI_SoftGlow.png"), false, c); Group(g, alpha);
    Img(Fill("Inner", g, 0.18f, 0.18f, 0.82f, 0.82f), Spr($"{ART}/UI_SoftGlow.png"), false, c);   // второй слой: в линейном цвете один мягкий блик слишком бледный
    return g;
}
void Dots(Transform parent, int n, float size, Color c)
{
    var hl = parent.gameObject.AddComponent<UnityEngine.UI.HorizontalLayoutGroup>();
    hl.spacing = 3f; hl.childAlignment = TextAnchor.MiddleCenter; hl.childControlWidth = hl.childControlHeight = false;
    hl.childForceExpandWidth = hl.childForceExpandHeight = false;
    for (int i = 0; i < n; i++) Img(At($"Dot_{i}", parent, 0.5f, 0.5f, Vector2.zero, new Vector2(size, size)), H("UI_Dot"), true, c);
}
GameObject Save(RectTransform root, string name)
{
    string path = $"{PF}/{name}.prefab";
    var p = UnityEditor.PrefabUtility.SaveAsPrefabAsset(root.gameObject, path);
    UnityEngine.Object.DestroyImmediate(root.gameObject);
    log.Add(name);
    return p;
}

var cream = new Color(0.98f, 0.93f, 0.80f);
var amber = new Color(1f, 0.70f, 0.32f);
var giftGlow = new Color(1f, 0.55f, 0.15f); // свечение активного дара: на бледном тумане янтарь не читается
var teal = new Color(0.45f, 0.95f, 0.88f);
var ink = new Color(0.24f, 0.15f, 0.08f);
var shade = new Color(0.03f, 0.02f, 0.02f, 0.7f);
var vS = new Vector4(48, 48, 48, 48);            // UI_SpeechBack — 9-срез
var plateB = new Vector4(72, 22, 72, 22);        // UI_Prompt_Plate (кнопки) — как в блоке 1
var btnB = new Vector4(22, 16, 22, 16);          // UI_Button
var leatherB = new Vector4(40, 40, 40, 40);
var chestB = new Vector4(46, 46, 46, 46);
var cellB = new Vector4(0, 0, 0, 0);

// ================= HUD =================
// 2. Мало маны — туман по краям (на весь экран, альфа CanvasGroup — от кода)
{
    var root = Fill("UI_LowManaFog", null); Group(root, 0f);
    Img(Fill("Fog", root), H("UI_LowManaFog"), false);
    Save(root, "UI_LowManaFog");
}
// 1. Мана — колба: пустая колба, жидкость (Filled снизу), блики
{
    var root = At("UI_Mana", null, 0, 0, new Vector2(24, 18), new Vector2(170, 190));
    Img(Fill("Flask", root), H("UI_ManaFlask_Empty"));
    var liq = Img(Fill("Liquid", root, 0.1304f, 0.2438f, 0.8696f, 0.9011f), H("UI_ManaLiquid"), false);
    liq.type = UnityEngine.UI.Image.Type.Filled; liq.fillMethod = UnityEngine.UI.Image.FillMethod.Vertical;
    liq.fillOrigin = (int)UnityEngine.UI.Image.OriginVertical.Bottom; liq.fillAmount = 0.65f;
    Img(Fill("Glass", root), H("UI_ManaGlass"));
    Save(root, "UI_Mana");
}
// 3. Свечи — связка с числом; горящая свеча тает (Body Filled снизу, Flame — якорь по Y = fillAmount)
{
    var root = At("UI_Candles", null, 0, 0, new Vector2(34, 218), new Vector2(150, 140));
    Img(At("Bundle", root, 0, 0, Vector2.zero, new Vector2(74, 132)), H("UI_CandleBundle"));
    Txt(At("Count", root, 0, 0, new Vector2(56, -6), new Vector2(60, 44)), "3", 38, cream, TMPro.TextAlignmentOptions.BottomLeft, true);
    var burn = At("Burning", root, 0, 0, new Vector2(104, 2), new Vector2(34, 66));
    var body = Img(Fill("Body", burn), H("UI_Candle"), false);
    body.type = UnityEngine.UI.Image.Type.Filled; body.fillMethod = UnityEngine.UI.Image.FillMethod.Vertical;
    body.fillOrigin = (int)UnityEngine.UI.Image.OriginVertical.Bottom; body.fillAmount = 0.7f;
    var fl = Node("Flame", burn); fl.anchorMin = fl.anchorMax = new Vector2(0.5f, 0.7f); fl.pivot = new Vector2(0.5f, 0.12f);
    fl.anchoredPosition = Vector2.zero; fl.sizeDelta = new Vector2(30, 38);
    Glow(fl, amber, 0.8f, 0.8f);
    Img(Fill("Fire", fl), H("UI_CandleFlame"));
    Save(root, "UI_Candles");
}
// 4. Дары — два медальона: активный светится, цена — точки, серый (_Off) — маны не хватает, гнездо — дара ещё нет
{
    var root = At("UI_Gifts", null, 0, 0, new Vector2(206, 34), new Vector2(232, 128));
    string[] icons = { "UI_Gift_Fire", "UI_Gift_Earth_Off" };
    for (int i = 0; i < 2; i++)
    {
        var g = At($"Gift_{i}", root, 0, 0, new Vector2(i * 120, 24), new Vector2(104, 104));
        // Активный дар (2026-12-04): ореол шире, тёплый оранжевый, два внутренних слоя за краем иконки — прежний
        // Inner целиком лежал под иконкой, и на светлом тумане свечения почти не было видно
        var gl = Glow(g, giftGlow, 0.5f, i == 0 ? 0.9f : 0f);
        var inner = (RectTransform)gl.Find("Inner"); inner.anchorMin = new Vector2(0.08f, 0.08f); inner.anchorMax = new Vector2(0.92f, 0.92f);
        Img(Fill("Inner2", gl, 0.08f, 0.08f, 0.92f, 0.92f), Spr($"{ART}/UI_SoftGlow.png"), false, giftGlow);
        Img(Fill("Socket", g), H("UI_GiftSocket")).gameObject.SetActive(false);
        Img(Fill("Icon", g), H(icons[i]));
        var cost = At("Cost", g, 0.5f, 0, new Vector2(0, -6), new Vector2(104, 16), 0.5f, 1f);
        Dots(cost, 2, 14, teal);
    }
    Save(root, "UI_Gifts");
}
// 4. Колесо даров (зажатая Q) — 8 гнёзд по кругу над медальонами, экран приглушён
{
    var root = Fill("UI_GiftWheel", null);
    Img(Fill("Dim", root), null, false, new Color(0.02f, 0.03f, 0.04f, 0.45f));
    var wheel = At("Wheel", root, 0, 0, new Vector2(470, 470), new Vector2(560, 560), 0.5f, 0.5f);
    Img(Fill("Ring", wheel, 0.09f, 0.09f, 0.91f, 0.91f), H("UI_WheelRing"));
    float rad = 228f;
    string[] fill = { "UI_Gift_Fire", "UI_Gift_Earth" };
    for (int i = 0; i < 8; i++)
    {
        float a = i * Mathf.PI * 2f / 8f;   // по часовой от верха
        var s = At($"Socket_{i}", wheel, 0.5f, 0.5f, new Vector2(Mathf.Sin(a) * rad, Mathf.Cos(a) * rad), new Vector2(112, 112), 0.5f, 0.5f);
        Glow(s, amber, 0.35f, i == 0 ? 0.9f : 0f).name = "Hover";
        Img(Fill("Frame", s), H("UI_GiftSocket"));
        var ic = Img(Fill("Icon", s), i < 2 ? H(fill[i]) : null);
        if (i >= 2) ic.gameObject.SetActive(false);
        var cost = At("Cost", s, 0.5f, 0, new Vector2(0, -4), new Vector2(112, 14), 0.5f, 1f);
        Dots(cost, 2, 12, teal);
        if (i >= 2) cost.gameObject.SetActive(false);
    }
    var label = At("Label", wheel, 0.5f, 0.5f, new Vector2(0, 8), new Vector2(260, 50), 0.5f, 0.5f);
    Txt(label, "Огонь", 36, cream, TMPro.TextAlignmentOptions.Center, true);
    var lc = At("LabelCost", wheel, 0.5f, 0.5f, new Vector2(0, -30), new Vector2(200, 18), 0.5f, 0.5f);
    Dots(lc, 2, 16, teal);
    Save(root, "UI_GiftWheel");
}
// 5. Сутки — диск «солнце / луна» поворачивается под стрелкой рамки
{
    var root = At("UI_DayDial", null, 0.5f, 1, new Vector2(0, -30), new Vector2(132, 132));
    Img(Fill("Disc", root, 0.2f, 0.2f, 0.8f, 0.8f), H("UI_DayDisc"));
    Img(Fill("Frame", root), H("UI_DayFrame"));
    Save(root, "UI_DayDial");
}
// 6. Задание — пергамент с портретом дающего и галочками/счётчиком; под ним строка шага
{
    var root = At("UI_Quest", null, 0, 1, new Vector2(22, -16), new Vector2(460, 240));
    var parch = At("Parchment", root, 0, 1, Vector2.zero, new Vector2(144, 182));
    Img(Fill("Paper", parch), H("UI_QuestParchment"), false);
    Img(Fill("Portrait", parch, 0.1f, 0.28f, 0.9f, 0.94f), Spr($"{ART}/Portraits/UI_Portrait_Leshy.png"));
    var checks = Fill("Checks", parch, 0.1f, 0.06f, 0.9f, 0.27f);
    var hl = checks.gameObject.AddComponent<UnityEngine.UI.HorizontalLayoutGroup>();
    hl.spacing = 6; hl.childAlignment = TextAnchor.MiddleCenter; hl.childControlWidth = hl.childControlHeight = false; hl.childForceExpandWidth = hl.childForceExpandHeight = false;
    for (int i = 0; i < 3; i++)
    {
        var c = At($"Check_{i}", checks, 0.5f, 0.5f, Vector2.zero, new Vector2(30, 30));
        Img(Fill("Box", c), H("UI_CheckEmpty"));
        var tick = Img(Fill("Tick", c, -0.1f, -0.1f, 1.3f, 1.3f), H("UI_CheckDone"));
        tick.gameObject.SetActive(i < 2);
    }
    var counter = Txt(Fill("Counter", parch, 0.1f, 0.05f, 0.9f, 0.27f), "2/3", 26, ink, TMPro.TextAlignmentOptions.Center);
    counter.gameObject.SetActive(false);
    var step = At("Step", root, 0, 1, new Vector2(-6, -186), new Vector2(470, 54));
    Img(Fill("Back", step), H("UI_SpeechBack", vS), false);
    Txt(Fill("Text", step, 0.04f, 0f, 0.96f, 1f), "Зажечь огни на все стороны луга (2/3)", 23, cream, TMPro.TextAlignmentOptions.Left, true);
    Save(root, "UI_Quest");
}
// 7. Реплики — имя и короткая строка на тёмной подложке, у низа по центру; высота — по тексту
{
    var root = At("UI_Speech", null, 0.5f, 0, new Vector2(0, 150), new Vector2(860, 0));
    Img(root, H("UI_SpeechBack", vS), false);
    var vl = root.gameObject.AddComponent<UnityEngine.UI.VerticalLayoutGroup>();
    vl.padding = new RectOffset(44, 44, 18, 24); vl.spacing = 4; vl.childAlignment = TextAnchor.UpperCenter;
    vl.childControlWidth = vl.childControlHeight = true; vl.childForceExpandWidth = true; vl.childForceExpandHeight = false;
    var fit = root.gameObject.AddComponent<UnityEngine.UI.ContentSizeFitter>(); fit.verticalFit = UnityEngine.UI.ContentSizeFitter.FitMode.PreferredSize;
    Txt(Node("Speaker", root), "Леший", 22, amber, TMPro.TextAlignmentOptions.Center).fontStyle = TMPro.FontStyles.Bold;
    Txt(Node("Line", root), "Тут теперь тихо. Посиди, ведьмочка, погрейся.", 27, cream, TMPro.TextAlignmentOptions.Center, false, true);
    Save(root, "UI_Speech");
}
// 9. Несённое — компактная сумка без содержимого (решение автора: иконки внутри — мусор). Видно только,
// сколько ячеек занято («3/6»), и короткая вспышка «+1 <иконка>» над сумкой при подборе. Полна — туго затянута + плашка.
// Почему так: в лесу важно одно — влезет ли ещё; что именно лежит, смотрят в окне сумки (Tab).
{
    var root = At("UI_BagHud", null, 1, 0, new Vector2(-20, 14), new Vector2(150, 114));
    Glow(root, amber, 0.18f, 0f).name = "Flash";
    Img(Fill("Bag", root), H("UI_Bag"));
    Img(Fill("BagFull", root), H("UI_BagFull")).gameObject.SetActive(false);
    var tag = At("Count", root, 1, 0, new Vector2(-4, 6), new Vector2(74, 38), 1, 0);
    Txt(Fill("Text", tag), "3/6", 27, cream, TMPro.TextAlignmentOptions.Center, true);
    var pick = At("Pickup", root, 0.5f, 1, new Vector2(0, 8), new Vector2(130, 52), 0.5f, 0);
    pick.gameObject.AddComponent<CanvasGroup>().alpha = 0f;
    Img(At("Icon", pick, 1, 0.5f, new Vector2(-6, 0), new Vector2(50, 50), 1, 0.5f), Spr($"{ART}/Resources/UI_Res_Nettle.png"));
    Txt(At("Text", pick, 0, 0.5f, new Vector2(6, 0), new Vector2(70, 50), 0, 0.5f), "+1", 32, cream, TMPro.TextAlignmentOptions.Right, true);
    var full = At("FullLabel", root, 0.5f, 1, new Vector2(0, 6), new Vector2(210, 44), 0.5f, 0);
    Img(Fill("Back", full), H("UI_SpeechBack", vS), false);
    Txt(Fill("Text", full), "Сумка полна", 23, new Color(1f, 0.55f, 0.45f), TMPro.TextAlignmentOptions.Center, true);
    full.gameObject.SetActive(false);
    Save(root, "UI_BagHud");
}

// ================= Окна (В12) =================
// Ячейка: фон, иконка, число, выделение (выбрана/под курсором), подсветка цели переноса
GameObject slotPrefab;
{
    var root = At("UI_Slot", null, 0.5f, 0.5f, Vector2.zero, new Vector2(84, 84));
    Img(Fill("Back", root), Wn("UI_Cell"), false, null, true);
    Img(Fill("Select", root, -0.12f, -0.12f, 1.12f, 1.12f), Wn("UI_CellSelect"), false).gameObject.SetActive(false);
    Img(Fill("Icon", root, 0.1f, 0.1f, 0.9f, 0.9f), Spr($"{ART}/Resources/UI_Res_Wax.png"));
    Txt(At("Count", root, 1, 0, new Vector2(-6, 2), new Vector2(60, 30)), "7", 24, cream, TMPro.TextAlignmentOptions.BottomRight, true);
    slotPrefab = Save(root, "UI_Slot");
}
RectTransform Grid(Transform parent, string name, int cols, int count, Vector2 pos, float cell, float gap, string[] demo, int[] cnt)
{
    int rows = Mathf.CeilToInt(count / (float)cols);
    var g = At(name, parent, 0.5f, 1, pos, new Vector2(cols * cell + (cols - 1) * gap, rows * cell + (rows - 1) * gap), 0.5f, 1);
    var gl = g.gameObject.AddComponent<UnityEngine.UI.GridLayoutGroup>();
    gl.cellSize = new Vector2(cell, cell); gl.spacing = new Vector2(gap, gap);
    gl.constraint = UnityEngine.UI.GridLayoutGroup.Constraint.FixedColumnCount; gl.constraintCount = cols;
    for (int i = 0; i < count; i++)
    {
        var s = (GameObject)UnityEditor.PrefabUtility.InstantiatePrefab(slotPrefab, g);
        s.name = $"Slot_{i}";
        var icon = s.transform.Find("Icon").GetComponent<UnityEngine.UI.Image>();
        var num = s.transform.Find("Count").GetComponent<TMPro.TextMeshProUGUI>();
        string d = i < demo.Length ? demo[i] : null;
        if (d == null) { icon.gameObject.SetActive(false); num.gameObject.SetActive(false); }
        else { icon.sprite = Spr($"{ART}/Resources/{d}.png"); num.text = cnt[i].ToString(); }
    }
    return g;
}
RectTransform Button(Transform parent, string name, string text, Vector2 pos, Vector2 size, float ax = 0.5f, float ay = 0f)
{
    var b = At(name, parent, ax, ay, pos, size);
    var im = Img(b, Wn("UI_Button", btnB), false, null, true);
    var btn = b.gameObject.AddComponent<UnityEngine.UI.Button>(); btn.targetGraphic = im;
    var cb = btn.colors; cb.highlightedColor = new Color(1f, 0.92f, 0.75f); cb.pressedColor = new Color(0.8f, 0.7f, 0.6f); btn.colors = cb;
    Txt(Fill("Text", b, 0.06f, 0.05f, 0.94f, 0.95f), text, 24, cream, TMPro.TextAlignmentOptions.Center, true);
    return b;
}
RectTransform Panel(Transform parent, string name, Sprite bg, string title, Vector2 pos, Vector2 size, float ax)
{
    var p = At(name, parent, ax, 0.5f, pos, size, 0.5f, 0.5f);
    Img(Fill("Back", p), bg, false, null, true);
    Txt(At("Title", p, 0.5f, 1, new Vector2(0, -14), new Vector2(size.x - 80, 52), 0.5f, 1), title, 34, cream, TMPro.TextAlignmentOptions.Center, true);
    Txt(At("Hint", p, 0, 0, new Vector2(34, 22), new Vector2(size.x * 0.5f, 34)), "Воск — 7", 22, cream, TMPro.TextAlignmentOptions.Left, true);
    return p;
}
string[] bagDemo = { "UI_Res_Wax", "UI_Res_Nettle", "UI_Res_Mushroom", "UI_Res_Berry", null, null };
int[] bagCnt = { 7, 4, 2, 3, 0, 0 };
// Окно сумки (Tab): 6 ячеек, «Выбросить», «Сумка полна»
{
    var root = Fill("UI_BagWindow", null);
    Img(Fill("Shade", root), null, false, shade, true);
    var p = Panel(root, "BagPanel", Wn("UI_PanelLeather", leatherB), "Сумка", Vector2.zero, new Vector2(680, 330), 0.5f);
    Grid(p, "Grid", 6, 6, new Vector2(0, -84), 84, 12, bagDemo, bagCnt);
    Button(p, "Discard", "Выбросить", new Vector2(-30, 20), new Vector2(210, 58), 1f, 0f);
    var full = Txt(At("FullLabel", p, 0.5f, 0, new Vector2(0, 26), new Vector2(240, 34), 0.5f, 0), "Сумка полна", 24, new Color(1f, 0.55f, 0.45f), TMPro.TextAlignmentOptions.Center, true);
    full.gameObject.SetActive(false);
    Txt(At("CloseHint", root, 0.5f, 0.5f, new Vector2(0, -196), new Vector2(400, 30), 0.5f, 1), "Tab — закрыть", 20, new Color(cream.r, cream.g, cream.b, 0.75f), TMPro.TextAlignmentOptions.Center, true);
    Save(root, "UI_BagWindow");
}
// Окно сундука: сундук 24 ячейки (6×4) слева, сумка (3×2) справа, «Выложить всё»
{
    var root = Fill("UI_ChestWindow", null);
    Img(Fill("Shade", root), null, false, shade, true);
    string[] chestDemo = { "UI_Res_Wax", "UI_Res_Nettle", "UI_Res_Wood", "UI_Res_Herb", null, null, "UI_Res_Resin", "UI_Res_Birchbark", "UI_Res_Clay" };
    int[] chestCnt = { 18, 9, 12, 5, 0, 0, 3, 2, 6 };
    var c = Panel(root, "ChestPanel", Wn("UI_PanelChest", chestB), "Сундук", new Vector2(-190, 0), new Vector2(690, 560), 0.5f);
    Grid(c, "Grid", 6, 24, new Vector2(0, -84), 84, 12, chestDemo, chestCnt);
    var b = Panel(root, "BagPanel", Wn("UI_PanelLeather", leatherB), "Сумка", new Vector2(390, 40), new Vector2(380, 380), 0.5f);
    Grid(b, "Grid", 3, 6, new Vector2(0, -84), 84, 12, bagDemo, bagCnt);
    b.Find("Hint").gameObject.SetActive(false);
    Button(b, "DepositAll", "Выложить всё", new Vector2(0, 26), new Vector2(240, 58), 0.5f, 0f);
    Txt(At("CloseHint", root, 0.5f, 0.5f, new Vector2(0, -300), new Vector2(500, 30), 0.5f, 1), "Esc — закрыть", 20, new Color(cream.r, cream.g, cream.b, 0.75f), TMPro.TextAlignmentOptions.Center, true);
    Save(root, "UI_ChestWindow");
}

// ================= Конец среза (В15) =================
// Карточка «Конец пробной версии» — в стиле карточки страницы: чистый лист, медальон горит, две кнопки
{
    var root = Fill("UI_EndCard", null);
    Img(Fill("Shade", root), null, false, new Color(0.02f, 0.02f, 0.03f, 0.72f), true);
    var page = At("Page", root, 0.5f, 0.5f, Vector2.zero, new Vector2(782, 1000));
    Img(Fill("Paper", page), Spr($"{ART}/PageCard/UI_PageBlank.png"), false, null, true);
    // Заголовок — по середине лицевой части ленты (≈ 0.78–0.866 высоты листа), выравнивание по середине букв
    var title = Txt(Fill("Title", page, 0.24f, 0.79f, 0.76f, 0.858f), "Конец пробной версии", 38, ink, TMPro.TextAlignmentOptions.Midline);
    title.font = ribbonFont; title.fontSharedMaterial = ribbonFont.material;
    title.enableAutoSizing = true; title.fontSizeMin = 22; title.fontSizeMax = 38;
    Txt(Fill("Body", page, 0.13f, 0.50f, 0.87f, 0.71f), "За оврагом начинается Бор — лес Земляники. Там спят деревья Боровика, и медальон тянет дальше.", 28, ink, TMPro.TextAlignmentOptions.Top, false, true).fontStyle = TMPro.FontStyles.Italic;
    var emb = At("Emblem", page, 0.5f, 0, new Vector2(0, 250), new Vector2(170, 170), 0.5f, 0.5f);
    Glow(emb, amber, 0.6f, 0.9f);
    Img(Fill("Medallion", emb), Spr($"{ART}/Medallion/UI_Medallion_Rjabina.png"));
    Txt(Fill("Thanks", page, 0.13f, 0.37f, 0.87f, 0.43f), "Спасибо, что дошли до порога.", 26, new Color(0.45f, 0.12f, 0.06f), TMPro.TextAlignmentOptions.Center);
    Button(page, "Btn_Home", "Вернуться домой", new Vector2(-150, 64), new Vector2(270, 62), 0.5f, 0f);
    Button(page, "Btn_Menu", "В меню", new Vector2(150, 64), new Vector2(270, 62), 0.5f, 0f);
    Save(root, "UI_EndCard");
}
// Карточка страницы Земли — копия UI_PageCard_Fire: чистый лист + эмблема Земли (компонент PageCard3D и ссылки — как у Огня)
{
    string firePath = $"{PF}/UI_PageCard_Fire.prefab", earthPath = $"{PF}/UI_PageCard_Earth.prefab";
    if (UnityEditor.AssetDatabase.LoadAssetAtPath<Sprite>($"{ART}/PageCard/UI_PageBlank.png") == null) { log.Add("UI_PageCard_Earth — пропущен: нет UI_PageBlank"); goto earthDone; }
    var root = UnityEditor.PrefabUtility.LoadPrefabContents(firePath);
    var page = root.transform.Find("Page");
    page.GetComponent<UnityEngine.UI.Image>().sprite = Spr($"{ART}/PageCard/UI_PageBlank.png");
    var old = page.Find("Emblem"); if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
    var emb = At("Emblem", page, 0.5f, 0, new Vector2(0, 160), new Vector2(150, 150), 0.5f, 0.5f);
    Glow(emb, new Color(1f, 0.42f, 0.62f), 0.5f, 0.8f);
    Img(Fill("Icon", emb), H("UI_Gift_Earth"));
    var gift = page.Find("Gift"); if (gift != null) gift.GetComponent<TMPro.TMP_Text>().text = "Дар: Земля";
    var t = page.Find("Title"); if (t != null) t.GetComponent<TMPro.TMP_Text>().text = "Земляника. Шестой год тумана";
    root.name = "UI_PageCard_Earth";
    UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, earthPath);
    UnityEditor.PrefabUtility.UnloadPrefabContents(root);
    log.Add("UI_PageCard_Earth");
}
earthDone:;
// Медальон: слой Burn — горит сильнее, чем у оврага (К28); альфа CanvasGroup от кода
{
    string path = $"{PF}/UI_Medallion.prefab";
    var root = UnityEditor.PrefabUtility.LoadPrefabContents(path);
    var old = root.transform.Find("Burn"); if (old != null) UnityEngine.Object.DestroyImmediate(old.gameObject);
    var burn = Fill("Burn", root.transform, -0.7f, -0.7f, 1.7f, 1.7f);
    Group(burn, 0f);
    Img(Fill("Halo", burn), Spr($"{ART}/UI_SoftGlow.png"), false, new Color(1f, 0.62f, 0.25f, 1f));
    Img(Fill("Halo2", burn, 0.15f, 0.15f, 0.85f, 0.85f), Spr($"{ART}/UI_SoftGlow.png"), false, new Color(1f, 0.7f, 0.3f, 1f));
    Img(Fill("Core", burn, 0.28f, 0.28f, 0.72f, 0.72f), Spr($"{ART}/UI_SoftGlow.png"), false, new Color(1f, 0.92f, 0.65f, 1f));
    burn.SetAsFirstSibling();   // под медальоном: светится вокруг, не заливает рисунок
    UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, path);
    UnityEditor.PrefabUtility.UnloadPrefabContents(root);
    log.Add("UI_Medallion (+Burn)");
}

UnityEditor.SceneManagement.EditorSceneManager.ClosePreviewScene(scene);
UnityEditor.AssetDatabase.SaveAssets();
Debug.Log("[UI блок 3] собрано: " + string.Join(", ", log));
return string.Join(", ", log);
