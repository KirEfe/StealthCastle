using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.Rendering;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Светлячок — дух-проводник героини (решение автора 2026-11-26): всегда кружит рядом, ночью светит.
    /// Ману НЕ ест и туман НЕ разгоняет (это делает свеча, Candle3D) — помощник, а не второй туман.
    /// G — показать дорогу домой: улетает вперёд к дому (WitchcraftProfile3D, «Светлячок-проводник»).
    /// Маскировка под предмет гасит его: предметы не светятся. Слабое «ведьмино зрение» вблизи — бесплатно.
    /// Вид: яркое ядро и ореол (свечение bloom), шлейф искр, пылинки в круге света, тени от его света,
    /// лёгкое мерцание. Включение и угасание — вспышка искр. Если включено «светлячок показывает ману»
    /// (NightLook3D, F1), при нехватке маны он тускнеет и мерцает сильнее — запас видно без интерфейса.
    /// Свет на обнаружение не влияет — роль света в стелсе решим позже.
    /// Вид — префаб FX_Firefly (части — FireflyRig3D; ссылка — FxLibrary3D), поведение — LightingProfile3D → «Светлячок героини»
    /// </summary>
    public class Firefly3D : MonoBehaviour
    {
        [Tooltip("Префаб светлячка; пусто — из FxLibrary3D")]
        [SerializeField] private GameObject fireflyPrefab;
        [Tooltip("Префаб нити к дому; пусто — из FxLibrary3D")]
        [SerializeField] private GameObject threadPrefab;

        private static LightingProfile3D Profile => DayNight3D.Current != null ? DayNight3D.Current.Profile : LightingProfile3D.Default;
        private LightingProfile3D.Firefly L => Profile.firefly;

        public static Firefly3D Current { get; private set; }
        /// <summary>Игрок хочет свет (F)</summary>
        public bool SwitchedOn { get => GameSession3D.Instance.FireflyOn; private set => GameSession3D.Instance.FireflyOn = value; }
        /// <summary>Светит прямо сейчас</summary>
        public bool Shining { get; private set; }

        private Player.PlayerController3D player;
        private Mechanics.DisguiseSystem3D disguise;
        private Transform body;
        private Transform core, halo;
        private Renderer coreRenderer, haloRenderer;
        private MaterialPropertyBlock block;
        private Color coreColor, haloColor;   // Из материалов префаба
        private float coreSize, haloSize, glowIntensity;
        private ParticleSystem trail, motes, burst;
        private Light glow;
        private Light sight;
        private float level; // 0..1 — плавное появление и угасание
        private bool wasShining;
        private Vector3 velocity;

        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");

        public string StateText
        {
            get
            {
                if (disguise != null && disguise.IsDisguised) return "<color=#9AA>светлячок спрятался: форма</color>";
                if (Guiding) return "<color=#CF8>светлячок ведёт домой…</color>";
                return homeNote ?? "[G] светлячок: дорога домой";
            }
        }

        /// <summary>Сейчас показывает дорогу домой</summary>
        public bool Guiding => Time.time < guideUntil;
        private float guideUntil = -10f;
        private GuideThread3D thread;
        private string homeNote;
        private float homeNoteUntil;

        private void Awake() => Current = this;
        private void OnDestroy() { if (Current == this) Current = null; }

        private void Start()
        {
            player = FindFirstObjectByType<Player.PlayerController3D>();
            if (player == null) return;
            disguise = player.GetComponent<Mechanics.DisguiseSystem3D>();

            var lib = FxLibrary3D.Default;
            var go = FxLibrary3D.Spawn(FxLibrary3D.Pick(fireflyPrefab, lib.firefly), "светлячок", null, player.transform.position + Vector3.up * 2f, Quaternion.identity);
            var rig = go != null ? go.GetComponent<FireflyRig3D>() : null;
            if (rig == null || rig.core == null || rig.halo == null || rig.trail == null || rig.motes == null || rig.burst == null || rig.glow == null || rig.sight == null)
            {
                Debug.LogWarning("[Firefly3D] Префаб светлячка без FireflyRig3D или с пустыми частями — светлячка не будет");
                if (go != null) Destroy(go);
                return;
            }
            body = go.transform;
            coreRenderer = rig.core; haloRenderer = rig.halo;
            core = coreRenderer.transform; halo = haloRenderer.transform;
            coreSize = core.localScale.x; haloSize = halo.localScale.x;
            coreColor = coreRenderer.sharedMaterial.GetColor(BaseColorId);
            haloColor = haloRenderer.sharedMaterial.GetColor(BaseColorId);
            block = new MaterialPropertyBlock();
            trail = rig.trail; motes = rig.motes; burst = rig.burst;
            glow = rig.glow;
            glowIntensity = glow.intensity;
            sight = rig.sight;
            sight.transform.SetParent(player.transform, false); // Зрение — у героини, не у светлячка

            // Нить к дому (G)
            var threadGo = FxLibrary3D.Spawn(FxLibrary3D.Pick(threadPrefab, lib.guideThread), "нить к дому", null, Vector3.zero, Quaternion.identity);
            thread = threadGo != null ? threadGo.GetComponent<GuideThread3D>() : null;
            if (thread != null) thread.Init(player.transform);
        }

        private void Update()
        {
            if (player == null || body == null) return;
            var look = L;
            var world = World3D.Current;
            var dayNight = DayNight3D.Current;
            var mana = Mana3D.Current;
            float nightness = dayNight != null ? dayNight.Nightness : 0f;
            bool night = dayNight != null && dayNight.IsNight;

            var keyboard = Keyboard.current;
            var guide = WitchcraftProfile3D.Default;
            if (Time.time > homeNoteUntil) homeNote = null;
            if (keyboard != null && keyboard.gKey.wasPressedThisFrame && (world == null || !world.Busy))
            {
                if (HomeGoal(out var homeGoal)) { guideUntil = Time.time + guide.guideSeconds; thread.SetGoal(homeGoal); }
                else { homeNote = "<color=#9AA>светлячок: ты дома</color>"; homeNoteUntil = Time.time + 2f; }
                Core.Telemetry3D.Event("firefly_guide").Bool("ok", Guiding).At(player.transform.position).Send();
            }
            if (thread != null) thread.Showing = Guiding;

            bool disguised = disguise != null && disguise.IsDisguised;
            Shining = !disguised; // Всегда рядом; светит ночью (яркость × ночь ниже), ману не ест
            if (Shining != wasShining && nightness > 0.5f) burst.Emit(Shining ? look.burstOn : look.burstOff); // Вспыхнул / рассыпался
            wasShining = Shining;

            level = Mathf.MoveTowards(level, Shining ? 1f : 0f, look.fadeSpeed * Time.deltaTime);

            // Мерцание; при нехватке маны — тусклее и неровно (если показ маны включён в F1)
            float t = Time.time;
            float noise = Mathf.PerlinNoise(t * look.flickerSpeed, 0.37f) * 2f - 1f;
            float strength = 1f, amp = look.flicker;
            if (NightLook3D.FireflyShowsMana && mana != null && look.lowManaFraction > 0f && mana.Fraction < look.lowManaFraction)
            {
                float low = 1f - mana.Fraction / look.lowManaFraction; // 0 → 1 к пустой
                strength = Mathf.Lerp(1f, look.lowManaBrightness, low);
                amp = Mathf.Lerp(look.flicker, look.lowManaFlicker, low);
                if (Mathf.PerlinNoise(t * 3f, 4.1f) > 1f - look.lowManaDropouts * low) strength *= 0.35f; // Провалы — вот-вот погаснет
            }
            float shine = level * strength * Mathf.Max(0f, 1f + amp * noise);

            glow.intensity = glowIntensity * shine * nightness;
            glow.enabled = level > 0.01f;
            bool visible = level > 0.01f;
            core.gameObject.SetActive(visible);
            halo.gameObject.SetActive(visible);
            Tint(coreRenderer, coreColor * shine);
            Tint(haloRenderer, haloColor * shine);
            core.localScale = Vector3.one * coreSize * Mathf.Max(0.3f, level);
            halo.localScale = Vector3.one * haloSize * Mathf.Lerp(0.4f, 1f, shine) * (1f + look.haloPulse * Mathf.Sin(t * 5f));
            SetEmitting(trail, Shining);
            SetEmitting(motes, Shining);

            // Кружит над плечом героини, мягко догоняя её
            float a = t * look.orbitSpeed;
            var target = player.transform.position + new Vector3(Mathf.Sin(a) * look.orbitRadius, look.orbitHeight + Mathf.Sin(t * 2.1f) * 0.15f, Mathf.Cos(a) * look.orbitRadius);
            float smoothing = look.followSmoothing;
            if (Guiding && thread != null && thread.PointAt(guide.guideDistance, out var onThread))
            {
                // Ведёт: улетает вперёд по нити к дому и ждёт там
                target = onThread + Vector3.up * (look.orbitHeight - guide.threadHeight + Mathf.Sin(t * 3f) * 0.2f);
                smoothing /= guide.guideSpeedup;
            }
            else if (Guiding && HomeDirection(out var home))
            {
                target = player.transform.position + home * guide.guideDistance + Vector3.up * (look.orbitHeight + Mathf.Sin(t * 3f) * 0.2f);
                smoothing /= guide.guideSpeedup;
            }
            body.position = Vector3.SmoothDamp(body.position, target, ref velocity, smoothing);

            sight.intensity = NightLook3D.Night.sightIntensity * nightness; // Яркость — в ночном блоке профиля
            sight.enabled = nightness > 0.01f;
        }

        /// <summary>Направление от героини к дому по земле: участок дома в этой сцене или калитка в сцену дома</summary>
        private bool HomeDirection(out Vector3 dir)
        {
            dir = Vector3.zero;
            if (!HomeGoal(out var goal)) return false;
            var v = goal - player.transform.position; v.y = 0f;
            if (v.sqrMagnitude < 0.25f) return false;
            dir = v.normalized;
            return true;
        }

        /// <summary>Куда вести: ближайшая калитка в сцену дома, иначе участок дома в этой сцене; false — уже дома или некуда</summary>
        private bool HomeGoal(out Vector3 goal)
        {
            goal = Vector3.zero;
            var world = World3D.Current;
            var hero = player.transform.position;
            if (world == null || world.IsSafe(hero)) return false;
            bool found = false;
            float best = float.MaxValue;
            foreach (var gate in FindObjectsByType<SceneGate3D>(FindObjectsSortMode.None))
            {
                if (gate.TargetScene != world.HomeScene) continue;
                float d = (gate.transform.position - hero).sqrMagnitude;
                if (d < best) { best = d; goal = gate.transform.position; found = true; }
            }
            if (!found && world.SafeZone.size.x > 0.1f && world.SafeZone.size.z > 0.1f) { goal = world.SafeZone.center; found = true; }
            return found;
        }

        private void LateUpdate()
        {
            // Ядро и ореол — плоские спрайты лицом к камере
            var cam = Camera.main;
            if (cam == null || core == null) return;
            var rotation = Quaternion.LookRotation(cam.transform.forward, cam.transform.up);
            core.rotation = rotation;
            halo.rotation = rotation;
        }

        private static void SetEmitting(ParticleSystem ps, bool on)
        {
            if (on && !ps.isEmitting) ps.Play();
            else if (!on && ps.isEmitting) ps.Stop(true, ParticleSystemStopBehavior.StopEmitting);
        }

        /// <summary>Яркость ядра и ореола — через блок свойств (общий материал префаба не меняется)</summary>
        private void Tint(Renderer r, Color color)
        {
            r.GetPropertyBlock(block);
            block.SetColor(BaseColorId, color);
            r.SetPropertyBlock(block);
        }
    }
}
