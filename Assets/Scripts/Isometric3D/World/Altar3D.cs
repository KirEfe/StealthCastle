using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Алтарь в лесу (решение автора 2026-11-26): E — поставить свечу из запаса. Горит — островок без тумана
    /// (там туман не сжигает ману) и очень медленное восстановление маны. Мороки гасят свечу, пока героини
    /// нет рядом; погашенную можно зажечь снова (E или огненной искрой), пока свеча не догорела.
    /// Добавляется в игре сам (World3D) на метки LevelMarker3D «Алтарь». Числа — WitchcraftProfile3D.
    /// Огонь — префаб FX_AltarFire (ссылка — FxLibrary3D); если в модели алтаря огонь уже стоит на точке Flame — берётся он
    /// </summary>
    public class Altar3D : WorldInteractable3D
    {
        [Tooltip("Префаб огня; пусто — из FxLibrary3D")]
        [SerializeField] private GameObject firePrefab;

        private static WitchcraftProfile3D P => WitchcraftProfile3D.Default;
        private string key;
        private GameSession3D.AltarState state;
        private FogClearing3D clearing;
        private Light[] lights;
        private float[] lightIntensity;
        private Renderer[] flames;
        private FxFire3D[] fires;
        private float awayTime;
        private float nextRoll;

        public bool Lit => state != null && state.lit && state.tier >= 0;

        private void Awake()
        {
            radius = P.altarInteractRadius;
            var pos = transform.position;
            key = $"{gameObject.scene.name}/{name}@{Mathf.RoundToInt(pos.x)},{Mathf.RoundToInt(pos.z)}";
        }

        protected override void Start()
        {
            base.Start();
            state = GameSession3D.Instance.GetAltar(key);
            if (state == null)
            {
                state = new GameSession3D.AltarState();
                if (P.altarsStartLit) { state.tier = 0; state.left = P.tiers[0].burnSeconds * P.altarBurnFactor; state.lit = true; }
            }

            // Свой свет алтаря из сборки зоны (не из префабов огня) — мерцает здесь
            var own = new System.Collections.Generic.List<Light>();
            foreach (var l in GetComponentsInChildren<Light>(true))
                if (l.GetComponentInParent<FxFire3D>(true) == null) own.Add(l);
            lights = own.ToArray();
            var found = new System.Collections.Generic.List<Renderer>();
            foreach (var r in GetComponentsInChildren<Renderer>(true))
                if (r.sharedMaterial != null && r.sharedMaterial.name.Contains("Fire") && r.GetComponentInParent<FxFire3D>(true) == null) found.Add(r);

            // Огонь: уже стоит в модели алтаря (префаб на точке Flame) — его; нет — ставим FX_AltarFire
            fires = GetComponentsInChildren<FxFire3D>(true);
            if (fires.Length == 0)
            {
                // Место: точка Flame модели → низ «шара» из сборки зоны → высота из профиля
                var anchor = new Vector3(0f, P.altarFlameHeight, 0f);
                var socket = transform.Find("Flame");
                if (socket != null) anchor = transform.InverseTransformPoint(socket.position);
                else if (found.Count > 0)
                {
                    var b = found[0].bounds;
                    anchor = transform.InverseTransformPoint(b.center - Vector3.up * b.extents.y);
                }
                var fxGo = FxLibrary3D.Spawn(FxLibrary3D.Pick(firePrefab, FxLibrary3D.Default.altarFire), "огонь алтаря", transform, anchor, Quaternion.identity);
                if (fxGo != null)
                {
                    var fx = fxGo.GetComponent<FxFire3D>();
                    fires = new[] { fx != null ? fx : fxGo.AddComponent<FxFire3D>() };
                }
            }
            if (fires.Length > 0) foreach (var r in found) r.enabled = false; // Простой «шар» из сборки зоны — под огнём
            flames = fires.Length == 0 ? found.ToArray() : new Renderer[0];   // Огня нет — остаётся «шар»
            // У алтаря уже есть свой свет — свет префаба огня не нужен (двойной свет)
            if (lights.Length > 0)
                foreach (var f in fires) { var fl = f.Light; if (fl != null) fl.gameObject.SetActive(false); }
            lightIntensity = new float[lights.Length];
            for (int i = 0; i < lights.Length; i++) lightIntensity[i] = lights[i].intensity;

            var go = new GameObject("AltarClearing");
            go.transform.SetParent(transform, false);
            clearing = go.AddComponent<FogClearing3D>();
            clearing.factor = 0f;
            Apply();
        }

        protected override void Update()
        {
            base.Update();
            if (state == null) return;
            var p = P;
            clearing.radius = p.altarClearRadius;
            clearing.edge = p.altarClearEdge;
            if (Lit)
            {
                state.left -= Time.deltaTime;
                if (state.left <= 0f) { state.tier = -1; state.lit = false; Save("altar_burned_out"); }
                else
                {
                    var hero = player != null ? player.transform.position : Vector3.one * 9999f;
                    var d = hero - transform.position; d.y = 0f;
                    float dist = d.magnitude;
                    // Передышка: у огня мана понемногу возвращается
                    if (dist <= p.altarClearRadius && Mana3D.Current != null) Mana3D.Current.Add(p.altarManaRegen * Time.deltaTime);
                    TryMorokExtinguish(p, dist);
                }
            }
            Apply();
        }

        /// <summary>Прототип мороков: алтарь без присмотра гаснет со случайным шансом (потом — настоящие мороки)</summary>
        private void TryMorokExtinguish(WitchcraftProfile3D p, float dist)
        {
            if (dist < p.extinguishAwayDistance) { awayTime = 0f; nextRoll = 0f; return; }
            awayTime += Time.deltaTime;
            if (awayTime < p.extinguishAfterSeconds || Time.time < nextRoll) return;
            nextRoll = Time.time + p.extinguishRollSeconds;
            float rollsPerMinute = 60f / p.extinguishRollSeconds;
            float chance = p.extinguishChancePerMinute / rollsPerMinute * (GameSession3D.Instance.IsNight ? p.extinguishNightMultiplier : 1f);
            if (Random.value < chance) { state.lit = false; Save("altar_extinguished"); }
        }

        protected override string Prompt
        {
            get
            {
                if (state == null) return null;
                if (state.tier < 0)
                {
                    var candle = Candle3D.Current;
                    return candle != null && candle.StockTotal > 0 ? "[E] поставить свечу в алтарь" : "Алтарь пуст — нет свечей";
                }
                if (!state.lit) return "[E] зажечь свечу на алтаре (её задули мороки)";
                int sec = Mathf.CeilToInt(state.left);
                return $"Алтарь горит: {P.tiers[Mathf.Clamp(state.tier, 0, P.tiers.Length - 1)].name}, ещё {sec / 60}:{sec % 60:00}";
            }
        }

        protected override void Interact()
        {
            if (state.tier < 0)
            {
                var candle = Candle3D.Current;
                int tier = candle != null ? candle.TakeForAltar() : -1;
                if (tier < 0) return;
                state.tier = tier;
                state.left = P.tiers[tier].burnSeconds * P.altarBurnFactor;
                state.lit = true;
                Save("altar_place");
                return;
            }
            Relight();
        }

        /// <summary>Зажечь погашенную свечу (E или огненная искра); false — нечего зажигать</summary>
        public bool Relight()
        {
            if (state == null || state.tier < 0 || state.lit) return false;
            state.lit = true;
            awayTime = 0f;
            Save("altar_relight");
            return true;
        }

        private void Apply()
        {
            bool lit = Lit;
            clearing.enabled = lit;
            float k = lit ? 1f + P.flicker * (Mathf.PerlinNoise(Time.time * P.flickerSpeed, transform.position.x) * 2f - 1f) : 0f;
            for (int i = 0; i < lights.Length; i++)
            {
                lights[i].enabled = lit;
                lights[i].intensity = lightIntensity[i] * k;
            }
            foreach (var f in flames) f.enabled = lit;
            foreach (var f in fires) if (f != null) f.SetLit(lit);
        }

        private void Save(string evt)
        {
            GameSession3D.Instance.SetAltar(key, state);
            Core.Telemetry3D.Event(evt).Str("altar", key).Int("tier", state.tier).Num("left", state.left).At(transform.position).Send();
        }
    }
}
