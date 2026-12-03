using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// ВРЕМЕННОЕ окно сумки и сундука на OnGUI (К18, К19) — только отрисовка и клики, вся логика в SlotStore3D.
    /// Уйдёт, когда визуал нарисует окна. Сумка: ЛКМ — выбрать ячейку, ЛКМ по другой — перенести стопку целиком
    /// (или поменять местами), ПКМ по другой — перенести одну; «Выбросить» — выбранную стопку сумки.
    /// С сундуком (E у сундука) — обе сетки рядом, перенос в обе стороны, «Выложить всё». Esc / Bag — закрыть.
    /// Пока окно открыто, героиня стоит, ЛКМ не применяет дар
    /// </summary>
    public class InventoryWindow3D : MonoBehaviour
    {
        private static InventoryWindow3D current;
        private static bool open, withChest;
        private static SlotStore3D selStore;
        private static int selIndex = -1;

        public static bool IsOpen => open;

        private GUIStyle cell, cellSel, head, button;

        private void Awake() => current = this;
        private void OnDestroy() { if (current == this) { current = null; Close(); } }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() { open = false; selStore = null; selIndex = -1; }

        public static void Open(bool chest)
        {
            open = true;
            withChest = chest;
            selStore = null; selIndex = -1;
            SetPlayerInput(false);
            Core.Telemetry3D.Event(chest ? "chest_open" : "bag_open").Send();
        }

        public static void Close()
        {
            if (!open) return;
            open = false;
            selStore = null; selIndex = -1;
            SetPlayerInput(true);
        }

        private static void SetPlayerInput(bool on)
        {
            var player = FindFirstObjectByType<Player.PlayerController3D>();
            if (player != null) player.SetInputEnabled(on);
        }

        private void Update()
        {
            if (!open) return;
            var kb = UnityEngine.InputSystem.Keyboard.current;
            if (kb != null && kb.escapeKey.wasPressedThisFrame) Close();
            var world = World3D.Current;
            if (world != null && world.Busy) Close(); // Затемнение («морок забирает», кружение) — окно закрывается
        }

        private void OnGUI()
        {
            if (!open) return;
            var s = GameSession3D.Instance;
            var p = ResourcesProfile3D.Default;
            float k = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(k, k, 1f));
            if (cell == null)
            {
                cell = new GUIStyle(GUI.skin.box) { fontSize = 13, alignment = TextAnchor.MiddleCenter, wordWrap = true };
                cell.normal.textColor = Color.white;
                cellSel = new GUIStyle(cell) { fontStyle = FontStyle.Bold };
                cellSel.normal.textColor = new Color(1f, 0.85f, 0.4f);
                head = new GUIStyle(GUI.skin.label) { fontSize = 18, fontStyle = FontStyle.Bold };
                head.normal.textColor = new Color(0.95f, 0.9f, 0.75f);
                button = new GUIStyle(GUI.skin.button) { fontSize = 14 };
            }
            float w = Screen.width / k;
            float size = 64f, gap = 6f;
            int cols = 6;
            float x0 = withChest ? w * 0.5f - (cols * (size + gap)) - 30f : w * 0.5f - cols * (size + gap) * 0.5f;
            DrawGrid(s.Bag, DialogueSet3D.Text(p.bagTitleKey), x0, 160f, cols, size, gap);
            float by = 160f + 34f + Rows(s.Bag, cols) * (size + gap) + 10f;
            if (selStore == s.Bag && selIndex >= 0 && GUI.Button(new Rect(x0, by, 140f, 30f), DialogueSet3D.Text(p.discardKey), button))
            {
                var gone = s.Bag.Discard(selIndex);
                Core.Telemetry3D.Event("bag_discard").Str("kind", ((ResourceKind3D)gone.kind).ToString()).Int("count", gone.count).Send();
                selStore = null; selIndex = -1;
            }
            if (withChest)
            {
                float cx = w * 0.5f + 30f;
                DrawGrid(s.Chest, DialogueSet3D.Text(p.chestTitleKey), cx, 160f, cols, size, gap);
                if (GUI.Button(new Rect(x0 + 150f, by, 160f, 30f), DialogueSet3D.Text(p.depositAllKey), button))
                {
                    Inventory3D.Current?.DepositAll();
                    selStore = null; selIndex = -1;
                }
            }
            GUI.matrix = Matrix4x4.identity;
        }

        private static int Rows(SlotStore3D store, int cols) => (store.SlotCount + cols - 1) / cols;

        private void DrawGrid(SlotStore3D store, string title, float x0, float y0, int cols, float size, float gap)
        {
            GUI.Label(new Rect(x0, y0, 300f, 28f), title, head);
            var e = Event.current;
            for (int i = 0; i < store.SlotCount; i++)
            {
                var r = new Rect(x0 + (i % cols) * (size + gap), y0 + 34f + (i / cols) * (size + gap), size, size);
                var slot = store[i];
                string text = slot.Empty ? "" : $"{Resources3D.Name((ResourceKind3D)slot.kind)}\n{slot.count}";
                bool sel = selStore == store && selIndex == i;
                GUI.Box(r, text, sel ? cellSel : cell);
                if (e.type != EventType.MouseDown || !r.Contains(e.mousePosition)) continue;
                bool one = e.button == 1;
                if (selStore == null || selIndex < 0)
                {
                    if (!slot.Empty && !one) { selStore = store; selIndex = i; }
                }
                else if (sel) { selStore = null; selIndex = -1; }
                else
                {
                    SlotStore3D.Move(selStore, selIndex, store, i, one);
                    if (!one || selStore[selIndex].Empty) { selStore = null; selIndex = -1; }
                }
                e.Use();
            }
        }
    }
}
