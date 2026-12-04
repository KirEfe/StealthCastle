using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Пружинные кости ткани: цепочки костей с префиксом из профиля (плащ) отстают при движении, качаются,
    /// висят под тягой вниз и не проходят сквозь таз, ноги и руки. Кости не входят в Humanoid — аниматор их не трогает,
    /// каждый кадр (после анимации) их поворачивает этот компонент. Все настройки — в ClothSpringProfile3D
    /// </summary>
    public class ClothSpring3D : MonoBehaviour
    {
        [SerializeField] private ClothSpringProfile3D profileOverride;

        public ClothSpringProfile3D Profile => profileOverride != null ? profileOverride : ClothSpringProfile3D.Default;

        /// <summary>Профиль пружины от вещи (HeroineOutfit3D): задать до Start</summary>
        public void SetProfile(ClothSpringProfile3D profile) => profileOverride = profile;

        /// <summary>Наибольшее отклонение кости ткани от покоя в этом кадре, ° (для стенда)</summary>
        public float MaxDeviation { get; private set; }

        private class Bone
        {
            public Transform transform;
            public Quaternion restLocal;
            public Vector3 axis;   // Направление к концу кости в её осях
            public float length;
            public Vector3 tip, prevTip;
            public bool isRoot;
            public Quaternion parentRel0; // Поворот родителя цепочки относительно героини в первом кадре (стоит прямо)
            public List<Driver> drivers;  // Кости тела, которые ведут корень цепочки
            public Vector3 chainDirLocal;  // Куда смотрит цепочка в осях героини (по горизонтали)
            public Vector3 restDirChar0;   // Направление кости в осях героини в первом кадре (стоит): её наклон к земле
        }

        /// <summary>Ведущая кость: её поворот от позы привязки (относительно родителя цепочки) повторяет корень цепочки</summary>
        private class Driver
        {
            public Transform bone;
            public float weight;
            public Quaternion relBind;       // Поворот кости относительно родителя цепочки в позе привязки
            public Vector3 tipInParentBind;  // Вектор кости (до её дочерней) в осях родителя цепочки в позе привязки
        }

        private readonly List<Bone> bones = new List<Bone>();
        private readonly List<(Transform a, Transform b, int kind)> colliders = new List<(Transform, Transform, int)>();
        private Vector3 lastRootPosition;
        private bool ready;

        private void Start()
        {
            var animator = GetComponentInChildren<Animator>();
            string prefix = Profile.bonePrefix;
            foreach (var t in GetComponentsInChildren<Transform>(true))
            {
                if (!t.name.StartsWith(prefix) || (t.parent != null && t.parent.name.StartsWith(prefix))) continue;
                // Корень цепочки: дальше вниз по детям с тем же префиксом
                for (var cur = t; cur != null; cur = FirstChild(cur, prefix))
                {
                    var child = FirstChild(cur, prefix);
                    var bone = new Bone { transform = cur, restLocal = cur.localRotation, isRoot = cur == t };
                    Vector3 tailLocal;
                    if (child != null) tailLocal = child.localPosition;
                    else
                    {
                        // Последняя кость: длина и направление — как у предыдущей
                        var prev = bones.Count > 0 ? bones[bones.Count - 1] : null;
                        tailLocal = prev != null ? prev.axis * prev.length : Vector3.down * 0.3f;
                    }
                    bone.length = tailLocal.magnitude;
                    bone.axis = bone.length > 1e-5f ? tailLocal / bone.length : Vector3.down;
                    bones.Add(bone);
                }
            }
            if (animator != null && animator.isHuman)
            {
                colliders.Add((animator.GetBoneTransform(HumanBodyBones.Hips), null, 0));
                foreach (var (up, low, foot) in new[] {
                    (HumanBodyBones.LeftUpperLeg, HumanBodyBones.LeftLowerLeg, HumanBodyBones.LeftFoot),
                    (HumanBodyBones.RightUpperLeg, HumanBodyBones.RightLowerLeg, HumanBodyBones.RightFoot) })
                {
                    colliders.Add((animator.GetBoneTransform(up), animator.GetBoneTransform(low), 1));
                    colliders.Add((animator.GetBoneTransform(low), animator.GetBoneTransform(foot), 2));
                }
                foreach (var (up, low, hand) in new[] {
                    (HumanBodyBones.LeftUpperArm, HumanBodyBones.LeftLowerArm, HumanBodyBones.LeftHand),
                    (HumanBodyBones.RightUpperArm, HumanBodyBones.RightLowerArm, HumanBodyBones.RightHand) })
                {
                    colliders.Add((animator.GetBoneTransform(up), animator.GetBoneTransform(low), 3));
                    colliders.Add((animator.GetBoneTransform(low), animator.GetBoneTransform(hand), 3));
                }
                colliders.RemoveAll(c => c.a == null);
            }
            SetupDrivers();
            ResetPose();
            ready = bones.Count > 0;
        }

        private void SetupDrivers()
        {
            var p = Profile;
            if (string.IsNullOrWhiteSpace(p.followBones)) return;
            // Сеток может быть несколько (героиня v2: тело и вещи) — поза кости берётся из той, где кость есть
            var skins = GetComponentsInChildren<SkinnedMeshRenderer>();
            var all = GetComponentsInChildren<Transform>(true);
            // Поза привязки (как сетка смоделирована) — из bindposes скина; кость не в скине — текущая
            Matrix4x4 Bind(Transform t)
            {
                foreach (var smr in skins)
                {
                    if (smr.sharedMesh == null) continue;
                    int i = System.Array.IndexOf(smr.bones, t);
                    if (i >= 0 && i < smr.sharedMesh.bindposes.Length)
                        return smr.transform.localToWorldMatrix * smr.sharedMesh.bindposes[i].inverse;
                }
                return t.localToWorldMatrix;
            }
            var names = p.followBones.Split(',');
            foreach (var b in bones)
            {
                if (!b.isRoot || b.transform.parent == null) continue;
                var parent = b.transform.parent;
                Quaternion parentBind = Bind(parent).rotation;
                Vector3 tip = b.transform.position + b.transform.rotation * b.axis * b.length;
                Vector3 chainH = transform.InverseTransformDirection(tip - parent.position); chainH.y = 0f;
                b.chainDirLocal = chainH.normalized;
                b.drivers = new List<Driver>();
                foreach (var raw in names)
                {
                    string n = raw.Trim();
                    var bone = System.Array.Find(all, t => t.name == n);
                    if (bone == null) continue;
                    Vector3 sideH = transform.InverseTransformDirection(bone.position - parent.position); sideH.y = 0f;
                    float w = Mathf.Clamp01(Vector3.Dot(b.chainDirLocal, sideH.normalized) * (1f - p.followSpread) + p.followSpread);
                    if (w <= 0f) continue;
                    // Дочерняя кость — самая дальняя (колено у бедра, локоть у плеча)
                    Transform child = null; float far = 0f;
                    for (int i = 0; i < bone.childCount; i++)
                    {
                        float d = (bone.GetChild(i).position - bone.position).sqrMagnitude;
                        if (d > far) { far = d; child = bone.GetChild(i); }
                    }
                    Matrix4x4 boneBind = Bind(bone);
                    Vector3 tipVec = child != null ? (Vector3)(Bind(child).GetColumn(3) - boneBind.GetColumn(3)) : Vector3.down * 0.3f;
                    b.drivers.Add(new Driver
                    {
                        bone = bone, weight = w,
                        relBind = Quaternion.Inverse(parentBind) * boneBind.rotation,
                        tipInParentBind = Quaternion.Inverse(parentBind) * tipVec,
                    });
                }
            }
        }

        /// <summary>Поворот корня цепочки вслед за ведущими костями: берётся та, что отклоняет сильнее</summary>
        private Quaternion FollowRotation(Bone b, ClothSpringProfile3D p)
        {
            if (b.drivers == null || b.drivers.Count == 0 || p.followStrength <= 0f) return Quaternion.identity;
            var parent = b.transform.parent;
            Quaternion best = Quaternion.identity; float bestAngle = 0f;
            foreach (var d in b.drivers)
            {
                Quaternion relNow = Quaternion.Inverse(parent.rotation) * d.bone.rotation;
                Quaternion world = parent.rotation * (relNow * Quaternion.Inverse(d.relBind)) * Quaternion.Inverse(parent.rotation);
                float frac = d.weight * p.followStrength;
                if (p.followOnlyTowardChain)
                {
                    Vector3 tipBind = parent.rotation * d.tipInParentBind;
                    Vector3 move = world * tipBind - tipBind; move.y = 0f;
                    Vector3 chainW = transform.TransformDirection(b.chainDirLocal);
                    frac *= Mathf.Clamp01(Vector3.Dot(move.normalized, chainW)) * Mathf.Clamp01(move.magnitude / 0.05f);
                }
                float angle = Quaternion.Angle(Quaternion.identity, world) * frac;
                if (angle > bestAngle) { bestAngle = angle; best = Quaternion.Slerp(Quaternion.identity, world, frac); }
            }
            return best;
        }

        private static Transform FirstChild(Transform t, string prefix)
        {
            for (int i = 0; i < t.childCount; i++)
                if (t.GetChild(i).name.StartsWith(prefix)) return t.GetChild(i);
            return null;
        }

        /// <summary>Ткань — в позу покоя (после телепорта)</summary>
        public void ResetPose()
        {
            restClearance = null;
            foreach (var b in bones)
            {
                b.transform.localRotation = b.restLocal;
                b.tip = b.prevTip = b.transform.position + b.transform.rotation * b.axis * b.length;
            }
            lastRootPosition = transform.position;
        }

        private void LateUpdate()
        {
            if (!ready) return;
            var p = Profile;
            float dt = Mathf.Min(Time.deltaTime, 1f / 30f);
            if (dt <= 0f) return;
            Vector3 rootMove = transform.position - lastRootPosition;
            lastRootPosition = transform.position;
            if (rootMove.magnitude > p.resetDistance) { ResetPose(); return; }

            float frames = dt * 60f; // Профиль задан «за кадр при 60 к/с»
            float keep = Mathf.Pow(1f - p.damping, frames);
            Vector3 gravityStep = Vector3.down * (p.gravity * dt * dt);
            // Часть перемещения героини ткань повторяет сразу: иначе при беге она отстаёт «шлейфом» на метры
            Vector3 carry = rootMove * (1f - p.inertia);

            // Первый кадр после анимации: как далеко от тела висит ткань в покое — ближе этого тело её не толкает
            // (иначе «толстые» ноги из профиля раздувают юбку колоколом, даже когда героиня стоит)
            if (restClearance == null) MeasureRestClearance();

            MaxDeviation = 0f;
            for (int bi = 0; bi < bones.Count; bi++)
            {
                var b = bones[bi];
                b.transform.localRotation = b.restLocal;
                Vector3 head = b.transform.position;
                Vector3 boneDir = b.transform.rotation * b.axis; // Куда кость смотрит сейчас (в позе покоя)
                Vector3 restDir = boneDir;
                // Тело наклонилось (присела, нагнулась) — корень цепочки возвращается к отвесу на долю hangDown;
                // форма ткани (расширение, полы по бокам) сохраняется, дети цепочки идут за корнем
                if (p.hangDown > 0f && b.isRoot && b.transform.parent != null)
                {
                    Quaternion rel = Quaternion.Inverse(transform.rotation) * b.transform.parent.rotation;
                    Quaternion delta = transform.rotation * (rel * Quaternion.Inverse(b.parentRel0)) * Quaternion.Inverse(transform.rotation);
                    Quaternion lean = Quaternion.FromToRotation(delta * Vector3.up, Vector3.up);
                    restDir = Quaternion.Slerp(Quaternion.identity, lean, p.hangDown) * restDir;
                }
                // Корень идёт за ведущей костью тела (колено, плечо); нижние кости свисают к земле
                if (b.isRoot) restDir = FollowRotation(b, p) * restDir;
                else if (p.childHangDown > 0f) restDir = Vector3.Slerp(restDir, transform.rotation * b.restDirChar0, p.childHangDown);
                Vector3 restTip = head + restDir * b.length;

                Vector3 velocity = (b.tip - b.prevTip) * keep;
                b.prevTip = b.tip + carry;
                Vector3 tip = b.tip + carry + velocity + gravityStep;
                float stiff = Mathf.Clamp01(p.stiffness * (b.isRoot ? p.rootStiffnessMultiplier : 1f));
                tip += (restTip - tip) * (1f - Mathf.Pow(1f - stiff, frames));

                tip = Collide(tip, p, bi);
                Vector3 dir = tip - head;
                if (dir.sqrMagnitude < 1e-8f) dir = restDir;
                dir.Normalize();
                float angle = Vector3.Angle(restDir, dir);
                if (angle > p.maxAngle) dir = Vector3.Slerp(restDir, dir, p.maxAngle / angle);
                MaxDeviation = Mathf.Max(MaxDeviation, Mathf.Min(angle, p.maxAngle));
                b.tip = head + dir * b.length;
                b.transform.rotation = Quaternion.FromToRotation(boneDir, dir) * b.transform.rotation;
            }
        }

        private float[,] restClearance;

        private static Vector3 Closest(Transform a, Transform b, Vector3 point)
        {
            if (b == null) return a.position;
            Vector3 ab = b.position - a.position;
            float t = Mathf.Clamp01(Vector3.Dot(point - a.position, ab) / Mathf.Max(ab.sqrMagnitude, 1e-6f));
            return a.position + ab * t;
        }

        private void MeasureRestClearance()
        {
            restClearance = new float[bones.Count, colliders.Count];
            for (int bi = 0; bi < bones.Count; bi++)
            {
                var bt = bones[bi].transform;
                bt.localRotation = bones[bi].restLocal;
                Vector3 restTip = bt.position + bt.rotation * bones[bi].axis * bones[bi].length;
                if (bt.parent != null) bones[bi].parentRel0 = Quaternion.Inverse(transform.rotation) * bt.parent.rotation;
                bones[bi].restDirChar0 = Quaternion.Inverse(transform.rotation) * (bt.rotation * bones[bi].axis);
                for (int ci = 0; ci < colliders.Count; ci++)
                    restClearance[bi, ci] = (restTip - Closest(colliders[ci].a, colliders[ci].b, restTip)).magnitude;
            }
        }

        private Vector3 Collide(Vector3 point, ClothSpringProfile3D p, int boneIndex)
        {
            for (int ci = 0; ci < colliders.Count; ci++)
            {
                var (a, b, kind) = colliders[ci];
                float bodyRadius = kind == 0 ? p.hipsRadius : kind == 1 ? p.thighRadius : kind == 2 ? p.shinRadius : p.armRadius;
                if (bodyRadius <= 0f) continue; // 0 в профиле — эта часть тела ткань не толкает
                float radius = Mathf.Min(bodyRadius + p.clothThickness, restClearance[boneIndex, ci] - 0.005f);
                if (radius <= 0f) continue;
                Vector3 closest = Closest(a, b, point);
                Vector3 d = point - closest;
                float dist = d.magnitude;
                if (dist < radius) point = closest + (dist > 1e-5f ? d / dist : -transform.forward) * radius;
            }
            return point;
        }
    }
}
