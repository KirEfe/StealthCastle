using UnityEngine;
using UnityEngine.InputSystem;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Свеча в руке героини (решение автора 2026-11-26): единственный свет, который разгоняет туман вокруг неё.
    /// F — зажечь / погасить. Горит островок без тумана (радиус — по силе свечи), свеча догорает (расходник);
    /// догорела — в руку берётся следующая из запаса, кончились — темно, туман почти вплотную.
    /// От сжигания маны туманом свеча не защищает — она даёт обзор. Числа — WitchcraftProfile3D.
    /// Добавляется в игре сам (World3D). Вид пламени — префаб FX_CandleFlame (ссылка — FxLibrary3D);
    /// цвет, яркость и дальность света задаёт вид свечи (tiers), мерцание — FxLight3D в префабе
    /// </summary>
    public class Candle3D : MonoBehaviour
    {
        [Tooltip("Префаб пламени в руке; пусто — из FxLibrary3D")]
        [SerializeField] private GameObject flamePrefab;

        public static Candle3D Current { get; private set; }

        /// <summary>Радиус островка без тумана у героини сейчас (плавно меняется); его берёт FogField3D</summary>
        public float BubbleRadius { get; private set; }
        /// <summary>Свеча горит прямо сейчас</summary>
        public bool Burning { get; private set; }

        private static WitchcraftProfile3D P => WitchcraftProfile3D.Default;
        private static GameSession3D S => GameSession3D.Instance;
        private Player.PlayerController3D player;
        private Mechanics.DisguiseSystem3D disguise;
        private FxLight3D flameLight;
        private Transform flame;
        private string lastEvent;
        private float lastEventTime = -10f;

        private void Awake() => Current = this;
        private void OnDestroy() { if (Current == this) Current = null; }

        private void Start()
        {
            player = FindFirstObjectByType<Player.PlayerController3D>();
            if (player == null) { enabled = false; return; }
            disguise = player.GetComponent<Mechanics.DisguiseSystem3D>();
            S.FitCandleStock();

            // Пламя и свет — префаб FX_CandleFlame у руки
            var go = FxLibrary3D.Spawn(FxLibrary3D.Pick(flamePrefab, FxLibrary3D.Default.candleFlame), "пламя свечи", player.transform, P.flameOffset, Quaternion.identity);
            if (go == null) { go = new GameObject("CandleFlame"); go.transform.SetParent(player.transform, false); }
            flame = go.transform;
            flameLight = go.GetComponentInChildren<FxLight3D>(true);
            BubbleRadius = Target();
        }

        private void Update()
        {
            var p = P;
            var world = World3D.Current;
            bool home = world != null && world.IsSafe(player.transform.position);
            if (home && p.refillAtHome) Refill(p);

            var keyboard = Keyboard.current;
            if (keyboard != null && keyboard.fKey.wasPressedThisFrame && (world == null || !world.Busy)) Toggle();

            bool disguised = disguise != null && disguise.IsDisguised;
            Burning = S.CandleLit && S.CandleTier >= 0 && !disguised;
            if (Burning && (!home || p.burnAtHome))
            {
                S.CandleLeft -= Time.deltaTime;
                if (S.CandleLeft <= 0f) BurnedOut();
            }

            BubbleRadius = Mathf.MoveTowards(BubbleRadius, Target(), p.bubbleChangeSpeed * Time.deltaTime);

            // Пламя у руки: мерцает
            flame.gameObject.SetActive(Burning);
            if (Burning)
            {
                var tier = p.tiers[Mathf.Clamp(S.CandleTier, 0, p.tiers.Length - 1)];
                flame.localPosition = p.flameOffset;
                if (flameLight != null)
                {
                    flameLight.Light.color = tier.lightColor;
                    flameLight.Light.range = tier.lightRange;
                    flameLight.BaseIntensity = tier.lightIntensity; // Мерцание — FxLight3D в префабе
                }
            }
        }

        /// <summary>Островок, к которому тянется радиус: свеча горит — её, иначе маленький</summary>
        private float Target()
        {
            var p = P;
            if (!Burning) return p.noCandleBubbleRadius;
            return p.tiers[Mathf.Clamp(S.CandleTier, 0, p.tiers.Length - 1)].bubbleRadius;
        }

        private void Toggle()
        {
            if (S.CandleLit) { S.CandleLit = false; Note("Свеча погашена"); Track("candle_off"); return; }
            if (S.CandleTier < 0 || S.CandleLeft <= 0f)
            {
                if (!TakeNext()) { Note("Нет свечей"); return; }
            }
            S.CandleLit = true;
            Note($"Зажжена: {P.tiers[S.CandleTier].name}");
            Track("candle_on");
        }

        /// <summary>Взять из запаса самую сильную свечу; false — свечей нет</summary>
        private bool TakeNext()
        {
            int tier = P.BestTier(S.CandleStock);
            if (tier < 0) { S.CandleTier = -1; S.CandleLeft = 0f; return false; }
            S.CandleStock[tier]--;
            S.CandleTier = tier;
            S.CandleLeft = P.tiers[tier].burnSeconds;
            S.SaveSoon();
            return true;
        }

        private void BurnedOut()
        {
            Track("candle_burned_out");
            if (TakeNext()) { Note($"Свеча догорела — зажжена новая: {P.tiers[S.CandleTier].name}"); return; }
            S.CandleLit = false;
            Note("Свеча догорела. Свечей больше нет");
        }

        private void Refill(WitchcraftProfile3D p)
        {
            bool changed = false;
            for (int i = 0; i < p.tiers.Length && i < S.CandleStock.Length; i++)
            {
                if (S.CandleStock[i] >= p.tiers[i].startStock) continue;
                S.CandleStock[i] = p.tiers[i].startStock;
                changed = true;
            }
            if (changed) S.SaveSoon();
        }

        /// <summary>Поставить свечу из запаса в алтарь: вид свечи или -1, если нет ни одной</summary>
        public int TakeForAltar()
        {
            int tier = P.BestTier(S.CandleStock);
            if (tier < 0) return -1;
            S.CandleStock[tier]--;
            S.SaveSoon();
            return tier;
        }

        public int StockTotal
        {
            get { int n = 0; foreach (var c in S.CandleStock) n += c; return n; }
        }

        /// <summary>Строка для полоски маны</summary>
        public string StateText
        {
            get
            {
                string recent = Time.time - lastEventTime < 3f ? $"  <color=#FFD27A>{lastEvent}</color>" : "";
                string stock = $"запас {StockTotal}";
                if (Burning)
                {
                    int sec = Mathf.CeilToInt(S.CandleLeft);
                    return $"[F] свеча: <color=#FFC870>горит {sec / 60}:{sec % 60:00}</color>, {stock}{recent}";
                }
                return $"[F] свеча: <color=#9AA>погашена</color>, {stock}{recent}";
            }
        }

        private void Note(string text) { lastEvent = text; lastEventTime = Time.time; }

        private void Track(string name)
        {
            Core.Telemetry3D.Event(name).Int("tier", S.CandleTier).Num("left", S.CandleLeft).Int("stock", StockTotal)
                .At(player.transform.position).Send();
        }
    }
}
