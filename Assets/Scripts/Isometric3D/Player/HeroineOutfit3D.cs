using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Сборка одежды героини v2 (07_PIPELINE §9.1, требования к коду 3–6). Стоит на корне модели, тело (FBX с аниматором)
    /// — дочернее. Надеть вещь = создать её SkinnedMeshRenderer и привязать кости к костям тела по имени; свои кости вещи
    /// (cloak_*, skirt_*, hat_*, bag_0) переезжают к телу под кость-родителя с тем же именем. Снять = удалить.
    /// После каждой смены пересчитываются спрятанные зоны тела и вариант волос; пружины ткани создаются от вещи.
    /// Комплект и все настройки — в ассетах Outfit / OutfitItem
    /// </summary>
    public class HeroineOutfit3D : MonoBehaviour
    {
        [Tooltip("Комплект: тело, волосы, стартовые вещи")]
        [SerializeField] private Outfit outfit;
        [Tooltip("Сетка тела (зоны — подсетки, по имени материала зоны)")]
        [SerializeField] private SkinnedMeshRenderer body;
        [Tooltip("Витрина: вещи LOD0 (инвентарь, смена одежды), а не игровые")]
        [SerializeField] private bool showcase;

        private const string OutlineName = "Outline (контур)";
        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");

        private class Worn
        {
            public OutfitItem item;
            public SkinnedMeshRenderer renderer;
            public SkinnedMeshRenderer outline;
            public readonly List<ClothSpring3D> springs = new List<ClothSpring3D>();
        }

        private readonly Dictionary<OutfitSlot, Worn> worn = new Dictionary<OutfitSlot, Worn>();
        private readonly Dictionary<string, Transform> skeleton = new Dictionary<string, Transform>();
        // Свои кости вещей, перенесённые на тело: корень ветки → вещи, чьи сетки на ней висят
        private readonly Dictionary<Transform, HashSet<Worn>> extraBones = new Dictionary<Transform, HashSet<Worn>>();
        private string[] zoneNames;
        private SkinnedMeshRenderer bodyOutline;
        private Transform skeletonRoot;
        private Transform holder;
        private bool built;

        public Outfit Outfit => outfit;
        public bool Showcase => showcase;

        /// <summary>Вещь в слоте (null — пусто)</summary>
        public OutfitItem Get(OutfitSlot slot) => worn.TryGetValue(slot, out var w) ? w.item : null;

        private void Awake() => Build();

        /// <summary>Одеть стартовый комплект (повторный вызов — ничего не делает)</summary>
        public void Build()
        {
            if (built || outfit == null || body == null) return;
            built = true;
            var animator = GetComponentInChildren<Animator>();
            skeletonRoot = animator != null ? animator.transform : body.transform.parent;
            foreach (var t in skeletonRoot.GetComponentsInChildren<Transform>(true))
                if (!skeleton.ContainsKey(t.name)) skeleton[t.name] = t;
            // Имена зон — с материалов FBX тела (до первой замены): порядок подсеток в FBX не тот, что в Blender
            var mats = body.sharedMaterials;
            zoneNames = new string[mats.Length];
            for (int i = 0; i < mats.Length; i++) zoneNames[i] = mats[i] != null ? mats[i].name : "";
            if (outfit.outline != null) bodyOutline = MakeOutline(body);
            foreach (var item in outfit.items) if (item != null) Put(item);
            Refresh();
        }

        /// <summary>Надеть вещь: в её слоте прежняя снимается</summary>
        public void Wear(OutfitItem item)
        {
            if (item == null) return;
            Build();
            Put(item);
            Refresh();
        }

        /// <summary>Снять вещь из слота</summary>
        public void TakeOff(OutfitSlot slot)
        {
            Build();
            Remove(slot);
            Refresh();
        }

        /// <summary>Витрина (LOD0) или игра (LOD1): всё надетое пересоздаётся</summary>
        public void SetShowcase(bool on)
        {
            Build();
            if (showcase == on) return;
            showcase = on;
            var items = new List<OutfitItem>();
            foreach (var w in worn.Values) items.Add(w.item);
            foreach (var item in items) Put(item);
            Refresh();
        }

        private void Put(OutfitItem item)
        {
            Remove(item.slot);
            var model = showcase && item.showcaseModel != null ? item.showcaseModel : item.model;
            if (model == null) { Debug.LogWarning($"[HeroineOutfit3D] {item.name}: нет модели"); return; }
            if (holder == null)
            {
                // Неактивный держатель: у копии FBX не просыпаются ни аниматор, ни скрипты
                holder = new GameObject("OutfitHolder").transform;
                holder.gameObject.SetActive(false);
                holder.SetParent(transform, false);
            }
            var copy = Instantiate(model, holder);
            var smr = copy.GetComponentInChildren<SkinnedMeshRenderer>(true);
            if (smr == null) { Destroy(copy); Debug.LogWarning($"[HeroineOutfit3D] {item.name}: в модели нет SkinnedMeshRenderer"); return; }
            var w = new Worn { item = item, renderer = smr };

            var bones = smr.bones;
            int missing = 0;
            for (int i = 0; i < bones.Length; i++)
            {
                if (bones[i] == null) continue;
                bones[i] = BodyBone(bones[i], w);
                if (bones[i] == null) missing++;
            }
            if (missing > 0) Debug.LogWarning($"[HeroineOutfit3D] {item.name}: не найдено костей на теле {missing}");
            smr.bones = bones;
            smr.rootBone = smr.rootBone != null ? BodyBone(smr.rootBone, w) : body.rootBone;
            if (smr.rootBone == null) smr.rootBone = body.rootBone;

            smr.name = item.name;
            // Поза объекта сетки относительно корня FBX — как в файле вещи (корень вещи = корень тела: выгрузка одна)
            smr.transform.SetParent(skeletonRoot, false);
            var mat = showcase && item.showcaseMaterial != null ? item.showcaseMaterial : item.material;
            if (mat != null)
            {
                var shared = smr.sharedMaterials;
                for (int i = 0; i < shared.Length; i++) shared[i] = mat;
                smr.sharedMaterials = shared;
            }
            if (item.tint != Color.white && mat != null && mat.HasProperty(BaseColorId))
            {
                // Перекраска без нового материала (06_ART §1): цвет материала × tint
                var block = new MaterialPropertyBlock();
                smr.GetPropertyBlock(block);
                block.SetColor(BaseColorId, mat.GetColor(BaseColorId) * item.tint);
                smr.SetPropertyBlock(block);
            }
            SetLayer(smr.gameObject);
            // Остаток копии (чужие кости, свой скелет) — прочь из героини сразу: Destroy отложен до конца кадра,
            // а пружины в Start ищут кости по имени среди детей
            copy.SetActive(false);
            copy.transform.SetParent(null, false);
            Destroy(copy);

            if (outfit.outline != null) w.outline = MakeOutline(smr);
            foreach (var profile in item.springs)
            {
                if (profile == null) continue;
                var spring = gameObject.AddComponent<ClothSpring3D>();
                spring.SetProfile(profile);
                w.springs.Add(spring);
            }
            worn[item.slot] = w;
        }

        /// <summary>Кость тела с тем же именем; своей кости вещи на теле нет — её ветка переезжает к родителю по имени</summary>
        private Transform BodyBone(Transform itemBone, Worn w)
        {
            if (skeleton.TryGetValue(itemBone.name, out var found))
            {
                foreach (var pair in extraBones)
                    if (found.IsChildOf(pair.Key)) { pair.Value.Add(w); break; }
                return found;
            }
            // Верх ветки своих костей: поднимаемся, пока родителя нет на теле
            var top = itemBone;
            while (top.parent != null && top.parent != holder && !skeleton.ContainsKey(top.parent.name)) top = top.parent;
            if (top.parent == null || top.parent == holder) return null;
            var parent = skeleton[top.parent.name];
            top.SetParent(parent, false); // поза кости относительно родителя — как в FBX (скелет общий)
            foreach (var t in top.GetComponentsInChildren<Transform>(true))
                if (!skeleton.ContainsKey(t.name)) skeleton[t.name] = t;
            extraBones[top] = new HashSet<Worn> { w };
            return skeleton.TryGetValue(itemBone.name, out found) ? found : null;
        }

        private void Remove(OutfitSlot slot)
        {
            if (!worn.TryGetValue(slot, out var w)) return;
            worn.Remove(slot);
            foreach (var spring in w.springs) if (spring != null) Destroy(spring);
            if (w.outline != null) Destroy(w.outline.gameObject);
            if (w.renderer != null) Destroy(w.renderer.gameObject);
            // Свои кости вещи, на которых больше никто не висит, уходят вместе с ней
            var drop = new List<Transform>();
            foreach (var pair in extraBones)
            {
                pair.Value.Remove(w);
                if (pair.Value.Count == 0) drop.Add(pair.Key);
            }
            foreach (var top in drop)
            {
                extraBones.Remove(top);
                foreach (var t in top.GetComponentsInChildren<Transform>(true)) skeleton.Remove(t.name);
                top.SetParent(null, false); // имена сразу свободны: Destroy — в конце кадра
                Destroy(top.gameObject);
            }
        }

        /// <summary>Волосы по шляпе, спрятанные зоны тела по вещам (требование к коду 4)</summary>
        private void Refresh()
        {
            bool hat = false;
            foreach (var w in worn.Values) hat |= w.item.hatHair;
            var hair = hat ? outfit.hairHat : outfit.hairFree;
            if (hair != null && Get(OutfitSlot.Hair) != hair) Put(hair);

            var hidden = new HashSet<string>();
            foreach (var w in worn.Values)
                if (w.item.hidesZones != null) foreach (var z in w.item.hidesZones) if (!string.IsNullOrEmpty(z)) hidden.Add(z);
            var mats = new Material[zoneNames.Length];
            var ink = bodyOutline != null ? new Material[zoneNames.Length] : null;
            var original = body.sharedMaterials;
            for (int i = 0; i < mats.Length; i++)
            {
                bool hide = false;
                foreach (var z in hidden) if (zoneNames[i].EndsWith(z)) { hide = true; break; }
                mats[i] = hide ? outfit.hiddenZoneMaterial : outfit.bodyMaterial != null ? outfit.bodyMaterial : original[i];
                if (ink != null) ink[i] = hide ? outfit.hiddenZoneMaterial : outfit.outline;
            }
            body.sharedMaterials = mats;
            if (bodyOutline != null) bodyOutline.sharedMaterials = ink;
        }

        /// <summary>Контур вещи (требование к коду 6): та же сетка на тех же костях, материал Outline3D — скиннится вместе с ней</summary>
        private SkinnedMeshRenderer MakeOutline(SkinnedMeshRenderer source)
        {
            var go = new GameObject(OutlineName);
            go.transform.SetParent(source.transform, false);
            var smr = go.AddComponent<SkinnedMeshRenderer>();
            smr.sharedMesh = source.sharedMesh;
            smr.bones = source.bones;
            smr.rootBone = source.rootBone;
            smr.localBounds = source.localBounds;
            smr.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            smr.receiveShadows = false;
            var mats = new Material[source.sharedMesh != null ? source.sharedMesh.subMeshCount : 1];
            for (int i = 0; i < mats.Length; i++) mats[i] = outfit.outline;
            smr.sharedMaterials = mats;
            SetLayer(go);
            return smr;
        }

        private void SetLayer(GameObject go)
        {
            foreach (var t in go.GetComponentsInChildren<Transform>(true)) t.gameObject.layer = gameObject.layer;
        }
    }
}
