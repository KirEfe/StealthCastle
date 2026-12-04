using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Анчуток — мелкий бесёнок-морок из стаи (docs/03_WORLD §6, обучение; концепт Concepts/Creatures/moroki_anchutki.jpg).
    /// Бесплотный: летает над землёй сквозь деревья. Бродит у гнезда; заметив героиню, стая кружит вокруг неё,
    /// по одному бросаются: замах (замирает, глаза разгораются — окно для искры и шага в сторону) → бросок туда,
    /// где героиня была → касание отнимает ману → отлетает на круг. Боится света: при горящей свече кружит
    /// за краем островка и бросается реже. Искра развеивает (клуб дыма). Ведёт стая — AnchutkaFlock3D.
    /// Вид — префаб FX_Anchutka (заглушка из примитивов: дымное тельце, рожки-веточки, глаза-угольки, дымный хвост),
    /// клуб дыма — FX_AnchutkaDispel (ссылки — FxLibrary3D); поведение — MorokiProfile3D
    /// </summary>
    public class Anchutka3D : Morok3D
    {
        public enum State { Wander, Orbit, Windup, Dash, Recover }

        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");

        private AnchutkaFlock3D flock;
        private Transform hero;
        private float angle, orbitDir, phase, timer, radiusJitter;
        private Vector3 wanderTarget, dashTarget;
        private bool touched;
        private Renderer[] eyes;
        private Color[] eyeColors;
        private MaterialPropertyBlock eyeBlock;
        private Transform visual;
        private Collider body;
        private GameObject windupVoice;
        private static readonly System.Collections.Generic.List<GameObject> windupVoices = new System.Collections.Generic.List<GameObject>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => windupVoices.Clear();

        public State Current { get; private set; }
        public bool CanAttack => !Dispelled && !Held && Current == State.Orbit;

        private static MorokiProfile3D.Anchutka P => MorokiProfile3D.Default.anchutka;

        public void Init(AnchutkaFlock3D owner, Transform heroine)
        {
            flock = owner;
            hero = heroine;
            angle = Random.Range(0f, Mathf.PI * 2f);
            orbitDir = Random.value < 0.5f ? -1f : 1f;
            phase = Random.Range(0f, 10f);
            float jitter = P.orbitRadiusJitter;
            radiusJitter = Random.Range(-jitter, jitter);
            wanderTarget = transform.position;
            BuildVisual();
        }

        // --- Поведение ---------------------------------------------------------------------

        private void Update()
        {
            if (Dispelled || flock == null) return;
            var p = P;
            float speedMul = GameSession3D.Instance.IsNight ? p.nightSpeed : 1f;
            Vector3 heroPos = hero != null ? hero.position : transform.position;
            bool aggro = flock.Aggro;
            if (!aggro && Current != State.Wander) Current = State.Wander;
            if (aggro && Current == State.Wander) Current = State.Orbit;
            if (Held)
            {
                // Корни держат: замер на месте; замах и бросок сорваны — после отпускания снова кружит
                if (Current == State.Windup || Current == State.Dash) { Current = State.Orbit; StopWindupVoice(); }
                UpdateEyes(p);
                return;
            }

            Vector3 pos = transform.position;
            switch (Current)
            {
                case State.Wander:
                    if (Flat(pos - wanderTarget) < 0.3f)
                        wanderTarget = flock.transform.position + Random.insideUnitSphere.WithY(0f) * p.wanderRadius;
                    pos = Vector3.MoveTowards(pos.WithY(0f), wanderTarget.WithY(0f), p.wanderSpeed * speedMul * Time.deltaTime);
                    break;
                case State.Orbit:
                case State.Recover:
                {
                    float radius = Mathf.Max(p.minOrbitRadius, OrbitRadius(p) + radiusJitter);
                    angle += orbitDir * p.orbitSpeed * speedMul / radius * Time.deltaTime;
                    var target = heroPos + new Vector3(Mathf.Cos(angle), 0f, Mathf.Sin(angle)) * radius;
                    float move = (Current == State.Recover ? p.dashSpeed * p.recoverSpeedFactor : p.orbitSpeed * p.orbitCatchUp) * speedMul;
                    pos = Vector3.MoveTowards(pos.WithY(0f), target.WithY(0f), move * Time.deltaTime);
                    if (Current == State.Recover && (timer -= Time.deltaTime) <= 0f) Current = State.Orbit;
                    break;
                }
                case State.Windup:
                    pos = pos.WithY(0f); // Замер — глаза разгораются
                    if ((timer -= Time.deltaTime) <= 0f)
                    {
                        var from = pos;
                        var to = heroPos.WithY(0f);
                        var dir = (to - from);
                        dir = dir.sqrMagnitude > 0.001f ? dir.normalized : transform.forward.WithY(0f).normalized;
                        dashTarget = to + dir * p.dashOvershoot;
                        touched = false;
                        Current = State.Dash;
                        Core.Telemetry3D.Event("morok_dash").Str("who", "anchutka").At(from).Send();
                    }
                    break;
                case State.Dash:
                    pos = Vector3.MoveTowards(pos.WithY(0f), dashTarget, p.dashSpeed * speedMul * Time.deltaTime);
                    if (!touched && Flat(pos - heroPos) < p.touchRadius && !HeroineUntouchable(heroPos))
                    {
                        touched = true;
                        Touch(p.touchMana, "Анчуток", heroPos);
                    }
                    if (Flat(pos - dashTarget) < 0.05f)
                    {
                        // Пролетел — дальше по кругу оттуда, где оказался
                        var off = pos - heroPos.WithY(0f);
                        angle = Mathf.Atan2(off.z, off.x);
                        timer = p.recover;
                        Current = State.Recover;
                    }
                    break;
            }

            // Высота: над землёй, с покачиванием
            FogParticles3D.Ground(pos + Vector3.up * 2f, out float ground);
            pos.y = ground + p.hoverHeight + Mathf.Sin((Time.time + phase) * p.bobSpeed) * p.bob;
            var look = (Current == State.Wander ? wanderTarget : heroPos) - pos;
            look.y = 0f;
            if (look.sqrMagnitude > 0.01f)
                transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(look), p.turnSpeed * Time.deltaTime);
            transform.position = pos;
            UpdateEyes(p);
        }

        /// <summary>Стая выбрала этого бесёнка для броска</summary>
        public void BeginAttack()
        {
            if (!CanAttack) return;
            Current = State.Windup;
            timer = P.windup;
            WindupVoice();
        }

        /// <summary>Звук замаха (В7): дочерним — летит с бесёнком; одновременно не больше windupVoiceMax</summary>
        private void WindupVoice()
        {
            var prefab = FxLibrary3D.Default.anchutkaWindup;
            if (prefab == null) return;
            windupVoices.RemoveAll(v => v == null);
            if (windupVoices.Count >= P.windupVoiceMax) return;
            windupVoice = FxLibrary3D.Spawn(prefab, "замах анчутка", transform, Vector3.zero, Quaternion.identity);
            if (windupVoice != null) windupVoices.Add(windupVoice);
        }

        /// <summary>Замах сорван (корни, развеян): звук обрывается</summary>
        private void StopWindupVoice()
        {
            if (windupVoice != null) Destroy(windupVoice);
            windupVoice = null;
        }

        public bool Attacking => Current == State.Windup || Current == State.Dash;

        /// <summary>Свеча горит — кружат за краем островка света</summary>
        private static float OrbitRadius(MorokiProfile3D.Anchutka p)
        {
            var candle = Candle3D.Current;
            if (candle != null && candle.Burning) return Mathf.Max(p.orbitRadius, candle.BubbleRadius + p.lightMargin);
            return p.orbitRadius;
        }

        private static float Flat(Vector3 v) { v.y = 0f; return v.magnitude; }

        // --- Развеять ----------------------------------------------------------------------

        public override bool Dispel(string by)
        {
            if (Dispelled) return false;
            Dispelled = true;
            Core.Telemetry3D.Event("morok_dispel").Str("who", "anchutka").Str("by", by).At(transform.position).Send();
            MorokNotes.Show("Анчуток развеян");
            if (body != null) body.enabled = false;
            if (visual != null) visual.gameObject.SetActive(false);
            if (Current == State.Windup) StopWindupVoice();
            Puff();
            flock?.OnDispelled(this);
            Destroy(gameObject, P.dispelRemoveDelay);
            return true;
        }

        /// <summary>Клуб дыма на месте бесёнка (префаб FX_AnchutkaDispel, сам себя удаляет)</summary>
        private void Puff()
        {
            FxLibrary3D.Spawn(FxLibrary3D.Default.anchutkaDispel, "дым анчутка", null, transform.position, Quaternion.identity);
        }

        // --- Вид-заглушка ------------------------------------------------------------------

        private void BuildVisual()
        {
            var go = FxLibrary3D.Spawn(FxLibrary3D.Default.anchutkaVisual, "вид анчутка", transform, Vector3.zero, Quaternion.identity);
            if (go == null) return;
            visual = go.transform;
            var rig = go.GetComponent<AnchutkaRig3D>();
            if (rig == null) return;
            eyes = rig.eyes;
            eyeColors = new Color[eyes.Length];
            for (int i = 0; i < eyes.Length; i++)
                eyeColors[i] = eyes[i] != null && eyes[i].sharedMaterial != null ? eyes[i].sharedMaterial.GetColor(BaseColorId) : Color.white;
            eyeBlock = new MaterialPropertyBlock();
            body = rig.hitbox; // Попадание искры: искра ищет коллайдеры (в том числе триггеры)
        }

        private void UpdateEyes(MorokiProfile3D.Anchutka p)
        {
            if (eyes == null) return;
            float boost = 1f;
            if (Current == State.Windup) boost = Mathf.Lerp(p.windupEyeBoost, 1f, Mathf.Clamp01(timer / Mathf.Max(0.01f, p.windup)));
            else if (Current == State.Dash) boost = p.windupEyeBoost;
            for (int i = 0; i < eyes.Length; i++)
            {
                var e = eyes[i];
                if (e == null) continue;
                e.GetPropertyBlock(eyeBlock);
                eyeBlock.SetColor(BaseColorId, eyeColors[i] * boost);
                e.SetPropertyBlock(eyeBlock);
            }
        }
    }

    internal static class Vector3Ext
    {
        public static Vector3 WithY(this Vector3 v, float y) { v.y = y; return v; }
    }
}
