using System.Collections;
using System.Collections.Generic;
using System.Text;
using StealthCastle.Isometric3D.Core;
using StealthCastle.Isometric3D.Player;
using UnityEngine;

namespace StealthCastle.Isometric3D.Testing
{
    /// <summary>
    /// Автопроверка анимаций движения без клавиатуры (запуск из редактора через eval в Play mode):
    /// 1) MeasureClips — родная скорость клипов «на месте»: модель играет клип стоя, меряется,
    ///    с какой скоростью опорная (нижняя) стопа уходит назад относительно корня. Это скорость,
    ///    при которой нога не скользит.
    /// 2) SlipTest — автопилот ведёт героиню в каждом режиме (медленно, шаг, бег) и меряет
    ///    скольжение опорной стопы по земле: 0 — нога стоит, как вкопанная; равно скорости тела — «лунная походка».
    /// Результат — в LastReport (и в лог), пока идёт — Busy.
    /// </summary>
    public class LocomotionLab3D : MonoBehaviour
    {
        public static string LastReport { get; private set; } = "";
        public static bool Busy { get; private set; }

        /// <summary>Родная скорость клипов: states — имена состояний контроллера модели (= имена клипов)</summary>
        public static void MeasureClips(GameObject modelPrefab, string[] states)
        {
            Create().StartCoroutine(Create().MeasureRoutine(modelPrefab, states));
        }

        /// <summary>Скольжение стоп героини в режимах медленно / шаг / бег; start — открытое место</summary>
        public static void SlipTest(Vector3 start, float secondsPerMode = 3f)
        {
            var lab = Create();
            lab.StartCoroutine(lab.SlipRoutine(start, secondsPerMode));
        }

        /// <summary>Родная скорость любых клипов: каждый по очереди подменяет клип состояния baseState</summary>
        public static void MeasureClipsOverride(GameObject modelPrefab, string baseState, AnimationClip[] clips)
        {
            var lab = Create();
            lab.StartCoroutine(lab.OverrideRoutine(modelPrefab, baseState, clips));
        }

        private IEnumerator OverrideRoutine(GameObject prefab, string baseState, AnimationClip[] clips)
        {
            Busy = true;
            var report = new StringBuilder($"override on {prefab.name}: ");
            foreach (var clip in clips)
            {
                var go = Instantiate(prefab, new Vector3(0f, 0f, -400f), Quaternion.identity);
                foreach (var driver in go.GetComponentsInChildren<CharacterAnimDriver3D>(true)) driver.enabled = false;
                var animator = go.GetComponentInChildren<Animator>();
                animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
                var aoc = new AnimatorOverrideController(animator.runtimeAnimatorController);
                var pairs = new List<KeyValuePair<AnimationClip, AnimationClip>>();
                aoc.GetOverrides(pairs);
                for (int i = 0; i < pairs.Count; i++)
                    if (pairs[i].Key.name == baseState) pairs[i] = new KeyValuePair<AnimationClip, AnimationClip>(pairs[i].Key, clip);
                aoc.ApplyOverrides(pairs);
                animator.runtimeAnimatorController = aoc;
                yield return null;
                animator.SetInteger("State", 99);
                animator.Play(baseState, 0, 0f);
                yield return new WaitForSeconds(0.3f);
                yield return Sweep(animator, go.transform, 2f);
                report.Append($"{clip.name}={sweepResult:0.00} ");
                Destroy(go);
            }
            Finish(report.ToString());
        }

        private static float sweepResult;

        /// <summary>Средняя скорость стопы, стоящей на земле, относительно корня за seconds → sweepResult</summary>
        private static IEnumerator Sweep(Animator animator, Transform root, float seconds)
        {
            var samples = new List<Sample>();
            float until = Time.time + seconds;
            while (Time.time < until)
            {
                yield return null;
                samples.Add(Take(animator, p => root.InverseTransformPoint(p)));
            }
            sweepResult = ContactSpeed(samples, Vector3.back); // Модель смотрит в +Z корня: опорная нога уходит назад
        }

        /// <summary>Кадр: позиции обеих стоп (в нужной системе координат) и высоты над миром</summary>
        private struct Sample
        {
            public Vector3 left, right;
            public float leftY, rightY, dt;
        }

        private static Sample Take(Animator animator, System.Func<Vector3, Vector3> space)
        {
            var l = animator.GetBoneTransform(HumanBodyBones.LeftFoot).position;
            var r = animator.GetBoneTransform(HumanBodyBones.RightFoot).position;
            return new Sample { left = space(l), right = space(r), leftY = l.y, rightY = r.y, dt = Time.deltaTime };
        }

