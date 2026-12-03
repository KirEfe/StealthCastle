using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Мана ведьмы — личный ресурс вылазки (концепт: аналог тепла в Winter Burrow, но магический).
    /// Общая на свет (светлячок) и будущие заклинания. Полностью — сном; на участке у дома быстро;
    /// вне дома её тянет туман (M1a, Fog3D: днём слабее, ночью сильнее); лунник даёт порцию.
    /// Значения — профиль баланса (раздел «Мана и светлячок») и профиль тумана (FogProfile3D)
    /// </summary>
    public class Mana3D : MonoBehaviour
    {
        public static Mana3D Current { get; private set; }

        /// <summary>Значение — в сессии (S1)</summary>
        public float Value { get => GameSession3D.Instance.Mana; private set => GameSession3D.Instance.Mana = value; }
        public float Max => Core.BalanceProfile3D.Active.manaMax;
        public float Fraction => Max > 0f ? Value / Max : 0f;
        public bool Empty => Value <= 0.01f;
        /// <summary>Сколько маны в секунду тянет туман сейчас у героини (0 — дома)</summary>
        public float FogDrain { get; private set; }

        private Player.PlayerController3D player;
        private Texture2D pixel;
        private GUIStyle style;
        private GUIStyle labelStyle;
        private bool reportedEmpty;

        private void Awake()
        {
            Current = this;
        }

        private void OnDestroy() { if (Current == this) Current = null; }

        private void Start() => player = FindFirstObjectByType<Player.PlayerController3D>();

        private void Update()
        {
            var b = Core.BalanceProfile3D.Active;
            var world = World3D.Current;
            var dayNight = DayNight3D.Current;
            bool home = world != null && player != null && world.IsSafe(player.transform.position);
            bool night = dayNight != null && dayNight.IsNight;
            float regen = home ? b.manaRegenHome : night ? b.manaRegenNight : b.manaRegenDay;
            if (regen > 0f) Add(regen * Time.deltaTime);
            // Туман тянет ману вне дома (M1a); дома homeFactor = 0
            FogDrain = player != null ? Fog3D.ManaDrainAt(player.transform.position) : 0f;
            if (FogDrain > 0f && (world == null || !world.Busy)) Drain(FogDrain * Time.deltaTime);
            // Мана кончилась в тумане — «морок забирает»: светлячок уводит героиню домой (M2, 2026-11-26)
            if (Empty && FogDrain > 0f && world != null && !world.Busy) world.MorokTakes();
            if (Value > Max) Value = Max;
        }

        /// <summary>Потратить, если хватает. Светлячок тратит понемногу каждый кадр через Drain</summary>
        public bool Spend(float amount)
        {
            if (Value < amount) return false;
            Value -= amount;
            return true;
        }

        /// <summary>Тратить сколько есть (свет): возвращает false, когда мана кончилась</summary>
        public bool Drain(float amount)
        {
            Value = Mathf.Max(0f, Value - amount);
            if (Empty && !reportedEmpty)
            {
                reportedEmpty = true;
                var dayNight = DayNight3D.Current;
                var at = player != null ? player.transform.position : Vector3.zero;
                Core.Telemetry3D.Event("mana_empty").Int("day", dayNight != null ? dayNight.Day : 0)
                    .Num("fog", Fog3D.StrengthAt(at)).At(at).Send();
            }
            return !Empty;
        }

        public void Add(float amount)
        {
            Value = Mathf.Min(Max, Value + amount);
            if (!Empty) reportedEmpty = false;
        }

        public void RestoreFull() => Add(Max);

        /// <summary>Загрузка сохранения</summary>
        public void SetValue(float value) => Value = Mathf.Clamp(value, 0f, Max);

        private void OnGUI()
        {
            if (UI.PageCard3D.IsOpen) return; // Карточка страницы — на весь экран
            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            if (pixel == null)
            {
                pixel = new Texture2D(1, 1);
                pixel.SetPixel(0, 0, Color.white);
                pixel.Apply();
                style = new GUIStyle(GUI.skin.box) { fontSize = 15, alignment = TextAnchor.MiddleLeft, richText = true, padding = new RectOffset(10, 10, 4, 4) };
                style.normal.textColor = Color.white;
            }
            var firefly = Firefly3D.Current;
            var candle = Candle3D.Current;
            var spell = FireSpell3D.Current;
            string state = (candle != null ? candle.StateText + "   " : "") + (spell != null ? spell.StateText + "   " : "") + (firefly != null ? firefly.StateText : "");
            GUI.Box(new Rect(14f, 124f, 1000f, 28f), "Мана", style);
            var bar = new Rect(70f, 133f, 200f, 10f);
            GUI.color = new Color(0.15f, 0.15f, 0.25f, 0.9f);
            GUI.DrawTexture(bar, pixel);
            GUI.color = Empty ? new Color(0.5f, 0.5f, 0.6f) : new Color(0.45f, 0.75f, 1f);
            GUI.DrawTexture(new Rect(bar.x, bar.y, bar.width * Fraction, bar.height), pixel);
            GUI.color = Color.white;
            if (labelStyle == null)
            {
                labelStyle = new GUIStyle(GUI.skin.label) { fontSize = 14, richText = true, alignment = TextAnchor.MiddleLeft };
                labelStyle.normal.textColor = Color.white;
            }
            string fog = FogDrain > 0.001f ? $"   <color=#B8C4D0>туман −{FogDrain:0.0}/с</color>" : "";
            GUI.Label(new Rect(280f, 124f, 730f, 28f), $"{Mathf.CeilToInt(Value)}{fog}   {state}", labelStyle);
            GUI.matrix = Matrix4x4.identity;
        }
    }
}
