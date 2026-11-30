using System.Text;
using StealthCastle.Isometric3D.Player;
using UnityEngine;

namespace StealthCastle.Isometric3D.Testing
{
    /// <summary>
    /// Стенд ткани: модель с ClothSpring3D сама проходит программу «стоит → идёт → бежит → резкая остановка →
    /// идёт по кругу» по ровному месту, без игрока и сцены вокруг. Пишет по каждому этапу наибольшее и среднее
    /// отклонение костей ткани от покоя — по числам видно, болтается ли плащ, успокаивается ли, не жёсткий ли
    /// </summary>
    public class ClothSpringLab3D : MonoBehaviour
    {
        [System.Serializable]
        public struct Phase
        {
            public string name;
            public float seconds;
            public float speed;      // м/с
            public float turnRate;   // °/с
            public int animState;    // CharacterAnimDriver3D.Idle / Walk / Run
        }

        public Phase[] program =
        {
            new Phase { name = "стоит", seconds = 1.5f, speed = 0f, animState = CharacterAnimDriver3D.Idle },
            new Phase { name = "идёт", seconds = 3f, speed = 2.5f, animState = CharacterAnimDriver3D.Walk },
            new Phase { name = "бежит", seconds = 2.5f, speed = 4.5f, animState = CharacterAnimDriver3D.Run },
            new Phase { name = "остановка", seconds = 2.5f, speed = 0f, animState = CharacterAnimDriver3D.Idle },
            new Phase { name = "по кругу", seconds = 4f, speed = 2.5f, turnRate = 90f, animState = CharacterAnimDriver3D.Walk },
            new Phase { name = "крадётся", seconds = 3f, speed = 1.2f, animState = CharacterAnimDriver3D.Sneak },
            new Phase { name = "сидит", seconds = 2f, speed = 0f, animState = CharacterAnimDriver3D.CrouchIdle },
        };

        public string Report { get; private set; } = "";
        public bool Done { get; private set; }
        public int PhaseIndex => phase;

        private ClothSpring3D cloth;
        private CharacterAnimDriver3D driver;
        private int phase;
        private float phaseTime, maxDev, sumDev;
        private int frames;
        private readonly StringBuilder sb = new StringBuilder();

        // Ноги из-под юбки: насколько колено / голень / щиколотка (с толщиной ноги) выходят за поверхность юбки,
        // заданную суставами её костей (skirt_*), в пределах высоты юбки, спереди и по бокам (сзади — плащ).
        // > 0 — нога видна сквозь ткань
        [Tooltip("Толщина ноги для проверки «нога из-под юбки», м")]
        public float legRadius = 0.06f;
        private Transform[][] skirtChains;
        private SkinnedMeshRenderer skin;
        private Mesh baked;
        private readonly System.Collections.Generic.List<Vector3> bakedVerts = new System.Collections.Generic.List<Vector3>();
        private int[] skirtVerts;
        private Transform hips;
        private Transform[] legPoints;
        private float maxPoke, pokeFrames;
        public string WorstInfo { get; private set; } = "";

        private void Start()
        {
            cloth = GetComponent<ClothSpring3D>();
            driver = GetComponent<CharacterAnimDriver3D>();
            var chains = new System.Collections.Generic.List<Transform[]>();
            for (int c = 0; ; c++)
            {
                var b0 = FindDeep(transform, $"skirt_{c}_0");
                if (b0 == null) break;
                var list = new System.Collections.Generic.List<Transform>();
                for (var t = b0; t != null; t = t.childCount > 0 ? FirstSkirtChild(t) : null) list.Add(t);
                chains.Add(list.ToArray());
            }
            skirtChains = chains.ToArray();
            skin = GetComponentInChildren<SkinnedMeshRenderer>();
            if (skin != null && skirtChains.Length > 0)
            {
                baked = new Mesh();
                var bw = skin.sharedMesh.boneWeights;
                var isSkirt = new bool[skin.bones.Length];
                for (int i = 0; i < skin.bones.Length; i++) isSkirt[i] = skin.bones[i] != null && skin.bones[i].name.StartsWith("skirt_");
                var list = new System.Collections.Generic.List<int>();
                for (int v = 0; v < bw.Length; v++)
                {
                    var w = bw[v];
                    float sw = (isSkirt[w.boneIndex0] ? w.weight0 : 0) + (isSkirt[w.boneIndex1] ? w.weight1 : 0)
                             + (isSkirt[w.boneIndex2] ? w.weight2 : 0) + (isSkirt[w.boneIndex3] ? w.weight3 : 0);
                    if (sw > 0.3f) list.Add(v);
                }
                skirtVerts = list.ToArray();
            }
            var anim = GetComponentInChildren<Animator>();
            if (anim != null && anim.isHuman)
            {
                hips = anim.GetBoneTransform(HumanBodyBones.Hips);
                legPoints = new[] { anim.GetBoneTransform(HumanBodyBones.LeftLowerLeg), anim.GetBoneTransform(HumanBodyBones.RightLowerLeg),
                    anim.GetBoneTransform(HumanBodyBones.LeftFoot), anim.GetBoneTransform(HumanBodyBones.RightFoot) };
            }
        }