        /// <summary>
        /// Средняя скорость стопы вдоль оси axis, пока стопа стоит на земле: высота не выше минимальной + 2 см
        /// и почти без вертикального движения (без касания пяткой и отрыва носка). Со знаком: махи и шумы
        /// гасят друг друга, а не накапливаются. Для клипа «на месте» axis = назад — это его родная скорость;
        /// для бегущей героини axis = направление движения — это скольжение (+ нога тащится, − перебирает)
        /// </summary>
        private static float ContactSpeed(List<Sample> samples, Vector3 axis)
        {
            float minL = float.MaxValue, minR = float.MaxValue;
            foreach (var s in samples) { minL = Mathf.Min(minL, s.leftY); minR = Mathf.Min(minR, s.rightY); }
            return ContactSpeed(samples, axis, minL, minR);
        }

        /// <summary>То же с заданной высотой земли (по всей записи, а не по куску: в коротком куске «земля» — нога в махе)</summary>
        private static float ContactSpeed(List<Sample> samples, Vector3 axis, float minL, float minR)
        {
            const float contact = 0.02f, maxVertical = 0.25f;
            axis.y = 0f;
            axis.Normalize();
            float dist = 0f, time = 0f;
            for (int i = 1; i < samples.Count; i++)
            {
                var a = samples[i - 1];
                var b = samples[i];
                if (b.dt <= 0f) continue;
                if (a.leftY <= minL + contact && b.leftY <= minL + contact && Mathf.Abs(b.leftY - a.leftY) / b.dt < maxVertical)
                { dist += Vector3.Dot(b.left - a.left, axis); time += b.dt; }
                if (a.rightY <= minR + contact && b.rightY <= minR + contact && Mathf.Abs(b.rightY - a.rightY) / b.dt < maxVertical)
                { dist += Vector3.Dot(b.right - a.right, axis); time += b.dt; }
            }
            return time > 0f ? dist / time : 0f;
        }

        /// <summary>
        /// Скольжение стоп у живого монстра или стража (ИИ ведёт сам: патруль, проверка, погоня).
        /// Считается только время, когда он движется быстрее 0,3 м/с; ось — его фактическое направление
        /// </summary>
        public static void AgentSlipTest(Enemies.EnemyAI3D agent, float seconds, string label)
        {
            var lab = Create();
            lab.StartCoroutine(lab.AgentRoutine(agent, seconds, label));
        }

        private IEnumerator AgentRoutine(Enemies.EnemyAI3D agent, float seconds, string label)
        {
            Busy = true;
            var animator = agent.GetComponentInChildren<Animator>();
            var body = agent.GetComponent<Rigidbody>();
            if (animator == null || body == null) { Finish($"{label}: no animator / body"); yield break; }
            var culling = animator.cullingMode;
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate; // Вне экрана кости не обновляются — замер был бы ложным
            var samples = new List<Sample>();
            float bodySum = 0f, animSum = 0f, time = 0f, angleSum = 0f, wantSum = 0f, total = 0f;
            Vector3 dirSum = Vector3.zero;
            var lastPos = agent.transform.position;
            var states = new HashSet<string>();
            float until = Time.time + seconds;
            while (Time.time < until)
            {
                yield return null;
                var want = body.linearVelocity;
                want.y = 0f;
                wantSum += want.magnitude * Time.deltaTime;
                total += Time.deltaTime;
                var v = (agent.transform.position - lastPos) / Mathf.Max(Time.deltaTime, 1e-4f); // Реальное смещение
                lastPos = agent.transform.position;
                v.y = 0f;
                if (v.magnitude < 0.3f) { samples.Add(default); continue; } // Разрыв: стоянки не считаем
                // FBX персонажей смотрит в −Z своей оси (корень модели повёрнут на 180°): «вперёд» модели — −forward
                angleSum += Vector3.Angle(new Vector3(-animator.transform.forward.x, 0f, -animator.transform.forward.z), v) * Time.deltaTime;
                samples.Add(Take(animator, p => p));
                bodySum += v.magnitude * Time.deltaTime;
                animSum += animator.speed * Time.deltaTime;
                dirSum += v * Time.deltaTime;
                time += Time.deltaTime;
                states.Add(agent.CurrentState.ToString());
            }
            animator.cullingMode = culling;
            // Направление меняется на поворотах маршрута — считаем по отрезкам между разрывами и поворотами
            float slip = SegmentedSlip(samples, body);
            float b = time > 0f ? bodySum / time : 0f;
            Finish($"{label} [{string.Join("/", states)}]: moving {time:0.0}/{total:0.0} s, real {b:0.00} m/s (rigidbody wants {(total > 0f ? wantSum / total : 0f):0.00}), facing-vs-move {(time > 0f ? angleSum / time : 0f):0} deg, slip {slip:+0.00;-0.00} m/s ({(b > 0.01f ? 100f * slip / b : 0f):+0;-0}%), anim x{(time > 0f ? animSum / time : 1f):0.00}");
        }

