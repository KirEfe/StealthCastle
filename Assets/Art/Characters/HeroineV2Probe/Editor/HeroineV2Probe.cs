// ПРОБА героини v2 (тело MPFB + юбка отдельной сеткой на общем скелете). Не игровой код: только для кадров сравнения.
// Собирает героиню из трёх FBX (тело, волосы, юбка) привязкой костей по имени — так, как это будет делать
// сборка одежды (07_PIPELINE §9.1), ставит рядом старую героиню и снимает лесной камерой (38°, 15 м) днём и ночью.
// Объекты временные: после снимка удаляются, сцена перезагружается с диска (не сохраняется).
using System.Collections.Generic;
using System.IO;
using System.Linq;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace StealthCastle.Probe
{
    public static class HeroineV2Probe
    {
        /// <summary>Папка варианта героини (FBX + текстуры): HeroineV2Probe — тело MPFB, HeroineV2Gen — тело из генератора</summary>
        public static string Dir = "Assets/Art/Characters/HeroineV2Probe";
        const string OldPrefab = "Assets/Prefabs/Isometric3D/Characters/HeroineModel.prefab";
        const string Controller = "Assets/Art/Characters/Heroine.controller";
        const float TargetHeight = 1.8f; // как у игровой героини (CharacterModels3D: капсула 1,8 м)
        /// <summary>Поворот тела в корне. Проверка: перед в позе покоя должен совпадать с передом в анимации (иначе пружина путает перед и зад)</summary>
        public static float BodyYaw = 180f;
        public static string LastZones = "";
        /// <summary>Вещи комплекта (FBX в папке варианта; нет файла — вещь пропускается) и какие зоны тела каждая прячет (07_PIPELINE §9.1)</summary>
        public static readonly (string item, string[] hides)[] Items =
        {
            ("Heroine_Hair_Free", new string[0]),
            ("Heroine_Lower_Skirt", new[] { "Z_Hips", "Z_Knees" }) /* Z_Knees — верх голени под юбкой: нога протыкала ткань над подолом */,
            ("Heroine_Upper_Blouse", new[] { "Z_Torso", "Z_Arms" }),
            ("Heroine_Feet_Boots", new[] { "Z_Feet" }),
            ("Heroine_Belt_Satchel", new string[0]),
            ("Heroine_Upper_BlouseCloth", new[] { "Z_Torso", "Z_Arms" }), // рубаха «по выкройке» (проба)
            ("Heroine_Cloak", new string[0]),
            ("Heroine_Hat_Witch", new string[0]),
            ("Heroine_Hair_Hat", new string[0]),                         // волосы под шляпу (вместо Hair_Free)
            // LOD0 «витрина» (инвентарь, крупный план) — те же зоны
            ("Heroine_Lower_Skirt_LOD0", new[] { "Z_Hips", "Z_Knees" }),
            ("Heroine_Upper_BlouseCloth_LOD0", new[] { "Z_Torso", "Z_Arms" }),
            ("Heroine_Feet_Boots_LOD0", new[] { "Z_Feet" }),
            ("Heroine_Cloak_LOD0", new string[0]),
            ("Heroine_Hat_Witch_LOD0", new string[0]),
        };
        /// <summary>Вещи-ткань в один слой (LOD1): материал двусторонний, иначе изнанка плаща/юбки прозрачна</summary>
        public static readonly string[] TwoSided = { "Heroine_Lower_Skirt", "Heroine_Cloak", "Heroine_Upper_BlouseCloth", "Heroine_Hat_Witch" };
        /// <summary>Какие вещи надеть в пробе (null — все, что есть)</summary>
        public static string[] Wear = null;

        public static string ConfigureImport()
        {
            var log = new List<string>();
            foreach (var n in new[] { "Heroine_Body", "Heroine_Hair_Hat" }.Concat(Items.Select(x => x.item)))
            {
                var imp = (ModelImporter)AssetImporter.GetAtPath($"{Dir}/{n}.fbx");
                if (imp == null) continue; // волос отдельно может не быть (у тела из генератора они — часть тела)
                // материалы — свои (ниже); у тела импорт оставлен ради ИМЁН зон: порядок подсеток в FBX не тот, что в Blender
                imp.materialImportMode = n == "Heroine_Body" ? ModelImporterMaterialImportMode.ImportViaMaterialDescription : ModelImporterMaterialImportMode.None;
                imp.importAnimation = false;
                if (n == "Heroine_Body")
                {
                    imp.animationType = ModelImporterAnimationType.Human;
                    imp.avatarSetup = ModelImporterAvatarSetup.CreateFromThisModel;
                }
                else
                {
                    imp.animationType = ModelImporterAnimationType.Generic;
                    imp.avatarSetup = ModelImporterAvatarSetup.NoAvatar; // вещь без своего аватара: кости — с тела
                }
                imp.SaveAndReimport();
            }
            var avatar = AssetDatabase.LoadAllAssetsAtPath($"{Dir}/Heroine_Body.fbx").OfType<Avatar>().FirstOrDefault();
            log.Add($"avatar={(avatar == null ? "нет" : avatar.isHuman ? "human" : "НЕ human")} valid={avatar != null && avatar.isValid}");
            foreach (var tex in new[] { "Heroine_Body" }.Concat(Items.Select(x => x.item)))
                if (File.Exists($"{Dir}/{tex}_BaseColor.png")) Mat(tex, TwoSided.Contains(tex));
            HiddenMat();
            AssetDatabase.SaveAssets();
            return string.Join("; ", log);
        }

        static Material Mat(string name, bool twoSided)
        {
            string path = $"{Dir}/{name}.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m == null) { m = new Material(Shader.Find("Universal Render Pipeline/Lit")); AssetDatabase.CreateAsset(m, path); }
            m.SetTexture("_BaseMap", AssetDatabase.LoadAssetAtPath<Texture2D>($"{Dir}/{name}_BaseColor.png"));
            m.SetColor("_BaseColor", Color.white);
            m.SetFloat("_Smoothness", 0.1f); // гуашь — матовая
            m.SetFloat("_Cull", twoSided ? 0f : 2f);
            EditorUtility.SetDirty(m);
            return m;
        }

        /// <summary>Спрятанная зона тела (под одеждой): всё отсекается альфа-клипом. Для пробы; в игре — сборка одежды</summary>
        static Material HiddenMat()
        {
            string path = $"{Dir}/Heroine_ZoneHidden.mat";
            var m = AssetDatabase.LoadAssetAtPath<Material>(path);
            if (m != null) return m;
            m = new Material(Shader.Find("Universal Render Pipeline/Lit"));
            m.SetFloat("_AlphaClip", 1f); m.EnableKeyword("_ALPHATEST_ON"); m.SetFloat("_Cutoff", 0.5f);
            m.SetColor("_BaseColor", new Color(1, 1, 1, 0));
            AssetDatabase.CreateAsset(m, path);
            return m;
        }

        static bool IsExtraBone(Transform t) => !t.name.StartsWith("mixamorig:") && t.GetComponent<Renderer>() == null && t.parent != null && t.parent.parent != null;

        static Transform Find(Transform t, string name) => t.GetComponentsInChildren<Transform>(true).FirstOrDefault(x => x.name == name);

        /// <summary>Тело + вещи: кости вещи ищутся на теле по имени, свои доп. кости вещи (skirt_*) переезжают к родителю по имени</summary>
        public static GameObject BuildNew(bool hideHips = true, string[] wear = null)
        {
            wear = wear ?? Wear;
            var root = new GameObject("PROBE_HeroineV2") { hideFlags = HideFlags.DontSave };
            var body = (GameObject)Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>($"{Dir}/Heroine_Body.fbx"), root.transform);
            body.name = "Heroine_Body";
            var animator = body.GetComponent<Animator>();
            if (animator == null) animator = body.AddComponent<Animator>(); // `??` с объектами Unity не работает
            animator.avatar = AssetDatabase.LoadAllAssetsAtPath($"{Dir}/Heroine_Body.fbx").OfType<Avatar>().FirstOrDefault();
            var bodySmr = body.GetComponentInChildren<SkinnedMeshRenderer>();
            var bodyMat = Mat("Heroine_Body", false);
            var zoneNames = bodySmr.sharedMaterials.Select(m => m != null ? m.name : "").ToArray();
            var mats = new Material[bodySmr.sharedMesh.subMeshCount];
            var worn = Items.Where(x => (wear == null || wear.Contains(x.item)) && AssetDatabase.LoadAssetAtPath<GameObject>($"{Dir}/{x.item}.fbx") != null).ToList();
            var hidden = new HashSet<string>(hideHips ? worn.SelectMany(x => x.hides) : new string[0]);
            // Зоны тела — подсетки; какая где — по имени материала зоны (Heroine_Body_Z_*), не по номеру
            for (int i = 0; i < mats.Length; i++)
                mats[i] = i < zoneNames.Length && hidden.Any(z => zoneNames[i].EndsWith(z)) ? HiddenMat() : bodyMat;
            bodySmr.sharedMaterials = mats;
            LastZones = string.Join(",", zoneNames);

            foreach (var item in worn.Select(x => x.item))
            {
                var go = (GameObject)Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>($"{Dir}/{item}.fbx"));
                var smr = go.GetComponentInChildren<SkinnedMeshRenderer>();
                // доп. кости вещи (skirt_*, bag_0 …): переносим к телу (родитель — по имени); на теле только mixamorig:*
                foreach (var t in go.GetComponentsInChildren<Transform>(true).Where(t => IsExtraBone(t) && t.parent != null && !IsExtraBone(t.parent) && Find(body.transform, t.name) == null).ToList())
                {
                    var parent = Find(body.transform, t.parent.name);
                    t.SetParent(parent, true);
                }
                var bones = smr.bones.Select(b => b == null ? null : Find(body.transform, b.name)).ToArray();
                int missing = bones.Count(b => b == null);
                if (missing > 0) Debug.LogWarning($"[Probe] {item}: не найдено костей {missing}");
                smr.bones = bones;
                smr.rootBone = Find(body.transform, smr.rootBone != null ? smr.rootBone.name : "mixamorig:Hips");
                smr.transform.SetParent(body.transform, false);
                smr.sharedMaterial = Mat(item, TwoSided.Contains(item));
                smr.name = item;
                Object.DestroyImmediate(go);
            }
            // рост — как у игровой героини: макушка головы = 1,8 м (масштаб всего комплекта)
            var r = bodySmr.bounds;
            float k = TargetHeight / r.size.y;
            body.transform.localScale *= k;
            body.transform.localRotation = Quaternion.Euler(0, BodyYaw, 0); // см. BodyYaw
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.hideFlags = HideFlags.DontSave;
            return root;
        }

        public static GameObject BuildOld()
        {
            var go = (GameObject)Object.Instantiate(AssetDatabase.LoadAssetAtPath<GameObject>(OldPrefab));
            go.name = "PROBE_HeroineOld";
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.hideFlags = HideFlags.DontSave;
            foreach (var b in go.GetComponentsInChildren<MonoBehaviour>(true)) b.enabled = false;
            return go;
        }

        /// <summary>Поза из игрового клипа (гуманоидный перенос): idle / шаг</summary>
        static void Pose(GameObject go, string clipPart, float t01)
        {
            var anim = go.GetComponentInChildren<Animator>();
            var clips = AssetDatabase.LoadAllAssetsAtPath(Controller).OfType<UnityEditor.Animations.AnimatorController>().First().animationClips;
            var clip = clips.FirstOrDefault(c => c.name.ToLower().Contains(clipPart)) ?? clips[0];
            clip.SampleAnimation(anim.gameObject, clip.length * t01);
        }

        public static string ListClips()
        {
            var ctrl = AssetDatabase.LoadAssetAtPath<UnityEditor.Animations.AnimatorController>(Controller);
            return string.Join(", ", ctrl.animationClips.Select(c => c.name).Distinct());
        }

        // ---------- свет: повтор DayNight3D.ApplyLight + NightLook3D.Apply по LightingProfile3D (лунная ночь) ----------
        static void ApplyLight(float n, Light sun, Volume vol, Camera cam, Color dayBg)
        {
            var p = LightingProfile3D.Default;
            var d = p.day; var v = p.moonlit;
            if (sun != null) { sun.intensity = Mathf.Lerp(d.sunIntensity, d.sunIntensity * v.moon, n); sun.color = Color.Lerp(d.sunColor, v.moonColor, n); }
            RenderSettings.ambientLight = Color.Lerp(d.ambient, v.ambient, n);
            RenderSettings.fog = d.fog || n > 0.01f;
            RenderSettings.fogMode = FogMode.Exponential;
            RenderSettings.fogColor = Color.Lerp(d.fogColor, v.fog, n);
            RenderSettings.fogDensity = Mathf.Lerp(d.fog ? d.fogDensity : 0f, v.fogDensity, n);
            cam.backgroundColor = Color.Lerp(dayBg, v.fog, n);
            var prof = vol.profile;
            prof.TryGet(out Tonemapping tone); prof.TryGet(out Bloom bloom); prof.TryGet(out ColorAdjustments color); prof.TryGet(out Vignette vig);
            tone.mode.Override(p.tonemapping);
            bloom.threshold.Override(p.bloomThreshold); bloom.scatter.Override(p.bloomScatter);
            bloom.intensity.Override(Mathf.Lerp(d.bloom, v.bloom, n));
            color.postExposure.Override(Mathf.Lerp(d.exposure, v.exposure, n));
            color.saturation.Override(Mathf.Lerp(d.saturation, v.saturation, n));
            color.colorFilter.Override(Color.Lerp(d.filter, v.filter, n));
            vig.color.Override(p.vignetteColor); vig.smoothness.Override(p.vignetteSmoothness);
            vig.intensity.Override(Mathf.Lerp(d.vignette, v.vignette, n));
        }

        /// <summary>Главный снимок. spot — где стоят героини (ноги); out — папка PNG</summary>
        /// wearLeft — комплект слева вместо старой героини (сравнение двух комплектов); turn — поворот героинь от камеры (180+ — со спины)
        public static string Shoot(Vector3 spot, string outDir, string clipPart = "idle", float t01 = 0.3f, float dist = 15f, string suffix = "",
            string[] wearLeft = null, float turn = 20f)
        {
            Directory.CreateDirectory(outDir);
            var scenePath = EditorSceneManager.GetActiveScene().path;
            var made = new List<Object>();
            var log = new List<string>();
            try
            {
                var neu = BuildNew(); made.Add(neu);
                var old = wearLeft != null ? BuildNew(true, wearLeft) : BuildOld(); made.Add(old);
                // камера: yaw 45, pitch 38, 15 м; в кадре слева старая, справа новая (по экрану)
                var camRot = Quaternion.Euler(38f, 45f, 0f);
                Vector3 right = camRot * Vector3.right;
                neu.transform.position = spot + right * 0.6f;
                old.transform.position = spot - right * 0.6f;
                // лицом к камере (чуть вбок) — как концепт
                if (Physics.Raycast(spot + Vector3.up * 50f, Vector3.down, out var hit, 100f)) spot = hit.point;
                neu.transform.position = spot + right * 0.6f;
                old.transform.position = spot - right * 0.6f;
                // лицом к камере (чуть вбок) — как концепт; префабы смотрят в −Z корня
                var face = Quaternion.LookRotation((camRot * Vector3.forward).WithY0(), Vector3.up) * Quaternion.Euler(0, turn, 0);
                neu.transform.rotation = face; old.transform.rotation = face;
                Pose(neu, clipPart, t01); Pose(old, clipPart, t01);

                var camGo = new GameObject("PROBE_Cam") { hideFlags = HideFlags.DontSave }; made.Add(camGo);
                var cam = camGo.AddComponent<Camera>();
                cam.fieldOfView = 35f; cam.nearClipPlane = 0.3f; cam.farClipPlane = 300f;
                var main = Camera.main;
                if (main != null) { cam.clearFlags = main.clearFlags; cam.backgroundColor = main.backgroundColor; cam.cullingMask = main.cullingMask; }
                cam.GetUniversalAdditionalCameraData().renderPostProcessing = true;
                Vector3 target = spot + Vector3.up * 0.9f;
                Vector3 groundFwd = Quaternion.Euler(0, 45f, 0) * Vector3.forward;
                camGo.transform.SetPositionAndRotation(target + Vector3.up * 0.5f + groundFwd * -1.2f + camRot * new Vector3(0, 0, -dist), camRot);

                var volGo = new GameObject("PROBE_Volume") { hideFlags = HideFlags.DontSave }; made.Add(volGo);
                var vol = volGo.AddComponent<Volume>(); vol.isGlobal = true; vol.priority = 10f;
                var prof = ScriptableObject.CreateInstance<VolumeProfile>();
                prof.Add<Tonemapping>(true); prof.Add<Bloom>(true); prof.Add<ColorAdjustments>(true); prof.Add<Vignette>(true);
                vol.profile = prof;

                var dn = Object.FindFirstObjectByType<DayNight3D>();
                Light sun = null;
                if (dn != null) sun = new SerializedObject(dn).FindProperty("sun").objectReferenceValue as Light;
                if (sun == null) sun = RenderSettings.sun;
                Color dayBg = cam.backgroundColor;

                // светлячок ночью: префаб из FxLibrary3D, свечение у плеча новой героини, «зрение» — на героине
                GameObject ff = null;
                var lib = FxLibrary3D.Default;
                if (lib != null && lib.firefly != null)
                {
                    ff = (GameObject)Object.Instantiate(lib.firefly); ff.hideFlags = HideFlags.DontSave; made.Add(ff);
                    var L = LightingProfile3D.Default;
                    ff.transform.position = neu.transform.position + Vector3.up * 1.6f + right * 0.7f;
                    var rig = ff.GetComponent<FireflyRig3D>();
                    if (rig != null && rig.sight != null) { rig.sight.transform.position = spot + Vector3.up * 1f; rig.sight.intensity = L.moonlit.sightIntensity; }
                    foreach (var b in ff.GetComponentsInChildren<MonoBehaviour>(true)) b.enabled = false;
                }

                foreach (var (n, tag) in new[] { (0f, "day"), (1f, "night") })
                {
                    if (ff != null) ff.SetActive(n > 0.5f);
                    ApplyLight(n, sun, vol, cam, dayBg);
                    var rt = new RenderTexture(1920, 1080, 24, RenderTextureFormat.ARGB32) { antiAliasing = 4 };
                    cam.targetTexture = rt; cam.Render();
                    RenderTexture.active = rt;
                    var tex = new Texture2D(1920, 1080, TextureFormat.RGB24, false);
                    tex.ReadPixels(new Rect(0, 0, 1920, 1080), 0, 0); tex.Apply();
                    File.WriteAllBytes(Path.Combine(outDir, $"probe_{clipPart}_{tag}{suffix}.png"), tex.EncodeToPNG());
                    RenderTexture.active = null; cam.targetTexture = null;
                    Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
                    // где героини на экране (для обрезки)
                    var a = cam.WorldToViewportPoint(old.transform.position + Vector3.up * 0.9f);
                    var b2 = cam.WorldToViewportPoint(neu.transform.position + Vector3.up * 0.9f);
                    log.Add($"{tag}: old {a.x:0.000},{a.y:0.000} new {b2.x:0.000},{b2.y:0.000}");
                }
            }
            finally
            {
                foreach (var o in made) if (o != null) Object.DestroyImmediate(o);
                // сцену не сохраняем: возвращаем с диска (свет и туман тоже)
                EditorSceneManager.OpenScene(scenePath, OpenSceneMode.Single);
            }
            return string.Join("; ", log);
        }

        static Vector3 WithY0(this Vector3 v) { v.y = 0; return v; }

        // ---------- стенд пружины юбки: пустая несохраняемая сцена, героиня идёт по кругу, кадры в Play ----------
        const string SpringProfile = "Assets/Art/Characters/HeroineV2Probe/ClothSpringProfile3D_SkirtMixamo.asset"; // общий для вариантов

        /// <summary>Профиль пружины юбки для скелета Mixamo: копия игрового профиля юбки, кости бёдер — по именам Mixamo</summary>
        public static StealthCastle.Isometric3D.Player.ClothSpringProfile3D MixamoSkirtProfile()
        {
            var p = AssetDatabase.LoadAssetAtPath<StealthCastle.Isometric3D.Player.ClothSpringProfile3D>(SpringProfile);
            if (p != null) return p;
            var src = AssetDatabase.LoadAssetAtPath<StealthCastle.Isometric3D.Player.ClothSpringProfile3D>("Assets/Prefabs/Isometric3D/Resources/ClothSpringProfile3D_Skirt.asset");
            p = Object.Instantiate(src);
            p.followBones = "mixamorig:LeftUpLeg,mixamorig:RightUpLeg";
            AssetDatabase.CreateAsset(p, SpringProfile);
            return p;
        }

        /// <summary>Сцена стенда (не сохраняется): земля, свет, героиня с аниматором и пружиной, камера 38° на 4 м</summary>
        public static string SpringSetup()
        {
            EditorSceneManager.NewScene(NewSceneSetup.DefaultGameObjects, NewSceneMode.Single);
            var ground = GameObject.CreatePrimitive(PrimitiveType.Plane); ground.transform.localScale = Vector3.one * 4;
            var root = BuildNew();
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) t.gameObject.hideFlags = HideFlags.None;
            root.name = "PROBE_HeroineV2";
            var anim = root.GetComponentInChildren<Animator>();
            anim.runtimeAnimatorController = AssetDatabase.LoadAssetAtPath<RuntimeAnimatorController>(Controller);
            anim.applyRootMotion = false;
            var spring = root.AddComponent<StealthCastle.Isometric3D.Player.ClothSpring3D>();
            var so = new SerializedObject(spring);
            so.FindProperty("profileOverride").objectReferenceValue = MixamoSkirtProfile();
            so.ApplyModifiedPropertiesWithoutUndo();
            var cam = Camera.main;
            cam.fieldOfView = 35f;
            return "ok";
        }

        /// <summary>В Play: скорость ходьбы и положение на круге (героиня идёт, камера следует, 38°/45°)</summary>
        public static string SpringStep(float speed, float angleDeg)
        {
            var root = GameObject.Find("PROBE_HeroineV2");
            var anim = root.GetComponentInChildren<Animator>();
            anim.SetFloat("Speed", speed);
            const float R = 3f;
            float a = angleDeg * Mathf.Deg2Rad;
            root.transform.position = new Vector3(Mathf.Cos(a) * R, 0, Mathf.Sin(a) * R);
            root.transform.rotation = Quaternion.LookRotation(new Vector3(Mathf.Sin(a), 0, -Mathf.Cos(a)));
            return $"pos {root.transform.position}";
        }

        /// <summary>Профиль юбки по правилам одежды (§9.1): ведение передних цепочек бедром, капсулы ног по реальной ноге</summary>
        public static string ApplySkirtRules()
        {
            var p = MixamoSkirtProfile();
            p.bonePrefix = "skirt_";
            p.followBones = "mixamorig:LeftUpLeg,mixamorig:RightUpLeg";
            p.followStrength = 1f; p.followSpread = 1f; p.followOnlyTowardChain = true; // колено вперёд — перед юбки за ним
            p.childHangDown = 0.5f;                       // ниже колена подол свисает, а не торчит
            p.stiffness = 0.25f; p.rootStiffnessMultiplier = 2f; p.damping = 0.2f; p.gravity = 3f;
            p.inertia = 0.25f; p.maxAngle = 70f; p.hangDown = 0f;
            p.clothThickness = 0.03f; p.hipsRadius = 0f; p.thighRadius = 0.085f; p.shinRadius = 0.06f; p.armRadius = 0f;
            EditorUtility.SetDirty(p); AssetDatabase.SaveAssets();
            return "rules";
        }

        /// <summary>В Play: героиня идёт вперёд клипом ходьбы (Walk_Loop или замена из UAL1), камера едет за ней</summary>
        public static string SpringWalk(string clipName, float speed, float headingDeg)
        {
            var root = GameObject.Find("PROBE_HeroineV2");
            var a = root.GetComponentInChildren<Animator>();
            var src = (a.runtimeAnimatorController as AnimatorOverrideController)?.runtimeAnimatorController ?? a.runtimeAnimatorController;
            var o = new AnimatorOverrideController(src);
            if (clipName != "Walk_Loop")
            {
                var clip = AssetDatabase.LoadAllAssetsAtPath("Assets/ThirdParty/Quaternius/UniversalAnimationLibrary/UAL1_Standard.fbx")
                    .OfType<AnimationClip>().First(c => c.name == clipName);
                var list = new List<KeyValuePair<AnimationClip, AnimationClip>>();
                o.GetOverrides(list);
                for (int i = 0; i < list.Count; i++)
                    if (list[i].Key.name == "Walk_Loop") list[i] = new KeyValuePair<AnimationClip, AnimationClip>(list[i].Key, clip);
                o.ApplyOverrides(list);
            }
            a.runtimeAnimatorController = o;
            a.SetInteger("State", 2); a.SetFloat("Speed", speed);
            Vector3 dir = Quaternion.Euler(0, headingDeg, 0) * Vector3.forward;
            root.transform.position = -dir * 12f;
            var fwd = a.bodyRotation * Vector3.forward; fwd.y = 0;
            root.transform.rotation = Quaternion.FromToRotation(fwd.normalized, dir) * root.transform.rotation;
            var rb = root.GetComponent<Rigidbody>(); if (rb == null) rb = root.AddComponent<Rigidbody>(); // `??` с объектами Unity не работает
            rb.useGravity = false; rb.constraints = RigidbodyConstraints.FreezeRotation | RigidbodyConstraints.FreezePositionY;
            rb.linearVelocity = dir * speed;
            return $"walk {clipName}";
        }

        public static string SpringShot(string file, float dist = 4f)
        {
            var root = GameObject.Find("PROBE_HeroineV2");
            var cam = Camera.main;
            var camRot = Quaternion.Euler(38f, 45f, 0f);
            cam.transform.SetPositionAndRotation(root.transform.position + Vector3.up * 1.4f + camRot * new Vector3(0, 0, -dist), camRot);
            var rt = new RenderTexture(960, 960, 24) { antiAliasing = 4 };
            cam.targetTexture = rt; cam.Render(); RenderTexture.active = rt;
            var tex = new Texture2D(960, 960, TextureFormat.RGB24, false); tex.ReadPixels(new Rect(0, 0, 960, 960), 0, 0); tex.Apply();
            File.WriteAllBytes(file, tex.EncodeToPNG());
            RenderTexture.active = null; cam.targetTexture = null; Object.DestroyImmediate(rt); Object.DestroyImmediate(tex);
            var spring = root.GetComponent<StealthCastle.Isometric3D.Player.ClothSpring3D>();
            return $"maxDev {spring.MaxDeviation:0.0}";
        }
    }
}
