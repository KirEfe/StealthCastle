using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Сумка героини в сцене (К18): сбор в сумку, окно сумки по действию Bag. Вид — HUD на префабах: сумка «3/6» и «+1»
    /// (UI.BagHudView3D слушает Gathered/Refused), окна — InventoryWindow3D. Ячейки и стопки — GameSession3D.Bag / Chest
    /// (SlotStore3D, логика без отрисовки).
    /// «Морок забирает» → содержимое уже ушло в узелок (World3D.MorokTakes), здесь сумка очищается
    /// </summary>
    public class Inventory3D : MonoBehaviour
    {
        public static Inventory3D Current { get; private set; }

        private static GameSession3D S => GameSession3D.Instance;
        private static ResourcesProfile3D P => ResourcesProfile3D.Default;
        private Core.InputSystem3D input;

        /// <summary>Что-то легло в сумку: вид и сколько (HUD: «+N» над сумкой)</summary>
        public static event System.Action<ResourceKind3D, int> Gathered;
        /// <summary>Поднять нельзя — сумка полна (HUD: вспышка и «Сумка полна»)</summary>
        public static event System.Action Refused;

        /// <summary>Отказ «сумка полна» откуда угодно (узелок не влез)</summary>
        public static void Refuse() => Refused?.Invoke();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() { Gathered = null; Refused = null; }

        public int Carried(ResourceKind3D kind) => S.Bag.Count((int)kind);
        public int CarriedTotal => S.Bag.Total;

        private void Awake()
        {
            Current = this;
            if (GetComponent<InventoryWindow3D>() == null) gameObject.AddComponent<InventoryWindow3D>(); // Окна сумки и сундука (префабы HUD)
        }

        private void Start()
        {
            input = FindFirstObjectByType<Core.InputSystem3D>();
            S.FitStores();
        }

        private void OnEnable() => World3D.OnCarriedLost += LoseCarried;
        private void OnDisable() => World3D.OnCarriedLost -= LoseCarried;
        private void OnDestroy() { if (Current == this) Current = null; }

        private void Update()
        {
            var world = World3D.Current;
            bool bagKey = input != null ? input.BagPressed : UnityEngine.InputSystem.Keyboard.current != null && UnityEngine.InputSystem.Keyboard.current.tabKey.wasPressedThisFrame;
            if (!bagKey || (world != null && world.Busy) || UI.PageCard3D.BlocksInput || UI.EndCard3D.IsOpen) return;
            if (InventoryWindow3D.IsOpen) InventoryWindow3D.Close();
            else InventoryWindow3D.Open(false);
        }

        /// <summary>Собрать в сумку. Возвращает, сколько легло; 0 — «Сумка полна»</summary>
        public int Gather(ResourceKind3D kind, int amount, Vector3 position)
        {
            int put = S.Bag.Add((int)kind, amount);
            var dayNight = DayNight3D.Current;
            Core.Telemetry3D.Event(put > 0 ? "pickup" : "pickup_full")
                .Str("kind", kind.ToString()).Int("count", put)
                .Str("phase", dayNight != null && dayNight.IsNight ? "night" : "day")
                .At(position).Send();
            if (put > 0) Gathered?.Invoke(kind, put);
            else Refused?.Invoke();
            return put;
        }

        /// <summary>Всё из сумки — в сундук: к таким же стопкам, потом в свободные ячейки (К19)</summary>
        public int DepositAll()
        {
            int moved = SlotStore3D.MoveAll(S.Bag, S.Chest);
            if (moved > 0) Core.Telemetry3D.Event("deposit").Int("count", moved).Send();
            return moved;
        }

        private void LoseCarried()
        {
            Core.Telemetry3D.Event("carried_lost").Int("count", CarriedTotal).Send();
            S.Bag.Clear();
        }
    }
}
