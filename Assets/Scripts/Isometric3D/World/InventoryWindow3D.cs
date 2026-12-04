using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Окна сумки и сундука (К18, К19, В12): состояние и клики; перенос стопок — SlotStore3D, вид — префабы
    /// UI_BagWindow / UI_ChestWindow (UI.InventoryWindowView3D, ставит Hud3D). Сумка — Tab: ЛКМ — выбрать ячейку,
    /// ЛКМ по другой — перенести стопку целиком (или поменять местами), ПКМ по другой — перенести одну;
    /// «Выбросить» — выбранную стопку сумки. Сундук — E у сундука: обе сетки рядом, перенос в обе стороны, «Выложить всё».
    /// Esc / Tab — закрыть. Пока окно открыто, героиня стоит, ЛКМ не применяет дар. Затемнение закрывает окно
    /// </summary>
    public class InventoryWindow3D : MonoBehaviour
    {
        private static bool open, withChest;
        private static UI.InventoryWindowView3D view;

        /// <summary>Выбранная ячейка (null — ничего)</summary>
        public static SlotStore3D SelStore { get; private set; }
        public static int SelIndex { get; private set; } = -1;

        public static bool IsOpen => open;
        public static bool WithChest => withChest;

        private void OnDestroy() => Close();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() { open = false; view = null; SelStore = null; SelIndex = -1; }

        public static void Open(bool chest)
        {
            if (open) return;
            view = UI.InventoryWindowView3D.Create(chest);
            if (view == null) return; // Нет HUD или префаба — окна нет (предупреждение уже было)
            open = true;
            withChest = chest;
            Deselect();
            SetPlayerInput(false);
            Core.Telemetry3D.Event(chest ? "chest_open" : "bag_open").Send();
        }

        public static void Close()
        {
            if (!open) return;
            open = false;
            Deselect();
            if (view != null) Destroy(view.gameObject);
            view = null;
            SetPlayerInput(true);
        }

        private static void Deselect() { SelStore = null; SelIndex = -1; }

        private static void SetPlayerInput(bool on)
        {
            var player = FindFirstObjectByType<Player.PlayerController3D>();
            if (player != null) player.SetInputEnabled(on);
        }

        /// <summary>Клик по ячейке окна: right — ПКМ (перенести одну)</summary>
        public static void Click(SlotStore3D store, int index, bool right)
        {
            if (!open || store == null || index < 0 || index >= store.SlotCount) return;
            if (SelStore == null || SelIndex < 0)
            {
                if (!store[index].Empty && !right) { SelStore = store; SelIndex = index; }
                return;
            }
            if (SelStore == store && SelIndex == index) { Deselect(); return; }
            SlotStore3D.Move(SelStore, SelIndex, store, index, right);
            if (!right || SelStore[SelIndex].Empty) Deselect();
        }

        /// <summary>«Выбросить» — выбранную стопку сумки</summary>
        public static void DiscardSelected()
        {
            var bag = GameSession3D.Instance.Bag;
            if (!open || SelStore != bag || SelIndex < 0) return;
            var gone = bag.Discard(SelIndex);
            Core.Telemetry3D.Event("bag_discard").Str("kind", ((ResourceKind3D)gone.kind).ToString()).Int("count", gone.count).Send();
            Deselect();
        }

        /// <summary>«Выложить всё» — сумку в сундук</summary>
        public static void DepositAll()
        {
            if (!open || !withChest) return;
            Inventory3D.Current?.DepositAll();
            Deselect();
        }

        private void Update()
        {
            if (!open) return;
            var kb = UnityEngine.InputSystem.Keyboard.current;
            if (kb != null && kb.escapeKey.wasPressedThisFrame) Close();
            var world = World3D.Current;
            if (world != null && world.Busy) Close(); // Затемнение («морок забирает», кружение, конец среза) — окно закрывается
        }
    }
}