        private void Update()
        {
            if (Done) return;
            var ph = program[phase];
            if (driver != null) driver.TestState = ph.animState;
            transform.Rotate(0f, ph.turnRate * Time.deltaTime, 0f);
            transform.position += transform.forward * (ph.speed * Time.deltaTime);
            phaseTime += Time.deltaTime;
            if (phaseTime >= ph.seconds) NextPhase();
        }

        private void LateUpdate()
        {
            if (Done || cloth == null) return;
            float poke = LegPoke();
            maxPoke = Mathf.Max(maxPoke, poke);
            if (poke > 0.005f) pokeFrames++;
            float dev = cloth.MaxDeviation;
            maxDev = Mathf.Max(maxDev, dev);
            sumDev += dev;
            frames++;
        }

        private static Transform FirstSkirtChild(Transform t)
        {
            for (int i = 0; i < t.childCount; i++) if (t.GetChild(i).name.StartsWith("skirt_")) return t.GetChild(i);
            return null;
        }

        private static Transform FindDeep(Transform root, string name)
        {
            foreach (var t in root.GetComponentsInChildren<Transform>(true)) if (t.name == name) return t;
            return null;
        }

        /// <summary>
        /// Сильнее всего выступающая из-под юбки точка ноги в этом кадре, м (0 — всё под тканью). Юбка — настоящая
        /// деформированная сетка (BakeMesh): вершины с весом костей юбки; радиус юбки у точки ноги — наибольшее
        /// удаление вершин юбки от оси таза в том же секторе (±12°) и на той же высоте (±4 см)
        /// </summary>
        private float LegPoke()
        {
            if (skin == null || hips == null || legPoints == null || skirtVerts == null || skirtVerts.Length == 0) return 0f;
            skin.BakeMesh(baked, true);
            baked.GetVertices(bakedVerts);
            var m = skin.transform.localToWorldMatrix;
            Vector3 c = hips.position;
            float worst = 0f;
            foreach (var lp in legPoints)
            {
                if (lp == null) continue;
                foreach (var pt in new[] { lp.position, lp.childCount > 0 ? (lp.position + lp.GetChild(0).position) * 0.5f : lp.position })
                {
                    Vector3 d = pt - c; d.y = 0f;
                    if (Vector3.Dot(d, transform.forward) < 0f) continue; // Позади тела — под плащом, не видно
                    float ang = Mathf.Atan2(d.x, d.z) * Mathf.Rad2Deg;
                    float skirtR = -1f;
                    foreach (int vi in skirtVerts)
                    {
                        Vector3 w = m.MultiplyPoint3x4(bakedVerts[vi]);
                        if (Mathf.Abs(w.y - pt.y) > 0.04f) continue;
                        Vector3 q = w - c; q.y = 0f;
                        if (Mathf.Abs(Mathf.DeltaAngle(Mathf.Atan2(q.x, q.z) * Mathf.Rad2Deg, ang)) > 12f) continue;
                        skirtR = Mathf.Max(skirtR, q.magnitude);
                    }
                    if (skirtR < 0f) continue; // Ниже подола или выше пояса — ноге и положено быть видной
                    float pk = d.magnitude + legRadius - skirtR;
                    if (pk > worst) { worst = pk; WorstInfo = $"{lp.name} h {pt.y:0.00}, d {d.magnitude:0.00}, юбка {skirtR:0.00}"; }
                }
            }
            return worst;
        }

        private void NextPhase()
        {
            var ph = program[phase];
            sb.Append($"{ph.name}: макс {maxDev:0}°, ср {(frames > 0 ? sumDev / frames : 0):0}°");
            if (skirtChains.Length > 0) sb.Append($", нога из-под юбки до {maxPoke * 100:0.0} см в {(frames > 0 ? pokeFrames / frames * 100 : 0):0}% кадров");
            sb.Append("; ");
            maxDev = sumDev = 0f; frames = 0; phaseTime = 0f; maxPoke = 0f; pokeFrames = 0;
            phase++;
            if (phase >= program.Length)
            {
                Done = true;
                Report = sb.ToString();
                if (driver != null) driver.TestState = -1;
                Debug.Log("[ClothSpringLab3D] " + Report);
            }
        }
    }
}
