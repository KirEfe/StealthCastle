using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Зона, где медальон теплеет (К14): героиня внутри круга — HUD показывает тёплый медальон. Первый раз — флаг и телеметрия.
    /// Жест героини — когда будет анимация. Настройки — SliceProfile3D.Medallion. Вешает SliceProfile3D.Bind
    /// </summary>
    public class MedallionZone3D : MonoBehaviour
    {
        /// <summary>Героиня сейчас в какой-то зоне медальона</summary>
        public static bool Warm { get; private set; }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => Warm = false;

        private SliceProfile3D.Medallion data;
        private Player.PlayerController3D player;
        private bool inside;

        public void Init(SliceProfile3D.Medallion zone) => data = zone;

        private void Start() => player = FindFirstObjectByType<Player.PlayerController3D>();

        private void Update()
        {
            if (data == null || player == null) return;
            var d = player.transform.position - transform.position;
            bool now = new Vector2(d.x, d.z).magnitude <= data.radius;
            if (now == inside) return;
            inside = now;
            Warm = now;
            if (!now) return;
            var s = GameSession3D.Instance;
            Core.Telemetry3D.Event("medallion_warm").Str("zone", name).Bool("first", !s.HasFlag(data.flag)).At(player.transform.position).Send();
            s.SetFlag(data.flag);
        }

        private void OnDisable()
        {
            if (inside) Warm = false;
            inside = false;
        }
    }
}
