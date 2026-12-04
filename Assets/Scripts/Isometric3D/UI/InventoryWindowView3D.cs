using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Вид окон сумки и сундука (В12, UI_BagWindow / UI_ChestWindow): ячейки UI_Slot в Grid панелей, заголовки, Hint —
    /// «Вид — число» ячейки под курсором (или выбранной), кнопки «Выбросить» (BagPanel/Discard) и «Выложить всё»
    /// (BagPanel/DepositAll), «Сумка полна» (BagPanel/FullLabel). Ячеек в префабе меньше, чем в ResourcesProfile3D, —
    /// добавляются из HudProfile3D.slot, больше — лишние скрыты. Состояние и клики — World.InventoryWindow3D
    /// </summary>
    public class InventoryWindowView3D : HudView3D
    {
        private readonly List<SlotView3D> slots = new List<SlotView3D>();
        private TMPro.TMP_Text hint;
        private Button discard;
        private Transform fullLabel;
        private bool chest;

        public static SlotView3D Hovered { get; set; }

        protected override bool Clickable => true;

        /// <summary>Поставить окно в HUD; null — нет HUD или префаба</summary>
        public static InventoryWindowView3D Create(bool chest)
        {
            var hud = Hud3D.Current;
            var p = P;
            var go = hud != null ? hud.Spawn(chest ? p.chestWindow : p.bagWindow, chest ? nameof(HudProfile3D.chestWindow) : nameof(HudProfile3D.bagWindow)) : null;
            if (go == null)
            {
                if (hud == null) Debug.LogWarning("[HUD] Окно сумки/сундука не открыто: нет Hud3D");
                return null;
            }
            var v = go.AddComponent<InventoryWindowView3D>();
            v.Init(chest);
            return v;
        }

        private void Init(bool withChest)
        {
            chest = withChest;
            var s = GameSession3D.Instance;
            var rp = ResourcesProfile3D.Default;
            Hovered = null;
            SetText(Part<TMPro.TMP_Text>("BagPanel/Title"), DialogueSet3D.Text(rp.bagTitleKey));
            BindGrid(Part("BagPanel/Grid"), s.Bag);
            SetText(Part<TMPro.TMP_Text>("CloseHint"), DialogueSet3D.Text(chest ? rp.chestCloseKey : rp.bagCloseKey));
            if (chest)
            {
                SetText(Part<TMPro.TMP_Text>("ChestPanel/Title"), DialogueSet3D.Text(rp.chestTitleKey));
                BindGrid(Part("ChestPanel/Grid"), s.Chest);
                hint = Part<TMPro.TMP_Text>("ChestPanel/Hint");
                var deposit = Part<Button>("BagPanel/DepositAll");
                if (deposit != null) deposit.onClick.AddListener(InventoryWindow3D.DepositAll);
                SetText(Part<TMPro.TMP_Text>("BagPanel/DepositAll/Text", false), DialogueSet3D.Text(rp.depositAllKey));
            }
            else
            {
                hint = Part<TMPro.TMP_Text>("BagPanel/Hint");
                discard = Part<Button>("BagPanel/Discard");
                if (discard != null) discard.onClick.AddListener(InventoryWindow3D.DiscardSelected);
                SetText(Part<TMPro.TMP_Text>("BagPanel/Discard/Text", false), DialogueSet3D.Text(rp.discardKey));
                fullLabel = Part("BagPanel/FullLabel");
                var fullText = fullLabel != null ? fullLabel.GetComponentInChildren<TMPro.TMP_Text>(true) : null;
                SetText(fullText, DialogueSet3D.Text(rp.bagFullKey));
            }
            Show(true, true);
        }

        private void BindGrid(Transform grid, SlotStore3D store)
        {
            if (grid == null) return;
            var have = Numbered(grid, "Slot_");
            for (int i = have.Count; i < store.SlotCount; i++)
            {
                if (P.slot == null) { Debug.LogWarning("[HUD] HudProfile3D.slot не задан — ячеек меньше, чем в сумке/сундуке"); break; }
                var extra = Instantiate(P.slot, grid, false);
                extra.name = "Slot_" + i;
                have.Add(extra.transform);
            }
            for (int i = 0; i < have.Count; i++)
            {
                bool used = i < store.SlotCount;
                have[i].gameObject.SetActive(used);
                if (!used) continue;
                var v = have[i].gameObject.AddComponent<SlotView3D>();
                v.Init(store, i);
                slots.Add(v);
            }
        }

        private void LateUpdate()
        {
            foreach (var v in slots) v.Refresh();
            var shown = Hovered != null ? Hovered : null;
            if (shown == null && InventoryWindow3D.SelStore != null)
                foreach (var v in slots) if (v.Store == InventoryWindow3D.SelStore && v.Index == InventoryWindow3D.SelIndex) shown = v;
            string text = "";
            if (shown != null && !shown.Store[shown.Index].Empty)
            {
                var slot = shown.Store[shown.Index];
                text = string.Format(P.slotHintFormat, Resources3D.Name((ResourceKind3D)slot.kind), slot.count);
            }
            SetText(hint, text);
            var bag = GameSession3D.Instance.Bag;
            if (discard != null) discard.interactable = InventoryWindow3D.SelStore == bag && InventoryWindow3D.SelIndex >= 0;
            if (fullLabel != null)
            {
                int used = 0;
                for (int i = 0; i < bag.SlotCount; i++) if (!bag[i].Empty) used++;
                SetActive(fullLabel, used >= bag.SlotCount);
            }
        }
    }
}
