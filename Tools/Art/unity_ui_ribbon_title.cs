// Заголовок на ленте карточек (UI_EndCard, UI_PageCard_Fire, UI_PageCard_Earth): шрифт Lora SemiBold (OFL, Assets/Art/UI/Fonts)
// и рамка заголовка по середине ленты. Лента на UI_PageBlank и UI_PageCard_Fire одинакова: лицевая часть ≈ 0.78–0.866 высоты листа.
// Делает TMP-ассет шрифта, если его нет, и правит Page/Title в трёх префабах. unity_ui_block3.cs берёт тот же шрифт и рамку для UI_EndCard.
// Запуск в открытом редакторе (не в Play): unity command script eval_file --file Tools/Art/unity_ui_ribbon_title.cs

if (UnityEditor.EditorApplication.isPlaying) { Debug.LogError("[Лента] редактор в Play — не правлю"); return "Play"; }
UnityEditor.AssetDatabase.Refresh();
const string DIR = "Assets/Art/UI/Fonts";
const string PF = "Assets/Prefabs/Isometric3D/UI";
string faPath = $"{DIR}/Lora-SemiBold SDF.asset";
var log = new System.Collections.Generic.List<string>();

var fa = UnityEditor.AssetDatabase.LoadAssetAtPath<TMPro.TMP_FontAsset>(faPath);
if (fa == null)
{
    var ttf = UnityEditor.AssetDatabase.LoadAssetAtPath<Font>($"{DIR}/Lora-SemiBold.ttf");
    if (ttf == null) { Debug.LogError("[Лента] нет " + DIR + "/Lora-SemiBold.ttf"); return "нет шрифта"; }
    fa = TMPro.TMP_FontAsset.CreateFontAsset(ttf, 90, 9, UnityEngine.TextCore.LowLevel.GlyphRenderMode.SDFAA, 1024, 1024, TMPro.AtlasPopulationMode.Dynamic, true);
    fa.name = "Lora-SemiBold SDF";
    UnityEditor.AssetDatabase.CreateAsset(fa, faPath);
    fa.atlasTextures[0].name = fa.name + " Atlas";
    UnityEditor.AssetDatabase.AddObjectToAsset(fa.atlasTextures[0], fa);
    fa.material.name = fa.name + " Material";
    UnityEditor.AssetDatabase.AddObjectToAsset(fa.material, fa);
    fa.fallbackFontAssetTable = new System.Collections.Generic.List<TMPro.TMP_FontAsset> { TMPro.TMP_Settings.defaultFontAsset };
    string cyr = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯабвгдеёжзийклмнопрстуфхцчшщъыьэюя";
    string lat = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 .,:;!?—–-«»\"'()…";
    fa.TryAddCharacters(cyr + lat, out string missing);
    if (!string.IsNullOrEmpty(missing)) log.Add("нет глифов: " + missing);
    UnityEditor.EditorUtility.SetDirty(fa);
    UnityEditor.AssetDatabase.SaveAssets();
    log.Add("создан " + faPath);
}

foreach (var name in new[] { "UI_EndCard", "UI_PageCard_Fire", "UI_PageCard_Earth" })
{
    string path = $"{PF}/{name}.prefab";
    if (UnityEditor.AssetDatabase.LoadAssetAtPath<GameObject>(path) == null) { log.Add(name + " — нет префаба"); continue; }
    var root = UnityEditor.PrefabUtility.LoadPrefabContents(path);
    var tr = root.transform.Find("Page/Title");
    var t = tr != null ? tr.GetComponent<TMPro.TMP_Text>() : null;
    if (t == null) { log.Add(name + " — нет Page/Title"); UnityEditor.PrefabUtility.UnloadPrefabContents(root); continue; }
    var rt = (RectTransform)tr;
    rt.anchorMin = new Vector2(0.24f, 0.79f); rt.anchorMax = new Vector2(0.76f, 0.858f);
    rt.offsetMin = rt.offsetMax = Vector2.zero;
    t.font = fa; t.fontSharedMaterial = fa.material;
    t.fontStyle = TMPro.FontStyles.Normal;
    t.alignment = TMPro.TextAlignmentOptions.Midline; // по середине самих букв, а не строки — иначе хвосты «р», «ц» тянут вверх
    t.enableAutoSizing = true; t.fontSizeMin = 22; t.fontSizeMax = 38;
    t.textWrappingMode = TMPro.TextWrappingModes.NoWrap;
    UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, path);
    UnityEditor.PrefabUtility.UnloadPrefabContents(root);
    log.Add(name + " — заголовок на ленте");
}
UnityEditor.AssetDatabase.SaveAssets();
Debug.Log("[Лента] " + string.Join("; ", log));
return string.Join("\n", log);
