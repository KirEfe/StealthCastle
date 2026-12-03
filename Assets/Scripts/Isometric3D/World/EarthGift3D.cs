using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Дар Земля (02 §6, К9): в точке под курсором (не дальше earthRange) из земли вырываются корни и держат всех мороков
    /// в круге earthRootsHold секунд — не двигаются и не бросаются, искра развеивает как обычно. Маны не хватает —
    /// не срабатывает и не тратит, корни только вздрагивают. Мост (К10) — этап 5. Числа — WitchcraftProfile3D, вид — FxLibrary3D
    /// </summary>
    public class EarthGift3D : MonoBehaviour, IGift3D
    {
        private Player.PlayerController3D player;
        private float readyAt;
        private static readonly Collider[] hits = new Collider[64];

        private static WitchcraftProfile3D P => WitchcraftProfile3D.Default;
        public string GiftId => SliceKeys3D.GiftEarth;
        public float GiftCost => P.earthRootsCost;

        private void Start() => player = FindFirstObjectByType<Player.PlayerController3D>();

        public void Cast()
        {
            var p = P;
            if (player == null || Time.time < readyAt) return;
            CastAt(Target(p));
        }

        /// <summary>Земля в точку (уже в пределах дальности): мост, если там место моста, иначе корни</summary>
        public void CastAt(Vector3 at)
        {
            var p = P;
            if (Time.time < readyAt) return;
            // Место моста под курсором — Земля растит мост (К10), а не корни
            foreach (var site in BridgeSite3D.All)
                if (!site.Built && site.Covers(at) && site.TryGrow()) { readyAt = Time.time + p.earthRootsCooldown; return; }
            var mana = Mana3D.Current;
            var lib = FxLibrary3D.Default;
            if (mana != null && !mana.Spend(p.earthRootsCost))
            {
                FxLibrary3D.Spawn(lib.earthRootsFizzle, "корни вздрогнули", null, at, Quaternion.identity);
                MorokNotes.Show("Не хватает маны");
                Core.Telemetry3D.Event("gift_fail").Str("gift", GiftId).Str("why", "mana").At(at).Send();
                return;
            }
            readyAt = Time.time + p.earthRootsCooldown;
            FxLibrary3D.Spawn(lib.earthRoots, "корни", null, at, Quaternion.identity);
            int held = 0;
            int n = Physics.OverlapSphereNonAlloc(at, p.earthRootsRadius, hits, ~0, QueryTriggerInteraction.Collide);
            var seen = new System.Collections.Generic.HashSet<Morok3D>();
            for (int i = 0; i < n; i++)
            {
                var morok = hits[i] != null ? hits[i].GetComponentInParent<Morok3D>() : null;
                if (morok == null || !seen.Add(morok)) continue;
                if (morok.Hold(p.earthRootsHold)) held++;
            }
            Core.Telemetry3D.Event("gift_earth_roots").Int("held", held).Num("mana", mana != null ? mana.Value : -1f).At(at).Send();
        }

        /// <summary>Точка на земле под курсором (CursorAim3D — тот же расчёт, что у искры), не дальше earthRange от героини</summary>
        private Vector3 Target(WitchcraftProfile3D p)
        {
            var from = player.transform.position;
            if (!CursorAim3D.GroundPoint(p, from, out var point)) point = from + player.transform.forward * p.earthRange * 0.5f;
            return CursorAim3D.ClampFlat(from, point, p.earthRange);
        }
    }
}