        /// <summary>Скольжение по кускам: ось каждого куска — смещение стоп за кусок (по 0,5 с), стоянки (dt = 0) рвут куски</summary>
        private static float SegmentedSlip(List<Sample> samples, Rigidbody body)
        {
            float dist = 0f, time = 0f;
            int start = 0;
            float minL = float.MaxValue, minR = float.MaxValue;
            foreach (var s in samples) if (s.dt > 0f) { minL = Mathf.Min(minL, s.leftY); minR = Mathf.Min(minR, s.rightY); }
            for (int i = 1; i <= samples.Count; i++)
            {
                bool cut = i == samples.Count || samples[i].dt <= 0f;
                float segTime = 0f;
                for (int k = start + 1; k < i; k++) segTime += samples[k].dt;
                if (!cut && segTime < 1.5f) continue;
                if (i - start > 3)
                {
                    var seg = samples.GetRange(start, i - start);
                    var mid = (seg[seg.Count - 1].left + seg[seg.Count - 1].right - seg[0].left - seg[0].right) * 0.5f;
                    if (mid.sqrMagnitude > 1e-4f)
                    {
                        float t = 0f;
                        for (int k = 1; k < seg.Count; k++) t += seg[k].dt;
                        dist += ContactSpeed(seg, mid, minL, minR) * t;
                        time += t;
                    }
                }
                start = cut ? i + 1 : i;
                if (cut) i++;
            }
            return time > 0f ? dist / time : 0f;
        }

        /// <summary>
        /// «Беговая дорожка»: модель идёт по прямой со скоростью speed в состоянии state, аниматором управляет
        /// тот же CharacterAnimDriver3D, что в игре (через Rigidbody-родителя). Без ИИ и поворотов.
        /// keep — оставить модель стоять на месте в конце (для кадров), иначе удалить
        /// </summary>
        public static void TreadmillTest(GameObject modelPrefab, int state, float speed, float seconds, Vector3 at, string label)
            => TreadmillTest(modelPrefab, state, speed, seconds, at, Vector3.forward, label);

        public static void TreadmillTest(GameObject modelPrefab, int state, float speed, float seconds, Vector3 at, Vector3 direction, string label)
        {
            var lab = Create();
            lab.StartCoroutine(lab.TreadmillRoutine(modelPrefab, state, speed, seconds, at, direction, label));
        }

        private IEnumerator TreadmillRoutine(GameObject prefab, int state, float speed, float seconds, Vector3 at, Vector3 direction, string label)
        {
            Busy = true;
            var holder = new GameObject("Treadmill_" + label);
            holder.transform.position = at;
            var body = holder.AddComponent<Rigidbody>();
            body.isKinematic = true; // Движение — точно по кадрам (через физику скорость прыгала: шаг физики реже кадра)
            var model = Instantiate(prefab, holder.transform);
            model.transform.localPosition = Vector3.zero;
            var driver = model.GetComponentInChildren<CharacterAnimDriver3D>();
            var animator = model.GetComponentInChildren<Animator>();
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate;
            yield return null;
            // Драйвер ищет Rigidbody у родителей в Awake — модель уже под holder, Awake прошёл с ним
            driver.TestState = state;
            direction.y = 0f;
            var dir = direction.sqrMagnitude > 0.001f ? direction.normalized : Vector3.forward;
            holder.transform.rotation = Quaternion.LookRotation(dir);
            float warm = Time.time + 0.6f;
            while (Time.time < warm) { holder.transform.position += dir * speed * Time.deltaTime; yield return null; }
            var samples = new List<Sample>();
            float anim = 0f, time = 0f;
            float until = Time.time + seconds;
            while (Time.time < until)
            {
                holder.transform.position += dir * speed * Time.deltaTime;
                yield return null;
                samples.Add(Take(animator, p => p));
                anim += animator.speed * Time.deltaTime;
                time += Time.deltaTime;
            }
            float slip = ContactSpeed(samples, dir);
            Destroy(holder);
            Finish($"{label}: speed {speed:0.00} m/s, slip {slip:+0.00;-0.00} m/s ({100f * slip / Mathf.Max(0.01f, speed):+0;-0}%), anim x{(time > 0f ? anim / time : 1f):0.00}");
        }

        private static LocomotionLab3D instance;

        private static LocomotionLab3D Create()
        {
            if (instance == null) instance = new GameObject("LocomotionLab3D").AddComponent<LocomotionLab3D>();
            return instance;
        }

        // --- 1. Родная скорость клипов ------------------------------------------------------------

