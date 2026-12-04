// Живой Леший (решение автора 2026-12-04): клипы «дела» для пауз в блуждании по поляне.
// Запуск вне Play: unity command script eval_file --file Tools/Art/unity_leshy_chores.cs
// Клипы UAL одноразовые (loop выкл.) — копируются зацикленными в Assets/Art/Characters/Leshy/Chores/Leshy_Chore_<i>.anim,
// чтобы пауза любой длины (число в профиле, код) не застывала в последнем кадре. Библиотека UAL не меняется.
// В Leshy.controller — состояния Chore_<i> с переходом из Any State по State == ChoreBase + i. Повторный запуск обновляет.
// Выбор автора (2026-12-04): все шесть — меньше всего растяжек шкуры; глубокие наклоны (Farm_Harvest, Fixing_Kneeling) отклонены.
if (UnityEditor.EditorApplication.isPlaying || UnityEditor.EditorApplication.isCompiling) return "editor busy (Play/compile) — ждать";
const string ctrlPath = "Assets/Art/Characters/Leshy.controller";
const string dir = "Assets/Art/Characters/Leshy/Chores";
const int ChoreBase = 10;   // State для дела i = 10 + i (0–6 заняты CharacterAnimDriver3D)
var chores = new[]
{
    ("Farm_PlantSeed", "присел к земле"),
    ("Chest_Open", "присел на колено, тянется вперёд"),
    ("Consume", "пробует ягоду"),
    ("Farm_Watering", "кропит мох"),
    ("Spell_Simple_Idle_Loop", "ворожит над поляной"),
    ("Sitting_Idle_Loop", "сидит, отдыхает"),
};
var log = new System.Text.StringBuilder();
if (!UnityEditor.AssetDatabase.IsValidFolder(dir)) UnityEditor.AssetDatabase.CreateFolder("Assets/Art/Characters/Leshy", "Chores");
var lib = new System.Collections.Generic.Dictionary<string, AnimationClip>();
foreach (var f in new[] { "UAL1_Standard", "UAL2_Standard" })
    foreach (var a in UnityEditor.AssetDatabase.LoadAllAssetsAtPath($"Assets/ThirdParty/Quaternius/UniversalAnimationLibrary/{f}.fbx"))
        if (a is AnimationClip c && !c.name.StartsWith("__preview__")) lib[c.name] = c;
var ctrl = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>(ctrlPath);
var sm = ctrl.layers[0].stateMachine;
for (int i = 0; i < chores.Length; i++)
{
    var (src, what) = chores[i];
    if (!lib.TryGetValue(src, out var clip)) { log.Append($"NO CLIP {src}\n"); continue; }
    string path = $"{dir}/Leshy_Chore_{i}.anim";
    var copy = UnityEngine.Object.Instantiate(clip);
    copy.name = $"Leshy_Chore_{i}";
    var st = UnityEditor.AnimationUtility.GetAnimationClipSettings(copy);
    st.loopTime = true; st.loopBlend = false;
    UnityEditor.AnimationUtility.SetAnimationClipSettings(copy, st);
    var old = UnityEditor.AssetDatabase.LoadAssetAtPath<AnimationClip>(path);
    if (old != null) { UnityEditor.EditorUtility.CopySerialized(copy, old); UnityEngine.Object.DestroyImmediate(copy); copy = old; }
    else UnityEditor.AssetDatabase.CreateAsset(copy, path);
    string stateName = $"Chore_{i}";
    UnityEditor.Animations.AnimatorState state = null;
    foreach (var cs in sm.states) if (cs.state.name == stateName) state = cs.state;
    if (state == null) state = sm.AddState(stateName, new Vector3(560f, 40f + 65f * i, 0f));
    state.motion = copy;
    bool hasTr = false;
    foreach (var t in sm.anyStateTransitions)
        if (t.destinationState == state) hasTr = true;
    if (!hasTr)
    {
        var t = sm.AddAnyStateTransition(state);
        t.AddCondition(UnityEditor.Animations.AnimatorConditionMode.Equals, ChoreBase + i, "State");
        t.duration = 0.3f; t.hasExitTime = false; t.canTransitionToSelf = false;
    }
    log.Append($"{stateName} (State {ChoreBase + i}) = {src} — {what}, {copy.length:0.0} с\n");
}
UnityEditor.EditorUtility.SetDirty(ctrl);
UnityEditor.AssetDatabase.SaveAssets();
return log.ToString();
