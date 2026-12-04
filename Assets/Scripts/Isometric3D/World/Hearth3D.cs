using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Камин (К20): E — сделать столько свечей, сколько хватает воска и крапивы: сначала из сумки, недостающее — из сундука.
    /// Рябина помогает и ворчит (реплика). Цена свечи и её вид — ResourcesProfile3D. Вешает SliceProfile3D.Bind на метку камина.
    /// Пролог (К26): холодный очаг зажигают искрой — им ведает Prologue3D, камин только принимает искру и показывает подсказку ЛКМ
    /// </summary>
    public class Hearth3D : WorldInteractable3D, ISparkTarget3D
    {
        private SliceProfile3D.Hearth data;

        public void Init(SliceProfile3D.Hearth hearth)
        {
            data = hearth;
            radius = hearth.radius;
        }

        protected override string Prompt
        {
            get
            {
                if (data == null || InventoryWindow3D.IsOpen) return null;
                var text = DialogueSet3D.Text(ResourcesProfile3D.Default.hearthPromptKey);
                var prologue = Prologue3D.Current;
                if (prologue != null && prologue.HearthWantsSpark) text += "\n" + DialogueSet3D.Text(prologue.Config.hearthLightPromptKey);
                return text;
            }
        }

        /// <summary>Искра в камин: холодный очаг пролога вспыхивает; горящий — искра летит дальше (в стену)</summary>
        public bool TakeSpark() => Prologue3D.Current != null && Prologue3D.Current.SparkHearth();

        protected override void Interact()
        {
            if (data == null) return;
            var p = ResourcesProfile3D.Default;
            var s = GameSession3D.Instance;
            int made = Make(p, s);
            if (made > 0)
            {
                s.SetFlag(SliceKeys3D.PrologueCandle); // Пролог 0.4: первая свеча
                var fx = FxLibrary3D.PickOrPlaceholder(FxLibrary3D.Default.candleMaking, null, nameof(FxLibrary3D.candleMaking));
                if (fx != null)
                {
                    // Точка огня очага знает пролог (сокет модели камина); без него — у метки, без её масштаба
                    if (Prologue3D.Current != null) Prologue3D.Current.SpawnAtHearth(fx);
                    else Instantiate(fx, transform.position, Quaternion.Euler(0f, transform.eulerAngles.y, 0f)).name = fx.name;
                }
            }
            string key = made > 0 ? p.hearthMadeKey : p.hearthNothingKey;
            UI.SpeechView3D.Say(DialogueSet3D.Speaker(key), DialogueSet3D.Text(key, made));
        }

        /// <summary>Сколько свечей можно сделать из сумки и сундука вместе</summary>
        public static int CanMake(ResourcesProfile3D p, GameSession3D s)
        {
            int wax = s.Bag.Count((int)ResourceKind3D.Wax) + s.Chest.Count((int)ResourceKind3D.Wax);
            int nettle = s.Bag.Count((int)ResourceKind3D.Nettle) + s.Chest.Count((int)ResourceKind3D.Nettle);
            int byWax = p.candleWax > 0 ? wax / p.candleWax : int.MaxValue;
            int byNettle = p.candleNettle > 0 ? nettle / p.candleNettle : int.MaxValue;
            int n = Mathf.Min(byWax, byNettle);
            return n == int.MaxValue ? 0 : n;
        }

        /// <summary>Сделать свечи: списать воск и крапиву (сумка, потом сундук), добавить в запас свечей. Возвращает, сколько сделано</summary>
        public static int Make(ResourcesProfile3D p, GameSession3D s)
        {
            int n = CanMake(p, s);
            if (n <= 0) return 0;
            Take(s, ResourceKind3D.Wax, n * p.candleWax);
            Take(s, ResourceKind3D.Nettle, n * p.candleNettle);
            s.FitCandleStock();
            int tier = Mathf.Clamp(p.candleTier, 0, s.CandleStock.Length - 1);
            s.CandleStock[tier] += n;
            s.SaveSoon();
            Core.Telemetry3D.Event("candles_made").Int("count", n).Int("tier", tier).Send();
            return n;
        }

        private static void Take(GameSession3D s, ResourceKind3D kind, int amount)
        {
            int left = amount - s.Bag.Remove((int)kind, amount);
            if (left > 0) s.Chest.Remove((int)kind, left);
        }
    }
}
