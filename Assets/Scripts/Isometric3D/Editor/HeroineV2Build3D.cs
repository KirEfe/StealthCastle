using System.Collections.Generic;
using System.Linq;
using StealthCastle.Isometric3D.Player;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Героиня v2 в игре (07_PIPELINE §9.1): ассеты вещей (OutfitItem), комплект (Outfit), профили пружин и префаб модели
    /// HeroineV2Model (тело FBX + аниматор + HeroineOutfit3D), вставленный в PlayerModel вместо старой модели.
    /// Ассеты создаются один раз со стартовыми значениями — дальше правки в инспекторе, пересборка их не затирает.
    /// FBX и материалы вещей — визуала (HeroineV2GenC); настройку импорта делает проба визуала (HeroineV2Probe.ConfigureImport)
    /// </summary>
    public static class HeroineV2Build3D
    {
        private const string ArtDir = "Assets/Art/Characters/HeroineV2GenC";
        private const string OutfitDir = "Assets/Prefabs/Isometric3D/Resources/Outfit";
        private const string ResourcesDir = "Assets/Prefabs/Isometric3D/Resources";
        public const string PrefabPath = "Assets/Prefabs/Isometric3D/Characters/HeroineV2Model.prefab";
        private const string PlayerModelPath = "Assets/Prefabs/Isometric3D/PlayerModel.prefab";
        private const string ControllerPath = "Assets/Art/Characters/Heroine.controller";
        private const string OldModelName = "HeroineHunyuanBodyModel";
        private const float TargetHeight = 1.8f; // Макушка (без шляпы) — как у прежней героини и капсулы

        /// <summary>Вещи комплекта: имя FBX, слот, спрятанные зоны тела, волосы под шляпу (07 §9.1, таблица слоёв)</summary>
        private static readonly (string name, OutfitSlot slot, string[] hides, bool hatHair)[] Items =
        {
            ("Heroine_Hair_Free", OutfitSlot.Hair, new string[0], false),
            ("Heroine_Hair_Hat", OutfitSlot.Hair, new string[0], false),
            ("Heroine_Upper_Blouse", OutfitSlot.Upper, new[] { "Z_Torso", "Z_Arms" }, false),
            ("Heroine_Upper_BlouseCloth", OutfitSlot.Upper, new[] { "Z_Torso", "Z_Arms" }, false),
            // Z_Knees — верх голени под юбкой: нога протыкала ткань над подолом (DEVLOG 2026-12-04)
            ("Heroine_Lower_Skirt", OutfitSlot.Lower, new[] { "Z_Hips", "Z_Knees" }, false),
            ("Heroine_Feet_Boots", OutfitSlot.Feet, new[] { "Z_Feet" }, false),
            ("Heroine_Belt_Satchel", OutfitSlot.Belt, new string[0], false),
            ("Heroine_Cloak", OutfitSlot.Cloak, new string[0], false),
            ("Heroine_Hat_Witch", OutfitSlot.Head, new string[0], true),
        };

        /// <summary>Стартовый комплект. Рубаха — генератора (утверждена); вторая (по выкройке) — сменная вещь, выбирает автор</summary>
        private static readonly string[] StartItems =
            { "Heroine_Upper_Blouse", "Heroine_Lower_Skirt", "Heroine_Feet_Boots", "Heroine_Belt_Satchel", "Heroine_Cloak", "Heroine_Hat_Witch" };

        [MenuItem("StealthCastle/3D/Characters/Heroine v2: Build Outfit + Model (into PlayerModel)")]
        public static void BuildFromMenu() => Debug.Log("[HeroineV2Build3D] " + Build());

        [MenuItem("StealthCastle/3D/Characters/Heroine v2: Use Old Heroine (rollback)")]
        public static void UseOldFromMenu() => Debug.Log("[HeroineV2Build3D] " + UseModel(OldModelName));

        [MenuItem("StealthCastle/3D/Characters/Heroine v2: Use Heroine v2")]
        public static void UseNewFromMenu() => Debug.Log("[HeroineV2Build3D] " + UseModel(System.IO.Path.GetFileNameWithoutExtension(PrefabPath)));

        public static string Build(bool attach = true)
        {
            var log = new List<string>();
            var bodyFbx = AssetDatabase.LoadAssetAtPath<GameObject>($"{ArtDir}/Heroine_Body.fbx");
            if (bodyFbx == null) return "нет Heroine_Body.fbx";
            EditorUtil3D.EnsureFolder(OutfitDir);

            var skirtSpring = ProfileOnce($"{ResourcesDir}/ClothSpringProfile3D_HeroineSkirt.asset", p =>
            {
                // Правила одежды 07 §9.1 (проверено на стенде пробы 2026-12-02): бёдра ведут передние цепочки,
                // капсулы ног — по реальной ноге, ниже колена подол свисает
                p.bonePrefix = "skirt_";
                p.stiffness = 0.25f; p.rootStiffnessMultiplier = 2f; p.damping = 0.2f; p.gravity = 3f;
                p.inertia = 0.25f; p.maxAngle = 70f; p.hangDown = 0f;
                p.followBones = "mixamorig:LeftUpLeg,mixamorig:RightUpLeg";
                p.followStrength = 1f; p.followSpread = 1f; p.followOnlyTowardChain = true; p.childHangDown = 0.5f;
                p.clothThickness = 0.03f; p.hipsRadius = 0f; p.thighRadius = 0.085f; p.shinRadius = 0.06f; p.armRadius = 0f;
            });
            var cloakSpring = ProfileOnce($"{ResourcesDir}/ClothSpringProfile3D_HeroineCloak.asset", p =>
            {
                // Полотнище за спиной (9 × 4, родитель Spine2): на наклоне и в приседе свисает (hangDown), ноги в шаге
                // уводят его назад (ведение бёдрами только «к цепочке»), тяжёлая шерсть — медленно и без дрожи
                p.bonePrefix = "cloak_";
                p.stiffness = 0.2f; p.rootStiffnessMultiplier = 2.5f; p.damping = 0.25f; p.gravity = 3f;
                p.inertia = 0.25f; p.maxAngle = 70f; p.hangDown = 0.8f;
                p.followBones = "mixamorig:LeftUpLeg,mixamorig:RightUpLeg";
                p.followStrength = 0.8f; p.followSpread = 0f; p.followOnlyTowardChain = true; p.childHangDown = 0.4f;
                p.clothThickness = 0.03f; p.hipsRadius = 0.12f; p.thighRadius = 0.085f; p.shinRadius = 0.06f; p.armRadius = 0.05f;
            });

            var hidden = MaterialOnce($"{OutfitDir}/Heroine_ZoneHidden.mat", "StealthCastle/HiddenZone3D", null);
            MaterialOnce($"{OutfitDir}/Heroine_Ink.mat", "StealthCastle/Outline3D", m =>
            {
                m.SetColor("_Color", new Color(0.13f, 0.08f, 0.05f)); // чернила M_outline_ink, 2 см (06 §7, решение автора 2026-12-04)
                m.SetFloat("_Width", 0.02f);
            });

            var items = new Dictionary<string, OutfitItem>();
            foreach (var (name, slot, hides, hatHair) in Items)
            {
                var item = ItemOnce(name, slot, hides, hatHair,
                    slot == OutfitSlot.Lower ? skirtSpring : slot == OutfitSlot.Cloak ? cloakSpring : null);
                if (item != null) items[name] = item;
            }
            log.Add($"items {items.Count}");

            var outfitPath = $"{OutfitDir}/Outfit_Heroine.asset";
            var outfit = AssetDatabase.LoadAssetAtPath<Outfit>(outfitPath);
            if (outfit == null)
            {
                outfit = ScriptableObject.CreateInstance<Outfit>();
                outfit.bodyMaterial = AssetDatabase.LoadAssetAtPath<Material>($"{ArtDir}/Heroine_Body.mat");
                outfit.hiddenZoneMaterial = hidden;
                items.TryGetValue("Heroine_Hair_Free", out outfit.hairFree);
                items.TryGetValue("Heroine_Hair_Hat", out outfit.hairHat);
                outfit.items = StartItems.Where(items.ContainsKey).Select(n => items[n]).ToList();
                outfit.outline = null; // Контур героини — решение автора (у прежней модели его не было)
                AssetDatabase.CreateAsset(outfit, outfitPath);
                log.Add("outfit new");
            }

            var prefab = BuildModel(bodyFbx, outfit, log);
            AssetDatabase.SaveAssets();
            if (attach && prefab != null)
            {
                log.Add(CharacterModels3D.Attach(PlayerModelPath, null, prefab));
                log.Add(UseModel(prefab.name));
            }
            return string.Join("; ", log);
        }

        /// <summary>Префаб модели: корень (драйвер анимации, сборка одежды) → тело FBX с аниматором, ногами в (0,0,0), рост 1,8 м</summary>
        private static GameObject BuildModel(GameObject bodyFbx, Outfit outfit, List<string> log)
        {
            var controller = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>(ControllerPath);
            var avatar = AssetDatabase.LoadAllAssetsAtPath($"{ArtDir}/Heroine_Body.fbx").OfType<Avatar>().FirstOrDefault();
            var root = new GameObject(System.IO.Path.GetFileNameWithoutExtension(PrefabPath));
            try
            {
                var body = (GameObject)PrefabUtility.InstantiatePrefab(bodyFbx);
                body.transform.SetParent(root.transform, false);
                var animator = body.GetComponent<Animator>();
                if (animator == null) animator = body.AddComponent<Animator>(); // `??` с объектами Unity не работает
                animator.runtimeAnimatorController = controller;
                animator.avatar = avatar;
                animator.applyRootMotion = false;
                animator.cullingMode = AnimatorCullingMode.CullUpdateTransforms;

                var smr = body.GetComponentInChildren<SkinnedMeshRenderer>(true);
                var b = smr.bounds;
                float k = TargetHeight / Mathf.Max(0.01f, b.size.y);
                // FBX смотрит назад (−Z): лицом к +Z; перед в позе покоя = перед в анимации (07 §9.1, п. 6 рига)
                body.transform.localRotation = Quaternion.Euler(0f, 180f, 0f);
                body.transform.localScale *= k;
                body.transform.localPosition = new Vector3(0f, -b.min.y * k, 0f);

                int layer = LayerMask.NameToLayer("Player");
                foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = layer;
                root.AddComponent<CharacterAnimDriver3D>().Configure(CharacterAnimDriver3D.Kind.Heroine, CharacterModels3D.HeroineSpeeds());
                var dress = root.AddComponent<HeroineOutfit3D>();
                EditorUtil3D.SetField(dress, "outfit", p => p.objectReferenceValue = outfit);
                EditorUtil3D.SetField(dress, "body", p => p.objectReferenceValue = smr);
                var saved = PrefabUtility.SaveAsPrefabAsset(root, PrefabPath);
                log.Add($"{saved.name}: h {b.size.y:0.000} ×{k:0.000}, avatar {(avatar != null && avatar.isHuman ? "human" : "MISSING")}, зон {smr.sharedMaterials.Length}");
                return saved;
            }
            finally { Object.DestroyImmediate(root); }
        }

        /// <summary>В PlayerModel активна одна модель героини: эта; остальные выключены (не удалены — откат одним пунктом меню)</summary>
        public static string UseModel(string modelName)
        {
            using (var scope = new PrefabUtility.EditPrefabContentsScope(PlayerModelPath))
            {
                var root = scope.prefabContentsRoot.transform;
                if (root.Find(modelName) == null) return $"в PlayerModel нет {modelName}";
                foreach (Transform child in root)
                    if (child.GetComponentInChildren<Animator>(true) != null) child.gameObject.SetActive(child.name == modelName);
            }
            return $"PlayerModel: {modelName}";
        }

        private static OutfitItem ItemOnce(string name, OutfitSlot slot, string[] hides, bool hatHair, ClothSpringProfile3D spring)
        {
            var path = $"{OutfitDir}/{name}.asset";
            var item = AssetDatabase.LoadAssetAtPath<OutfitItem>(path);
            if (item != null) return item;
            var model = AssetDatabase.LoadAssetAtPath<GameObject>($"{ArtDir}/{name}.fbx");
            if (model == null) { Debug.LogWarning($"[HeroineV2Build3D] нет {name}.fbx"); return null; }
            item = ScriptableObject.CreateInstance<OutfitItem>();
            item.slot = slot;
            item.model = model;
            item.material = AssetDatabase.LoadAssetAtPath<Material>($"{ArtDir}/{name}.mat");
            item.showcaseModel = AssetDatabase.LoadAssetAtPath<GameObject>($"{ArtDir}/{name}_LOD0.fbx");
            item.showcaseMaterial = AssetDatabase.LoadAssetAtPath<Material>($"{ArtDir}/{name}_LOD0.mat");
            item.hidesZones = hides;
            item.hatHair = hatHair;
            item.springs = spring != null ? new[] { spring } : new ClothSpringProfile3D[0];
            AssetDatabase.CreateAsset(item, path);
            return item;
        }

        private static ClothSpringProfile3D ProfileOnce(string path, System.Action<ClothSpringProfile3D> init)
        {
            var p = AssetDatabase.LoadAssetAtPath<ClothSpringProfile3D>(path);
            if (p != null) return p;
            p = ScriptableObject.CreateInstance<ClothSpringProfile3D>();
            init(p);
            AssetDatabase.CreateAsset(p, path);
            return p;
        }

        private static Material MaterialOnce(string path, string shader, System.Action<Material> init)
        {
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(Shader.Find(shader));
            init?.Invoke(m);
            AssetDatabase.CreateAsset(m, path);
            return m;
        }
    }
}