        private IEnumerator MeasureRoutine(GameObject prefab, string[] states)
        {
            Busy = true;
            var go = Instantiate(prefab, new Vector3(0f, 0f, -400f), Quaternion.identity);
            foreach (var driver in go.GetComponentsInChildren<CharacterAnimDriver3D>(true)) driver.enabled = false;
            var animator = go.GetComponentInChildren<Animator>();
            animator.cullingMode = AnimatorCullingMode.AlwaysAnimate; // Вне камеры тоже анимировать
            var report = new StringBuilder($"clips of {prefab.name}: ");
            yield return null; // Аниматор инициализируется в первом кадре — до этого Play теряется
            animator.SetInteger("State", 99); // Иначе переход «из любого в покой при State = 0» сразу сбивает Play
            foreach (var state in states)
            {
                animator.Play(state, 0, 0f);
                yield return new WaitForSeconds(0.3f);
                bool playing = animator.GetCurrentAnimatorStateInfo(0).IsName(state);
                yield return Sweep(animator, go.transform, 2f);
                report.Append($"{state}={sweepResult:0.00}{(playing ? "" : "(NOT PLAYING)")} ");
            }
            Destroy(go);
            Finish(report.ToString());
        }

        // --- 2. Скольжение стоп при беге автопилотом --------------------------------------------------

        private IEnumerator SlipRoutine(Vector3 start, float secondsPerMode)
        {
            Busy = true;
            var player = FindFirstObjectByType<PlayerController3D>();
            var input = FindFirstObjectByType<InputSystem3D>();
            var animator = player != null ? player.GetComponentInChildren<Animator>() : null;
            var body = player != null ? player.GetComponent<Rigidbody>() : null;
            if (player == null || input == null || animator == null || body == null)
            {
                Finish("slip: no player / input / animator");
                yield break;
            }
            var report = new StringBuilder("slip: ");
            var modes = new List<(string name, bool sprint, bool crouch)> { ("slow", false, true), ("walk", false, false), ("run", true, false) };
            foreach (var (name, sprint, crouch) in modes)
            {
                player.TeleportTo(start);
                yield return new WaitForSeconds(0.2f);
                input.SetTestOverride(new Vector2(0f, 1f), sprint, crouch);
                yield return new WaitForSeconds(0.6f); // Разгон и переход анимации
                float bodySum = 0f, animSpeed = 0f, time = 0f;
                var samples = new List<Sample>();
                var startPos = body.position;
                var csv = new StringBuilder("t,bx,bz,lx,ly,lz,rx,ry,rz,aspeed,state,ntime,fx,fz").AppendLine();
                float until = Time.time + secondsPerMode;
                while (Time.time < until)
                {
                    yield return null;
                    samples.Add(Take(animator, p => p));
                    var info = animator.GetCurrentAnimatorStateInfo(0);
                    var bp = body.position;
                    var lf = animator.GetBoneTransform(HumanBodyBones.LeftFoot).position;
                    var rf = animator.GetBoneTransform(HumanBodyBones.RightFoot).position;
                    var fwd = animator.transform.forward;
                    csv.AppendLine(string.Format(System.Globalization.CultureInfo.InvariantCulture,
                        "{0:0.0000},{1:0.000},{2:0.000},{3:0.000},{4:0.000},{5:0.000},{6:0.000},{7:0.000},{8:0.000},{9:0.000},{10},{11:0.000},{12:0.00},{13:0.00}",
                        Time.time, bp.x, bp.z, lf.x, lf.y, lf.z, rf.x, rf.y, rf.z, animator.speed, info.shortNameHash, info.normalizedTime, fwd.x, fwd.z));
                    var v = body.linearVelocity;
                    v.y = 0f;
                    bodySum += v.magnitude * Time.deltaTime;
                    animSpeed += animator.speed * Time.deltaTime;
                    time += Time.deltaTime;
                }
                input.ClearTestOverride();
                System.IO.File.WriteAllText(System.IO.Path.Combine(Application.dataPath, "../Temp/locomotion_" + name + ".csv"), csv.ToString());
                float b = time > 0f ? bodySum / time : 0f, s = ContactSpeed(samples, body.position - startPos);
                report.Append($"{name}: body {b:0.00} m/s, slip {s:+0.00;-0.00} m/s ({(b > 0.01f ? 100f * s / b : 0f):+0;-0}%), anim x{(time > 0f ? animSpeed / time : 1f):0.00}; ");
                yield return new WaitForSeconds(0.4f);
            }
            Finish(report.ToString());
        }

        private void Finish(string report)
        {
            LastReport = report;
            Busy = false;
            Debug.Log("[LocomotionLab3D] " + report);
        }
    }
}
