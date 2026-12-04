using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>Ячейка окна (UI_Slot): Icon — вид, Count — стопка, Select — выбрана. ЛКМ/ПКМ — InventoryWindow3D.Click</summary>
    public class SlotView3D : HudView3D, IPointerClickHandler, IPointerEnterHandler, IPointerExitHandler
    {
        public SlotStore3D Store { get; private set; }
        public int Index { get; private set; }
        private Image icon;
        private TMPro.TMP_Text count;
        private Transform select;

        public void Init(SlotStore3D store, int index)
        {
            Store = store;
            Index = index;
            icon = Part<Image>("Icon");
            count = Part<TMPro.TMP_Text>("Count");
            select = Part("Select");
            var back = Part<Image>("Back", false);
            if (back != null) back.raycastTarget = true; // Клик ловит подложка ячейки
            if (icon != null) icon.raycastTarget = false;
            if (count != null) count.raycastTarget = false;
            Refresh();
        }

        public void Refresh()
        {
            if (Store == null) return;
            var slot = Store[Index];
            bool any = !slot.Empty;
            SetSprite(icon, any ? P.IconOf((ResourceKind3D)slot.kind) : null);
            SetActive(count, any);
            if (any) SetText(count, slot.count.ToString());
            SetActive(select, InventoryWindow3D.SelStore == Store && InventoryWindow3D.SelIndex == Index);
        }

        public void OnPointerClick(PointerEventData e)
        {
            if (e.button == PointerEventData.InputButton.Middle) return;
            InventoryWindow3D.Click(Store, Index, e.button == PointerEventData.InputButton.Right);
        }

        public void OnPointerEnter(PointerEventData e) => InventoryWindowView3D.Hovered = this;
        public void OnPointerExit(PointerEventData e) { if (InventoryWindowView3D.Hovered == this) InventoryWindowView3D.Hovered = null; }
    }
}
