using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Кружение Лешего (К2) и его огни-маяки (К3). Героиня вошла в круг луга — «луг найден»; пока не горят все маяки,
    /// выход из круга в затемнении возвращает её к примете (метка возврата), камера переносится в темноте — без рывка.
    /// Первый возврат — реплика героини. Маяки (Beacon3D) вешаются здесь же. Настройки — SliceProfile3D.Circle.
    /// Вид (В2): пока кружение не снято — FxLibrary3D.loopWhirl в центре круга; снято — он гаснет, на его месте loopWhirlStop
    /// </summary>
    public class LoopCircle3D : MonoBehaviour
    {
        private SliceProfile3D.Circle data;
        private Transform back;
        private readonly List<Beacon3D> beacons = new List<Beacon3D>();
        private Player.PlayerController3D player;
        private bool inside;
        private GameObject whirl;

        public void Init(SliceProfile3D.Circle circle, Transform returnPoint, List<Transform> beaconMarks)
        {
            data = circle;
            back = returnPoint;
            beacons.Clear();
            foreach (var mark in beaconMarks)
            {
                var b = mark.GetComponent<Beacon3D>();
                if (b == null) b = mark.gameObject.AddComponent<Beacon3D>();
                b.Init(this, circle);
                beacons.Add(b);
            }
            if (whirl == null && !GameSession3D.Instance.HasFlag(circle.offFlag))
            {
                var prefab = FxLibrary3D.PickOrPlaceholder(FxLibrary3D.Default.loopWhirl, null, nameof(FxLibrary3D.loopWhirl));
                if (prefab != null)
                {
                    // Дочерним к метке нельзя — метки бывают растянутыми коробками; в мир, в центр круга на земле
                    whirl = FxLibrary3D.Spawn(prefab, "кружение", null, Center(), Quaternion.identity);
                    FxLibrary3D.Fit(whirl, circle.radius / circle.whirlFxBaseRadius, 1f);
                }
            }
        }

        private Vector3 Center()
        {
            var p = transform.position;
            return Physics.Raycast(p + Vector3.up * data.radius, Vector3.down, out var hit, data.radius * 2f, Core.GroundFollow3D.GroundMask, QueryTriggerInteraction.Ignore)
                ? hit.point : p;
        }

        /// <summary>Кружение снято: вид гаснет, листья ложатся (разовый эффект)</summary>
        private void StopWhirl()
        {
            if (whirl == null) return;
            var at = whirl.transform.position;
            Destroy(whirl);
            whirl = null;
            var stop = FxLibrary3D.Default.loopWhirlStop;
            if (stop != null) FxLibrary3D.Fit(FxLibrary3D.Spawn(stop, "кружение снято", null, at, Quaternion.identity), data.radius / data.whirlFxBaseRadius, 1f);
        }

        private void OnDestroy()
        {
            if (whirl != null) Destroy(whirl);
        }

        private void Start() => player = FindFirstObjectByType<Player.PlayerController3D>();

        /// <summary>Маяк зажжён: счётчик задания; горят все — кружение снято навсегда</summary>
        public void OnBeaconLit(Beacon3D beacon)
        {
            var s = GameSession3D.Instance;
            int lit = 0;
            foreach (var b in beacons) if (b.Lit) lit++;
            s.SetCounter(data.beaconCounter, lit);
            Core.Telemetry3D.Event("beacon_lit").Str("beacon", beacon.name).Int("lit", lit).Int("of", beacons.Count).At(beacon.transform.position).Send();
            if (lit >= beacons.Count && !s.HasFlag(data.offFlag))
            {
                s.SetFlag(data.offFlag);
                Core.Telemetry3D.Event("loop_off").At(transform.position).Send();
            }
        }

        private void Update()
        {
            if (data == null) return;
            var s = GameSession3D.Instance;
            if (whirl != null && s.HasFlag(data.offFlag)) StopWhirl(); // Флаг мог поставить и не маяк (отладка F1)
            if (player == null) return;
            var world = World3D.Current;
            if (world == null || world.Busy) return;
            var d = player.transform.position - transform.position;
            float dist = new Vector2(d.x, d.z).magnitude;
            if (dist <= data.radius)
            {
                inside = true;
                if (!s.HasFlag(data.foundFlag)) s.SetFlag(data.foundFlag);
                return;
            }
            if (!inside || dist <= data.radius + data.exitMargin) return;
            inside = false;
            if (s.HasFlag(data.offFlag)) return;
            // Кружение: в темноте — к примете, лицом к лугу
            Core.Telemetry3D.Event("loop_return").At(player.transform.position).Send();
            world.FadeMove(back, data.fadeSeconds, data.holdSeconds, () =>
            {
                inside = true; // Метка возврата внутри круга
                if (s.HasFlag(data.firstReturnFlag)) return;
                s.SetFlag(data.firstReturnFlag);
                UI.SpeechView3D.Say(DialogueSet3D.Speaker(data.firstReturnKey), DialogueSet3D.Text(data.firstReturnKey));
            });
        }

        private void OnDrawGizmosSelected()
        {
            if (data == null) return;
            Gizmos.color = new Color(0.6f, 0.9f, 0.4f);
            const int n = 48;
            for (int i = 0; i < n; i++)
            {
                float a0 = i * Mathf.PI * 2f / n, a1 = (i + 1) * Mathf.PI * 2f / n;
                Gizmos.DrawLine(transform.position + new Vector3(Mathf.Cos(a0), 0f, Mathf.Sin(a0)) * data.radius,
                                transform.position + new Vector3(Mathf.Cos(a1), 0f, Mathf.Sin(a1)) * data.radius);
            }
        }
    }
}
