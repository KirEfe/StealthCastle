using System.Collections.Generic;
using StealthCastle.Isometric3D.Player;
using UnityEditor;
using UnityEditor.Animations;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Манекены Quaternius вместо капсул (V1): героиня — женский манекен, стражи — мужской.
    /// Импорт FBX в Humanoid, зацикленные клипы, два контроллера с состояниями по целому State,
    /// модели-префабы и замена капсул в PlayerModel.prefab и Guard.prefab (капсулы скрываются, не удаляются).
    /// Можно перезапускать — например, после «Rebuild Starter Pieces».
    /// </summary>
    public static class CharacterModels3D
    {
        private const string UalFolder = "Assets/ThirdParty/Quaternius/UniversalAnimationLibrary";
        private const string Ual1 = UalFolder + "/UAL1_Standard.fbx";
        private const string Ual2 = UalFolder + "/UAL2_Standard.fbx";
        private const string FemaleFbx = UalFolder + "/Mannequin_F.fbx";
        // Ведьма из Blender (Tools/Blender/heroine_kit.py): тот же скелет UAL, свои цвета; есть файл — героиня она
        private const string WitchFbx = "Assets/Art/Characters/Heroine/Heroine_Witch.fbx";
        private const float WitchHeadTopOverHeadBone = 1.868f / 1.569f; // Макушка / начало кости Head в Blender
        // Героиня из Tripo, вычищенная Tools/Blender/clean_generated_character.py — для сравнения конвейеров, игроку не ставится
        private const string TripoFbx = "Assets/Art/Characters/Heroine/Tripo/Heroine_Tripo.fbx";
        private const string TripoTexture = "Assets/Art/Characters/Heroine/Tripo/Heroine_Tripo_BaseColor.png";
        private const string TripoMaterial = "Assets/Art/Characters/Heroine/Tripo/Heroine_Tripo.mat";
        public const string TripoPrefabPath = "Assets/Prefabs/Isometric3D/Characters/HeroineTripoModel.prefab";
        private const float TripoHeadTopOverHeadBone = 1.8f / 1.626f; // Из отчёта чистильщика: макушка / кость Head
        // Героиня из Hunyuan3D, тот же чистильщик + кости плаща (cape_*), качает ClothSpring3D
        private const string HunyuanFbx = "Assets/Art/Characters/Heroine/Hunyuan/Heroine_Hunyuan.fbx";
        private const string HunyuanTexture = "Assets/Art/Characters/Heroine/Hunyuan/Heroine_Hunyuan_BaseColor.png";
        private const string HunyuanMaterial = "Assets/Art/Characters/Heroine/Hunyuan/Heroine_Hunyuan.mat";
        // Плащ, построенный чистильщиком заново, — второй материал модели (своя рисованная текстура)
        private const string HunyuanCapeTexture = "Assets/Art/Characters/Heroine/Hunyuan/Heroine_Hunyuan_Cape.png";
        private const string HunyuanCapeMaterial = "Assets/Art/Characters/Heroine/Hunyuan/Heroine_Hunyuan_Cape.mat";
        public const string HunyuanPrefabPath = "Assets/Prefabs/Isometric3D/Characters/HeroineHunyuanModel.prefab";
        private const float HunyuanHeadTopOverHeadBone = 1.8f / 1.6239f;
        // Та же ведьма, собранная на теле манекена UAL (чистильщик с «body»): веса с манекена, голова и сумка — жёстко
        private const string HunyuanBodyFbx = "Assets/Art/Characters/Heroine/HunyuanBody/Heroine_HunyuanBody.fbx";
        private const string HunyuanBodyTexture = "Assets/Art/Characters/Heroine/HunyuanBody/Heroine_HunyuanBody_BaseColor.png";
        private const string HunyuanBodyMaterial = "Assets/Art/Characters/Heroine/HunyuanBody/Heroine_HunyuanBody.mat";
        private const string HunyuanBodyCapeTexture = "Assets/Art/Characters/Heroine/HunyuanBody/Heroine_HunyuanBody_Cape.png";
        private const string HunyuanBodyCapeMaterial = "Assets/Art/Characters/Heroine/HunyuanBody/Heroine_HunyuanBody_Cape.mat";
        private const string HunyuanBodySkirtTexture = "Assets/Art/Characters/Heroine/HunyuanBody/Heroine_HunyuanBody_Skirt.png";
        private const string HunyuanBodySkirtMaterial = "Assets/Art/Characters/Heroine/HunyuanBody/Heroine_HunyuanBody_Skirt.mat";
        public const string HunyuanBodyPrefabPath = "Assets/Prefabs/Isometric3D/Characters/HeroineHunyuanBodyModel.prefab";
        private const string ClothProfilePath = "Assets/Prefabs/Isometric3D/Resources/ClothSpringProfile3D.asset";
        private const string SkirtProfilePath = "Assets/Prefabs/Isometric3D/Resources/ClothSpringProfile3D_Skirt.asset";
        private const string CapeletProfilePath = "Assets/Prefabs/Isometric3D/Resources/ClothSpringProfile3D_Capelet.asset";
        // Дух леса (Tools/Blender/spirit_kit.py): скелет манекена, рост 2,4 м — угроза читается силуэтом; на ночных монстрах мира
        private const string SpiritFbx = "Assets/Art/Characters/Spirit/Spirit_Forest.fbx";
        private const float MannequinHeadTopOverHeadBone = 1.808f / 1.569f;
        private const float SpiritHeight = 2.4f;
        // Дух бредёт: патруль и проверка ×0,55 от профиля (2 м/с → 1,1); погоня — как у стража
        private const float SpiritPatrolSpeedScale = 0.55f;
        public const string SpiritPrefabPath = "Assets/Prefabs/Isometric3D/Characters/SpiritModel.prefab";
        private const string OutFolder = "Assets/Art/Characters";
        private const string PrefabFolder = "Assets/Prefabs/Isometric3D/Characters";
        private const string PlayerModelPath = "Assets/Prefabs/Isometric3D/PlayerModel.prefab";
        private const string GuardPath = "Assets/Prefabs/Isometric3D/Kit/Guard.prefab";
        private const float TargetHeight = 1.8f; // Рост капсулы игрока и стража
        private const float BodyHalf = 0.9f;     // Центр капсулы над полом

        [MenuItem("StealthCastle/3D/Characters/Apply Mannequins")]
        public static void ApplyFromMenu() => Debug.Log("[CharacterModels3D] " + Apply());

        [MenuItem("StealthCastle/3D/Characters/Use Capsules")]
        public static void UseCapsulesFromMenu() => Debug.Log("[CharacterModels3D] " + SetMannequins(false));

        [MenuItem("StealthCastle/3D/Characters/Use Mannequins")]
        public static void UseMannequinsFromMenu() => Debug.Log("[CharacterModels3D] " + SetMannequins(true));

        /// <summary>
        /// Переключить игру между капсулами и манекенами, ничего не удаляя: модель выключается, капсулы включаются
        /// (и наоборот). Визуал подбирается отдельно, в тестовой сцене
        /// </summary>
        public static string SetMannequins(bool on)
        {
            var log = new List<string>();
            foreach (var (path, anchorName, modelName) in new[]
                     { (PlayerModelPath, (string)null, "HeroineModel"), (GuardPath, "Visual", "GuardModel") })
            {
                using (var scope = new PrefabUtility.EditPrefabContentsScope(path))
                {
                    var root = scope.prefabContentsRoot;
                    var anchor = anchorName == null ? root.transform : FindDeep(root.transform, anchorName);
                    var model = anchor != null ? anchor.Find(modelName) : null;
                    if (model == null) { log.Add($"{System.IO.Path.GetFileName(path)}: no {modelName}"); continue; }
                    model.gameObject.SetActive(on);
                    foreach (var r in anchor.GetComponentsInChildren<MeshRenderer>(true))
                        if (!r.transform.IsChildOf(model)) r.enabled = !on;
                    log.Add($"{System.IO.Path.GetFileName(path)}: {(on ? "mannequin" : "capsule")}");
                }
            }
            return string.Join("; ", log);
        }

        public static string Apply()
        {
            var log = new List<string>();
            PieceAuthoring3D.EnsureFolder(OutFolder);
            PieceAuthoring3D.EnsureFolder(PrefabFolder);

            bool witch = AssetDatabase.LoadAssetAtPath<GameObject>(WitchFbx) != null;
            foreach (var path in new[] { Ual1, Ual2, FemaleFbx }) ConfigureImporter(path);
            if (witch) ConfigureImporter(WitchFbx);
            bool spirit = AssetDatabase.LoadAssetAtPath<GameObject>(SpiritFbx) != null;
            if (spirit) ConfigureImporter(SpiritFbx);

            var clips = new Dictionary<string, AnimationClip>();
            foreach (var path in new[] { Ual1, Ual2 })
                foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(path))
                    if (asset is AnimationClip clip && !clip.name.StartsWith("__preview")) clips[clip.name] = clip;
            log.Add($"clips {clips.Count}");

            var heroineController = BuildController($"{OutFolder}/Heroine.controller", clips, new Dictionary<int, string>
            {
                [CharacterAnimDriver3D.Idle] = "Idle_Loop",
                [CharacterAnimDriver3D.Sneak] = "Crouch_Fwd_Loop",  // Медленный шаг — крадётся
                [CharacterAnimDriver3D.CrouchIdle] = "Crouch_Idle_Loop", // Держит «крадучись» и стоит — на корточках
                [CharacterAnimDriver3D.Walk] = "Walk_Loop",        // Шаг 2,5 м/с: смесь ходьба ↔ бег по скорости (ниже)
                [CharacterAnimDriver3D.Run] = "Jog_Fwd_Loop",      // Бег 4,5 м/с: «Jog» ×0,94
            });
            HeroineWalkBlend(heroineController, clips);
            var guardController = BuildController($"{OutFolder}/Guard.controller", clips, new Dictionary<int, string>
            {
                [CharacterAnimDriver3D.Idle] = "Idle_Loop",
                [CharacterAnimDriver3D.PatrolWalk] = "Walk_Formal_Loop", // Чинный шаг по маршруту
                [CharacterAnimDriver3D.Walk] = "Walk_Loop",              // Идёт проверить
                [CharacterAnimDriver3D.Run] = "Jog_Fwd_Loop",            // Погоня 4 м/с: «Jog» ×0,84
                [CharacterAnimDriver3D.Search] = "Idle_No_Loop",         // Осматривается, качает головой
            });

            var heroineMat = Material($"{OutFolder}/Heroine.mat", new Color(0.36f, 0.3f, 0.62f)); // Фиолетовый — ведьма
            var guardMat = Material($"{OutFolder}/Guard.mat", new Color(0.62f, 0.2f, 0.18f));     // Красный, как капсулы стражей

            // Родные скорости клипов на модели 1,8 м — скорость опорной стопы назад (LocomotionLab3D, 2026-11-20,
            // сверено автопилотом): Zombie_Walk 0,45; Crouch_Fwd 0,52; Walk 0,79; Walk_Formal 0,82; Sprint 2,0; Jog_Fwd 4,8
            // Шаг — смесь по скорости; на 2,5 м/с стопа смеси отстаёт на 13 % (SlipTest) — «родная» 2,2: темп ×1,13
            var heroineSpeeds = HeroineSpeeds();
            var guardSpeeds = Speeds((CharacterAnimDriver3D.PatrolWalk, 0.82f), (CharacterAnimDriver3D.Walk, 0.79f), (CharacterAnimDriver3D.Run, 4.8f));
            var heroine = BuildModel($"{PrefabFolder}/HeroineModel.prefab", witch ? WitchFbx : FemaleFbx, heroineController,
                witch ? null : heroineMat,
                CharacterAnimDriver3D.Kind.Heroine, heroineSpeeds, LayerMask.NameToLayer("Player"), log, TargetHeight);
            var guard = BuildModel($"{PrefabFolder}/GuardModel.prefab", Ual1, guardController, guardMat,
                CharacterAnimDriver3D.Kind.Guard, guardSpeeds, LayerMask.NameToLayer("Enemy"), log, TargetHeight);
            if (spirit)
            {
                var spiritController = BuildController($"{OutFolder}/Spirit.controller", clips, new Dictionary<int, string>
                {
                    [CharacterAnimDriver3D.Idle] = "Zombie_Idle_Loop",      // Покачивается, как коряга на ветру
                    [CharacterAnimDriver3D.PatrolWalk] = "Zombie_Walk_Fwd_Loop", // Бредёт, раскачиваясь, — коряга, а не часовой
                    [CharacterAnimDriver3D.Walk] = "Zombie_Walk_Fwd_Loop",       // Проверить идёт так же
                    [CharacterAnimDriver3D.Run] = "Jog_Fwd_Loop",            // Погоня
                    [CharacterAnimDriver3D.Search] = "Idle_No_Loop",
                });
                // Родные скорости меряны на моделях 1,8 м: у духа 2,4 м шаг длиннее во столько же раз
                // Zombie_Walk: 0,56 (уточнено «беговой дорожкой» с точным движением: прежние 0,45 давали −25 %)
                var spiritSpeeds = Speeds((CharacterAnimDriver3D.PatrolWalk, 0.56f), (CharacterAnimDriver3D.Walk, 0.56f), (CharacterAnimDriver3D.Run, 4.8f));
                for (int i = 0; i < spiritSpeeds.Length; i++) spiritSpeeds[i] *= SpiritHeight / TargetHeight;
                var spiritPrefab = BuildModel(SpiritPrefabPath, SpiritFbx, spiritController, null, CharacterAnimDriver3D.Kind.Guard, spiritSpeeds,
                    LayerMask.NameToLayer("Enemy"), log, SpiritHeight);
                GlowingEyes(spiritPrefab);
            }

            log.Add(Attach(PlayerModelPath, null, heroine));
            log.Add(Attach(GuardPath, "Visual", guard));
            AssetDatabase.SaveAssets();
            return string.Join("; ", log);
        }

        private static float[] HeroineSpeeds() =>
            Speeds((CharacterAnimDriver3D.Sneak, 0.52f), (CharacterAnimDriver3D.Walk, 2.2f), (CharacterAnimDriver3D.Run, 4.8f));

        [MenuItem("StealthCastle/3D/Characters/Build Tripo Heroine (comparison)")]
        public static void BuildTripoFromMenu() => Debug.Log("[CharacterModels3D] " + BuildTripoHeroine());

        /// <summary>
        /// Префаб героини из Tripo на том же контроллере и скоростях, что и основная. Материал — отдельный ассет
        /// (создаётся один раз, дальше его можно крутить в инспекторе — пересборка правки не затирает)
        /// </summary>
        public static string BuildTripoHeroine() => BuildGeneratedHeroine(TripoFbx, TripoTexture, TripoMaterial, TripoPrefabPath);

        [MenuItem("StealthCastle/3D/Characters/Build Hunyuan Heroine (comparison)")]
        public static void BuildHunyuanFromMenu() => Debug.Log("[CharacterModels3D] " + BuildHunyuanHeroine());

        [MenuItem("StealthCastle/3D/Characters/Build Hunyuan Heroine on Mannequin (comparison)")]
        public static void BuildHunyuanBodyFromMenu() => Debug.Log("[CharacterModels3D] " + BuildHunyuanBodyHeroine());

        public static string BuildHunyuanBodyHeroine() =>
            BuildGeneratedHeroine(HunyuanBodyFbx, HunyuanBodyTexture, HunyuanBodyMaterial, HunyuanBodyPrefabPath,
                (HunyuanBodyCapeTexture, HunyuanBodyCapeMaterial, true), (HunyuanBodySkirtTexture, HunyuanBodySkirtMaterial, true));

        public static string BuildHunyuanHeroine() =>
            BuildGeneratedHeroine(HunyuanFbx, HunyuanTexture, HunyuanMaterial, HunyuanPrefabPath, (HunyuanCapeTexture, HunyuanCapeMaterial, true));

        private static Material LitOnce(string path, string texture, bool twoSided = false)
        {
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (mat != null) return mat; // Уже есть — правки автора не трогаем
            mat = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            if (twoSided) { mat.SetFloat("_Cull", 0f); mat.doubleSidedGI = true; } // Ткань в один слой: видна и изнанка
            mat.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>(texture));
            mat.SetColor("_BaseColor", Color.white);
            mat.SetFloat("_Smoothness", 0.1f); // Гуашь — матовая
            AssetDatabase.CreateAsset(mat, path);
            return mat;
        }

        /// <summary>Профиль пружины юбки: создаётся один раз со стартовыми значениями, дальше — правки автора</summary>
        /// <summary>Профиль пружины юбки: создаётся один раз со стартовыми значениями, дальше — правки автора</summary>
        private static ClothSpringProfile3D SkirtProfile() => ProfileOnce(SkirtProfilePath, p =>
        {
            p.bonePrefix = "skirt_";
            // Подобрано на стенде ClothSpringLab3D: юбку ведут бёдра (колено вперёд — перед юбки за ним, нижние кости
            // свисают с колена), пружина — для покачивания, ноги отталкивают от расстояния покоя
            p.stiffness = 0.25f; p.rootStiffnessMultiplier = 1.5f; p.damping = 0.25f; p.gravity = 2f;
            p.inertia = 0.15f; p.maxAngle = 80f;
            p.followBones = "thigh_l,thigh_r"; p.followStrength = 1f; p.followSpread = 1f; p.followOnlyTowardChain = true;
            p.childHangDown = 0.6f;
            p.clothThickness = 0.03f; p.hipsRadius = 0f; p.thighRadius = 0.3f; p.shinRadius = 0.25f; p.armRadius = 0f;
        });

        /// <summary>Профиль пелерины: её боковые цепочки частично идут за плечами, руки её отталкивают</summary>
        private static ClothSpringProfile3D CapeletProfile() => ProfileOnce(CapeletProfilePath, p =>
        {
            p.bonePrefix = "capelet_";
            p.stiffness = 0.3f; p.rootStiffnessMultiplier = 1.5f; p.damping = 0.3f; p.gravity = 2f;
            p.inertia = 0.2f; p.maxAngle = 50f;
            p.followBones = "upperarm_l,upperarm_r"; p.followStrength = 0.6f; p.followSpread = 0f; p.followOnlyTowardChain = false;
            p.childHangDown = 0.3f;
            p.clothThickness = 0.02f; p.hipsRadius = 0f; p.thighRadius = 0f; p.shinRadius = 0f; p.armRadius = 0.07f;
        });

        private static ClothSpringProfile3D ProfileOnce(string path, System.Action<ClothSpringProfile3D> init)
        {
            var p = AssetDatabase.LoadAssetAtPath<ClothSpringProfile3D>(path);
            if (p != null) return p;
            p = ScriptableObject.CreateInstance<ClothSpringProfile3D>();
            init(p);
            AssetDatabase.CreateAsset(p, path);
            return p;
        }

        /// <param name="extraSlots">Материалы 2-го, 3-го… слота FBX (плащ, юбка, построенные чистильщиком): текстура и ассет</param>
        private static string BuildGeneratedHeroine(string fbx, string texture, string materialPath, string prefabPath,
            params (string texture, string material, bool twoSided)[] extraSlots)
        {
            if (AssetDatabase.LoadAssetAtPath<GameObject>(fbx) == null) return "no " + fbx;
            var controller = AssetDatabase.LoadAssetAtPath<AnimatorController>($"{OutFolder}/Heroine.controller");
            if (controller == null) return "no Heroine.controller — сначала Apply Mannequins";
            ConfigureImporter(fbx);
            var mat = LitOnce(materialPath, texture, true); // Обе стороны: у сетки Hunyuan3D есть складки — иначе в них дырки
            var log = new List<string>();
            BuildModel(prefabPath, fbx, controller, mat, CharacterAnimDriver3D.Kind.Heroine, HeroineSpeeds(),
                LayerMask.NameToLayer("Player"), log, TargetHeight);
            // Плащ — общий профиль (Default), юбка и пелерина — свои; профили создаются один раз
            ProfileOnce(ClothProfilePath, p => p.hangDown = 0.7f); // Плащ на корточках свисает, а не торчит
            using (var scope = new PrefabUtility.EditPrefabContentsScope(prefabPath))
            {
                var root = scope.prefabContentsRoot;
                foreach (var profile in new[] { (ClothSpringProfile3D)null, SkirtProfile(), CapeletProfile() })
                {
                    string prefix = (profile != null ? profile : ClothSpringProfile3D.Default).bonePrefix;
                    if (FindDeep(root.transform, prefix + "0_0") == null) continue;
                    var spring = root.AddComponent<ClothSpring3D>();
                    if (profile != null)
                    {
                        var so = new SerializedObject(spring);
                        so.FindProperty("profileOverride").objectReferenceValue = profile;
                        so.ApplyModifiedPropertiesWithoutUndo();
                    }
                    log.Add(prefix + " spring");
                }
                foreach (var r in root.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    var shared = r.sharedMaterials;
                    for (int i = 0; i < extraSlots.Length && i + 1 < shared.Length; i++)
                        shared[i + 1] = LitOnce(extraSlots[i].material, extraSlots[i].texture, extraSlots[i].twoSided);
                    r.sharedMaterials = shared;
                    log.Add($"materials {shared.Length}");
                }
            }
            AssetDatabase.SaveAssets();
            return string.Join("; ", log);
        }

        /// <summary>Humanoid с аватаром из своей модели; клипы с «_Loop» зациклены, корень запечён — анимации на месте</summary>
        /// <summary>
        /// Скелет UAL: root (у земли) → pelvis. Автонастройка аватара иногда берёт «таз» (Hips) = root —
        /// тогда покачивание бёдер из анимации уходит в корень, а сам таз (и всё, что на нём: юбка, плащ) стоит.
        /// Есть кость pelvis — Hips всегда она
        /// </summary>
        private static void FixHipsBone(ModelImporter importer)
        {
            var hd = importer.humanDescription;
            if (hd.human == null || hd.skeleton == null) return;
            bool hasPelvis = System.Array.Exists(hd.skeleton, b => b.name == "pelvis");
            var human = hd.human;
            int i = System.Array.FindIndex(human, h => h.humanName == "Hips");
            if (!hasPelvis || i < 0 || human[i].boneName == "pelvis") return;
            human[i].boneName = "pelvis";
            hd.human = human;
            importer.humanDescription = hd;
            importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
            importer.SaveAndReimport();
            Debug.Log($"[CharacterModels3D] {importer.assetPath}: Hips → pelvis");
        }

        private static void ConfigureImporter(string path)
        {
            var importer = (ModelImporter)AssetImporter.GetAtPath(path);
            if (importer.animationType != ModelImporterAnimationType.Human)
            {
                importer.animationType = ModelImporterAnimationType.Human;
                importer.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
                importer.SaveAndReimport();
            }
            FixHipsBone(importer);
            var clips = importer.defaultClipAnimations;
            if (clips.Length == 0) return;
            foreach (var clip in clips)
            {
                clip.name = clip.name.Replace("Armature|", "");
                clip.loopTime = clip.name.EndsWith("_Loop");
                clip.lockRootRotation = true;
                clip.lockRootHeightY = true;
                clip.lockRootPositionXZ = true;
                clip.keepOriginalOrientation = true;
                clip.keepOriginalPositionY = true;
                clip.keepOriginalPositionXZ = true;
            }
            importer.clipAnimations = clips;
            importer.SaveAndReimport();
        }

        private static AnimatorController BuildController(string path, Dictionary<string, AnimationClip> clips, Dictionary<int, string> states)
        {
            // Файл контроллера переиспользуется, а не пересоздаётся: иначе префабы, ссылавшиеся на старый,
            // запоминают «пустой контроллер» как переопределение
            var controller = AssetDatabase.LoadAssetAtPath<AnimatorController>(path)
                             ?? AnimatorController.CreateAnimatorControllerAtPath(path);
            var machine = controller.layers[0].stateMachine;
            foreach (var t in machine.anyStateTransitions) machine.RemoveAnyStateTransition(t);
            foreach (var child in machine.states) machine.RemoveState(child.state);
            if (System.Array.FindIndex(controller.parameters, p => p.name == "State") < 0)
                controller.AddParameter("State", AnimatorControllerParameterType.Int);
            foreach (var pair in states)
            {
                if (!clips.TryGetValue(pair.Value, out var clip)) { Debug.LogWarning($"[CharacterModels3D] no clip {pair.Value}"); continue; }
                // Один клип может стоять в двух состояниях (шаг и бег) — имя состояния тогда с номером
                bool taken = System.Array.Exists(machine.states, s => s.state.name == pair.Value);
                var state = machine.AddState(taken ? $"{pair.Value}_{pair.Key}" : pair.Value);
                state.motion = clip;
                if (pair.Key == CharacterAnimDriver3D.Idle) machine.defaultState = state;
                // Из любого состояния — по номеру State, короткий переход: смена режима видна сразу
                var transition = machine.AddAnyStateTransition(state);
                transition.AddCondition(AnimatorConditionMode.Equals, pair.Key, "State");
                transition.hasExitTime = false;
                transition.duration = 0.15f;
                transition.canTransitionToSelf = false;
            }
            return controller;
        }

        private static Material Material(string path, Color color)
        {
            var material = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (material == null)
            {
                material = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(material, path);
            }
            material.SetColor("_BaseColor", color);
            material.SetFloat("_Smoothness", 0.2f);
            EditorUtility.SetDirty(material);
            return material;
        }

        /// <summary>Префаб модели: манекен ногами в (0,0,0), рост ~1,8 м, аниматор и драйвер</summary>
        private static GameObject BuildModel(string path, string fbx, AnimatorController controller, Material material,
            CharacterAnimDriver3D.Kind kind, float[] nativeSpeeds, int layer, List<string> log, float targetHeight)
        {
            var source = AssetDatabase.LoadAssetAtPath<GameObject>(fbx);
            var root = new GameObject(System.IO.Path.GetFileNameWithoutExtension(path));
            var model = (GameObject)PrefabUtility.InstantiatePrefab(source);
            model.transform.SetParent(root.transform, false);
            model.transform.localRotation = Quaternion.Euler(0f, 180f, 0f); // FBX смотрит назад (−Z): лицом к +Z, как взгляд стража

            var animator = model.GetComponent<Animator>();
            if (animator == null) animator = model.AddComponent<Animator>(); // `??` с объектами Unity не работает
            animator.runtimeAnimatorController = controller;
            animator.avatar = AssetDatabase.LoadAllAssetsAtPath(fbx).Length > 0 ? FindAvatar(fbx) : null;
            animator.applyRootMotion = false;
            animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;

            var renderers = model.GetComponentsInChildren<Renderer>(true);
            var bounds = new Bounds();
            bool first = true;
            foreach (var r in renderers)
            {
                if (material != null) // null — свои материалы из FBX (ведьма)
                {
                    var shared = r.sharedMaterials;
                    for (int i = 0; i < shared.Length; i++) shared[i] = material;
                    r.sharedMaterials = shared;
                }
                if (first) { bounds = r.bounds; first = false; } else bounds.Encapsulate(r.bounds);
            }
            // Подогнать рост под капсулу 1,8 м и поставить ногами на ноль. У ведьмы шляпа выше макушки —
            // рост тела меряется по кости головы, а не по рамке модели
            float bodyHeight = bounds.size.y;
            var headBone = fbx == WitchFbx || fbx == SpiritFbx || fbx == TripoFbx || fbx == HunyuanFbx || fbx == HunyuanBodyFbx ? FindDeep(model.transform, "Head") : null;
            if (headBone != null)
                bodyHeight = (headBone.position.y - bounds.min.y) * (fbx == WitchFbx ? WitchHeadTopOverHeadBone
                    : fbx == TripoFbx ? TripoHeadTopOverHeadBone : fbx == HunyuanFbx || fbx == HunyuanBodyFbx ? HunyuanHeadTopOverHeadBone : MannequinHeadTopOverHeadBone);
            if (bodyHeight > 0.01f)
            {
                float k = targetHeight / bodyHeight;
                model.transform.localScale *= k;
                model.transform.localPosition = new Vector3(0f, -bounds.min.y * k, 0f);
            }
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
            root.AddComponent<CharacterAnimDriver3D>().Configure(kind, nativeSpeeds);

            string avatarState = animator.avatar != null && animator.avatar.isHuman ? "human" : "MISSING";
            var saved = PrefabUtility.SaveAsPrefabAsset(root, path);
            Object.DestroyImmediate(root);
            log.Add($"{saved.name}: h {bounds.size.y:0.00}, avatar {avatarState}");
            return saved;
        }

        /// <summary>Глаза духа светятся бледно-зелёным: ночью от него видны прежде всего глаза («показывать меньше»)</summary>
        private static void GlowingEyes(GameObject prefab)
        {
            var eye = AssetDatabase.LoadAssetAtPath<Material>($"{OutFolder}/Spirit_Eye.mat");
            if (eye == null)
            {
                eye = new Material(Shader.Find("Universal Render Pipeline/Lit"));
                AssetDatabase.CreateAsset(eye, $"{OutFolder}/Spirit_Eye.mat");
            }
            eye.SetColor("_BaseColor", new Color(0.8f, 0.9f, 0.78f));
            eye.EnableKeyword("_EMISSION");
            eye.SetColor("_EmissionColor", new Color(0.75f, 1f, 0.7f) * 2.5f);
            eye.globalIlluminationFlags = MaterialGlobalIlluminationFlags.None;
            EditorUtility.SetDirty(eye);
            using (var scope = new PrefabUtility.EditPrefabContentsScope(AssetDatabase.GetAssetPath(prefab)))
            {
                foreach (var r in scope.prefabContentsRoot.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                {
                    var mats = r.sharedMaterials;
                    for (int i = 0; i < mats.Length; i++) if (mats[i] != null && mats[i].name == "S_Eye") mats[i] = eye;
                    r.sharedMaterials = mats;
                }
            }
        }

        // Родные скорости на модели героини (LocomotionLab3D.MeasureClipsOverride, 2026-11-21)
        public const float WalkClipSpeed = 0.76f, JogClipSpeed = 5.18f;

        /// <summary>
        /// Шаг героини — смесь «Walk_Loop ↔ Jog_Fwd_Loop» по параметру Speed (скорость по полу, ставит драйвер).
        /// Шаг 2,5 м/с лежит между родными скоростями клипов (0,76 и 5,2): один «Jog» на ×0,52 — бег в замедленной
        /// съёмке, один «Walk» на ×3,3 — семенит. Смесь даёт быстрый шаг с лёгким пружинящим ходом без скольжения
        /// </summary>
        public static void HeroineWalkBlend(AnimatorController controller, Dictionary<string, AnimationClip> clips)
        {
            if (!clips.TryGetValue("Walk_Loop", out var walk) || !clips.TryGetValue("Jog_Fwd_Loop", out var jog)) return;
            var path = AssetDatabase.GetAssetPath(controller);
            foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(path))
                if (asset is BlendTree old && old.name == "WalkBlend") Object.DestroyImmediate(old, true);
            if (System.Array.FindIndex(controller.parameters, p => p.name == "Speed") < 0)
                controller.AddParameter("Speed", AnimatorControllerParameterType.Float);
            var state = System.Array.Find(controller.layers[0].stateMachine.states, s => s.state.name == "Walk_Loop").state;
            if (state == null) return;
            var tree = new BlendTree
            {
                name = "WalkBlend",
                blendType = BlendTreeType.Simple1D,
                blendParameter = "Speed",
                useAutomaticThresholds = false,
                hideFlags = HideFlags.HideInHierarchy,
            };
            AssetDatabase.AddObjectToAsset(tree, controller);
            tree.AddChild(walk, WalkClipSpeed);
            tree.AddChild(jog, JogClipSpeed);
            state.motion = tree;
            EditorUtility.SetDirty(controller);
        }

        private static float[] Speeds(params (int state, float speed)[] pairs)
        {
            var result = new float[6];
            foreach (var (state, speed) in pairs) result[state] = speed;
            return result;
        }

        private static Avatar FindAvatar(string fbx)
        {
            foreach (var asset in AssetDatabase.LoadAllAssetsAtPath(fbx))
                if (asset is Avatar avatar) return avatar;
            return null;
        }

        /// <summary>Вставить модель в префаб: капсулы под якорем скрываются, модель — ногами на пол (−0,9 от центра)</summary>
        private static string Attach(string prefabPath, string anchorName, GameObject modelPrefab)
        {
            using (var scope = new PrefabUtility.EditPrefabContentsScope(prefabPath))
            {
                var root = scope.prefabContentsRoot;
                var anchor = anchorName == null ? root.transform : FindDeep(root.transform, anchorName);
                if (anchor == null) return $"{prefabPath}: no {anchorName}";

                var old = anchor.Find(modelPrefab.name);
                if (old != null) Object.DestroyImmediate(old.gameObject);
                foreach (var r in anchor.GetComponentsInChildren<MeshRenderer>(true)) r.enabled = false;

                var instance = (GameObject)PrefabUtility.InstantiatePrefab(modelPrefab, anchor);
                // Ссылки модели (контроллер, аватар) — только из её префаба, без переопределений
                foreach (var animator in instance.GetComponentsInChildren<Animator>(true))
                    PrefabUtility.RevertObjectOverride(animator, InteractionMode.AutomatedAction);
                instance.transform.localPosition = new Vector3(0f, -BodyHalf / Mathf.Max(0.01f, anchor.lossyScale.y), 0f);
                instance.transform.localRotation = Quaternion.identity;
                var s = anchor.lossyScale;
                instance.transform.localScale = new Vector3(1f / s.x, 1f / s.y, 1f / s.z); // Капсула-якорь может быть растянута
            }
            return $"{System.IO.Path.GetFileName(prefabPath)} ok";
        }

        /// <summary>
        /// Ночной монстр мира: модель стража под «Visual» выключается, вместо неё — дух леса (экземпляр в сцене).
        /// Без префаба духа — ничего не меняется
        /// </summary>
        public static bool AttachSpirit(GameObject guardInstance)
        {
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(SpiritPrefabPath);
            var anchor = prefab != null ? FindDeep(guardInstance.transform, "Visual") : null;
            if (anchor == null) return false;
            var guardModel = anchor.Find("GuardModel");
            if (guardModel != null) guardModel.gameObject.SetActive(false);
            var ai = guardInstance.GetComponent<Enemies.EnemyAI3D>();
            if (ai != null)
            {
                var so = new SerializedObject(ai);
                so.FindProperty("patrolSpeedScale").floatValue = SpiritPatrolSpeedScale;
                so.FindProperty("isSpirit").boolValue = true; // T2/Т5: глаза духа — BalanceProfile3D.spiritEyeHeight
                so.ApplyModifiedPropertiesWithoutUndo();
            }
            foreach (var r in anchor.GetComponentsInChildren<MeshRenderer>(true)) r.enabled = false;
            var instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab, anchor);
            instance.transform.localPosition = new Vector3(0f, -BodyHalf / Mathf.Max(0.01f, anchor.lossyScale.y), 0f);
            instance.transform.localRotation = Quaternion.identity;
            var s = anchor.lossyScale;
            instance.transform.localScale = new Vector3(1f / s.x, 1f / s.y, 1f / s.z);
            return true;
        }

        private static Transform FindDeep(Transform root, string name)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (t.name == name) return t;
            return null;
        }
    }
}
