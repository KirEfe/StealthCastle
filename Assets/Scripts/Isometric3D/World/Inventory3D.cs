using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Ресурсы героини (W5): «несу» (теряется при поимке) и «в сундуке» (в безопасности).
    /// Пока живёт в сессии мира, в сохранение не пишется — сохранение мира решим в полном концепте
    /// </summary>
    public class Inventory3D : MonoBehaviour
    {
        public static Inventory3D Current { get; private set; }

        // Состояние — в сессии (S1): переживает смену сцен и сохраняется
        private static int[] carried => GameSession3D.Instance.Carried;
        private static int[] stash => GameSession3D.Instance.Stash;
        private GUIStyle style;
        private string lastGain;
        private float lastGainTime = -10f;

        /// <summary>Монеты за задания (W6), в сессии</summary>
        public int Coins { get => GameSession3D.Instance.Coins; private set => GameSession3D.Instance.Coins = value; }

        public void AddCoins(int amount)
        {
            Coins += amount;
            lastGain = $"+{amount} мон.";
            lastGainTime = Time.unscaledTime;
        }

        public int Carried(ResourceKind3D kind) => carried[(int)kind];
        public int Stashed(ResourceKind3D kind) => stash[(int)kind];
        public int CarriedTotal => Sum(carried, false);
        public int CarriedValue => Sum(carried, true);

        /// <summary>Сундук изменился (W6: задания берут из сундука)</summary>
        public event System.Action OnStashChanged;

        private void Awake() => Current = this;
        private void OnEnable() => World3D.OnCarriedLost += LoseCarried;
        private void OnDisable() => World3D.OnCarriedLost -= LoseCarried;
        private void OnDestroy() { if (Current == this) Current = null; }

        public void Add(ResourceKind3D kind, int amount, Vector3 position)
        {
            carried[(int)kind] += amount;
            lastGain = $"+{amount} {Resources3D.Name(kind)}";
            if (kind == ResourceKind3D.Moonflower && Mana3D.Current != null)
            {
                // Ночной сбор кормит ночную вылазку
                float mana = Core.BalanceProfile3D.Active.moonflowerMana * amount;
                Mana3D.Current.Add(mana);
                lastGain += $"  +{mana:0} маны";
            }
            lastGainTime = Time.unscaledTime;
            var dayNight = DayNight3D.Current;
            Core.Telemetry3D.Event("pickup")
                .Str("kind", kind.ToString())
                .Str("phase", dayNight != null && dayNight.IsNight ? "night" : "day")
                .Num("monster", NearestMonsterDistance(position))
                .At(position)
                .Send();
        }

        /// <summary>Всё несённое — в сундук. Возвращает, сколько единиц сложено</summary>
        public int DepositAll()
        {
            int total = CarriedTotal;
            if (total == 0) return 0;
            int value = CarriedValue;
            for (int i = 0; i < carried.Length; i++)
            {
                stash[i] += carried[i];
                carried[i] = 0;
            }
            Core.Telemetry3D.Event("deposit").Int("count", total).Int("value", value).Send();
            OnStashChanged?.Invoke();
            GameSession3D.Instance.SaveSoon();
            return total;
        }

        /// <summary>Списать из сундука (задания, W6). false — не хватает</summary>
        public bool TakeFromStash(ResourceKind3D kind, int amount)
        {
            if (stash[(int)kind] < amount) return false;
            stash[(int)kind] -= amount;
            OnStashChanged?.Invoke();
            GameSession3D.Instance.SaveSoon();
            return true;
        }

        public string StashText() => Describe(stash, "пусто");

        private void LoseCarried()
        {
            Core.Telemetry3D.Event("carried_lost").Int("count", CarriedTotal).Int("value", CarriedValue).Send();
            for (int i = 0; i < carried.Length; i++) carried[i] = 0;
            GameSession3D.Instance.SaveSoon();
        }

        private static int Sum(int[] counts, bool byValue)
        {
            int n = 0;
            for (int i = 0; i < counts.Length; i++) n += counts[i] * (byValue ? Resources3D.Value((ResourceKind3D)i) : 1);
            return n;
        }

        private static string Describe(int[] counts, string empty)
        {
            var sb = new System.Text.StringBuilder();
            for (int i = 0; i < counts.Length; i++)
            {
                if (counts[i] == 0) continue;
                if (sb.Length > 0) sb.Append("  ·  ");
                sb.Append(Resources3D.Name((ResourceKind3D)i)).Append(" ").Append(counts[i]);
            }
            return sb.Length > 0 ? sb.ToString() : empty;
        }

        private static float NearestMonsterDistance(Vector3 position)
        {
            float best = -1f;
            foreach (var m in FindObjectsByType<Monster3D>(FindObjectsSortMode.None))
            {
                var d = m.transform.position - position;
                float dist = new Vector2(d.x, d.z).magnitude;
                if (best < 0f || dist < best) best = dist;
            }
            return best;
        }

        private void OnGUI()
        {
            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            if (style == null)
            {
                style = new GUIStyle(GUI.skin.box) { fontSize = 15, alignment = TextAnchor.MiddleLeft, richText = true, padding = new RectOffset(10, 10, 4, 4) };
                style.normal.textColor = Color.white;
            }
            string text = "Несу:  " + Describe(carried, "ничего");
            if (Time.unscaledTime - lastGainTime < 1.5f) text += $"   <color=#FFD24A>{lastGain}</color>";
            GUI.Box(new Rect(14f, 64f, 440f, 28f), text, style);
            var board = QuestBoard3D.Current;
            string quests = board != null ? board.HudText() : "";
            string line2 = $"Монеты: {Coins}" + (quests.Length > 0 ? "     Задания — " + quests : "");
            GUI.Box(new Rect(14f, 94f, 560f, 28f), line2, style);
            GUI.matrix = Matrix4x4.identity;
        }
    }
}
