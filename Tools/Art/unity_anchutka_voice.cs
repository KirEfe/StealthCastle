// Звуки Анчуток: FX_AnchutkaVoice — голос стаи, когда заметила (В7); FX_AnchutkaWindup — замах одной Анчутки
// перед броском (§9). Клипы собирает Tools/Art/anchutka_sfx.py. Оба — 3D-звук, удаляют себя после клипа.
// Почему такие настройки: слушатель — на камере (15 м от героини), стая замечает за 10 м → до неё 15–25 м.
// До 15 м громкость полная, дальше мягко тише; spatialBlend 0,85 — слышно, с какой стороны, но не теряется,
// когда стая за краем экрана. Туман звук не глушит (02 §9). Клип — выбранный автором вариант (Assets/Art/Audio/Anchutka).
// Запуск: unity command script eval_file --file Tools/Art/unity_anchutka_voice.cs
if (UnityEditor.EditorApplication.isPlaying) return "Play mode: refresh/FindAssets ломают редактор — выйдите из Play";
var clipPath = "Assets/Art/Audio/Anchutka/anchutka_voice_v3.wav";   // выбор автора 2026-12-03
var windupPath = "Assets/Art/Audio/Anchutka/anchutka_windup_v1.wav";
UnityEditor.AssetDatabase.Refresh();
foreach (var g in UnityEditor.AssetDatabase.FindAssets("t:AudioClip", new[]{"Assets/Art/Audio/Anchutka"}))
{
    var p = UnityEditor.AssetDatabase.GUIDToAssetPath(g);
    var imp = (UnityEditor.AudioImporter)UnityEditor.AssetImporter.GetAtPath(p);
    var s = imp.defaultSampleSettings;
    s.loadType = UnityEngine.AudioClipLoadType.DecompressOnLoad; s.compressionFormat = UnityEngine.AudioCompressionFormat.Vorbis; s.quality = 0.7f;
    imp.defaultSampleSettings = s; imp.forceToMono = true; imp.SaveAndReimport();
}
var clip = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.AudioClip>(clipPath);
var root = new UnityEngine.GameObject("FX_AnchutkaVoice");
var a = root.AddComponent<UnityEngine.AudioSource>();
a.clip = clip; a.playOnAwake = true; a.loop = false; a.volume = 0.9f;
a.spatialBlend = 0.85f; a.rolloffMode = UnityEngine.AudioRolloffMode.Logarithmic; a.minDistance = 15f; a.maxDistance = 60f;
a.dopplerLevel = 0f; a.spread = 60f; a.priority = 64;
root.AddComponent<StealthCastle.Isometric3D.World.FxAutoDestroy3D>().lifetime = clip.length + 0.1f;
var path = "Assets/Prefabs/Isometric3D/FX/FX_AnchutkaVoice.prefab";
// Поверх старого: GUID префаба сохраняется
UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, path);
UnityEngine.Object.DestroyImmediate(root);

// Замах: Анчутка в кадре, близко — тот же 3D-звук, чуть тише голоса стаи, приоритет ниже (их может быть несколько)
var wclip = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.AudioClip>(windupPath);
var wroot = new UnityEngine.GameObject("FX_AnchutkaWindup");
var wa = wroot.AddComponent<UnityEngine.AudioSource>();
wa.clip = wclip; wa.playOnAwake = true; wa.loop = false; wa.volume = 0.8f;
wa.spatialBlend = 0.85f; wa.rolloffMode = UnityEngine.AudioRolloffMode.Logarithmic; wa.minDistance = 15f; wa.maxDistance = 50f;
wa.dopplerLevel = 0f; wa.spread = 30f; wa.priority = 96;
wroot.AddComponent<StealthCastle.Isometric3D.World.FxAutoDestroy3D>().lifetime = wclip.length + 0.1f;
UnityEditor.PrefabUtility.SaveAsPrefabAsset(wroot, "Assets/Prefabs/Isometric3D/FX/FX_AnchutkaWindup.prefab");
UnityEngine.Object.DestroyImmediate(wroot);
UnityEditor.AssetDatabase.SaveAssets();
return "FX_AnchutkaVoice: " + clip.name + " " + clip.length.ToString("F2") + " s; FX_AnchutkaWindup: " + wclip.name + " " + wclip.length.ToString("F2") + " s";
