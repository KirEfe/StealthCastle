using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Гнездо анчутков — стая (роль «стая»: много слабых; учит целиться и держать дистанцию; каждая искра стоит маны —
    /// драка со стаей съедает запас на дорогу). Ставится руками в локацию (или F1 «Анчутки рядом»).
    /// Бесенята бродят у гнезда; героиня ближе noticeRadius — стая кружит вокруг неё и бросается по одному
    /// (не больше maxAttackers разом, паузы attackInterval; при горящей свече — реже). Героиня ушла дальше
    /// leashRadius от гнезда, дома или в затемнении — возвращаются. Все развеяны — снова соберутся со сменой суток.
    /// Числа — MorokiProfile3D, раздел «Анчутки»
    /// </summary>
    public class AnchutkaFlock3D : MonoBehaviour
    {
        private static readonly List<AnchutkaFlock3D> all = new List<AnchutkaFlock3D>();
        public static IReadOnlyList<AnchutkaFlock3D> All => all;

        private readonly List<Anchutka3D> imps = new List<Anchutka3D>();
        private Transform hero;
        private float attackTimer;

        /// <summary>Стая охотится на героиню</summary>
        public bool Aggro { get; private set; }
        public int Alive => imps.Count;

        private static MorokiProfile3D.Anchutka P => MorokiProfile3D.Default.anchutka;

        private void OnEnable()
        {
            all.Add(this);
            DayNight3D.OnPhaseChanged += OnPhase;
        }

        private void OnDisable()
        {
            all.Remove(this);
            DayNight3D.OnPhaseChanged -= OnPhase;
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => all.Clear();

        private void Start()
        {
            var player = FindFirstObjectByType<Player.PlayerController3D>();
            hero = player != null ? player.transform : null;
            Spawn();
        }

        /// <summary>Собрать стаю из тумана у гнезда</summary>
        public void Spawn()
        {
            var p = P;
            int count = Random.Range(Mathf.Max(1, p.flockSize.x), Mathf.Max(p.flockSize.x, p.flockSize.y) + 1);
            for (int i = 0; i < count; i++)
            {
                var offset = Random.insideUnitCircle * p.wanderRadius;
                var go = new GameObject("Anchutka " + (imps.Count + 1));
                go.transform.SetParent(transform, false);
                go.transform.position = transform.position + new Vector3(offset.x, 0f, offset.y);
                var imp = go.AddComponent<Anchutka3D>();
                imp.Init(this, hero);
                imps.Add(imp);
            }
            attackTimer = Random.Range(p.attackInterval.x, p.attackInterval.y);
            Core.Telemetry3D.Event("morok_flock").Str("who", "anchutka").Int("count", count).At(transform.position).Send();
        }

        private void Update()
        {
            var p = P;
            if (hero == null || imps.Count == 0) { Aggro = false; return; }
            var heroPos = hero.position;
            var world = World3D.Current;
            bool untouchable = world == null || world.Busy || world.InArrivalGrace || world.IsSafe(heroPos);
            float fromNest = Flat(heroPos - transform.position);
            if (Aggro)
            {
                if (untouchable || fromNest > p.leashRadius) Aggro = false;
            }
            else if (!untouchable && fromNest <= p.leashRadius && Nearest(heroPos) <= p.noticeRadius)
            {
                Aggro = true;
                Core.Telemetry3D.Event("morok_notice").Str("who", "anchutka").Int("count", imps.Count).At(heroPos).Send();
                // Голос стаи со своей стороны (К12): туман его не глушит — игрок слышит угрозу раньше, чем видит
                FxLibrary3D.Spawn(FxLibrary3D.Default.anchutkaVoice, "голос стаи", transform, Vector3.up, Quaternion.identity);
            }
            if (!Aggro) return;

            // Бросаются по одному: пауза, потом свободный бесёнок с круга
            if ((attackTimer -= Time.deltaTime) > 0f) return;
            int attacking = 0;
            foreach (var imp in imps) if (imp.Attacking) attacking++;
            if (attacking >= p.maxAttackers) return;
            var ready = new List<Anchutka3D>();
            var cam = p.dashOnlyOnScreen ? Camera.main : null;
            foreach (var imp in imps) if (imp.CanAttack && (cam == null || OnScreen(cam, imp.transform.position, p.onScreenMargin))) ready.Add(imp);
            if (ready.Count == 0) return;
            ready[Random.Range(0, ready.Count)].BeginAttack();
            var candle = Candle3D.Current;
            float slow = candle != null && candle.Burning ? p.lightAttackSlowdown : 1f;
            attackTimer = Random.Range(p.attackInterval.x, p.attackInterval.y) * slow;
        }

        private static bool OnScreen(Camera cam, Vector3 at, float margin)
        {
            var v = cam.WorldToViewportPoint(at);
            return v.z > 0f && v.x >= margin && v.x <= 1f - margin && v.y >= margin && v.y <= 1f - margin;
        }

        private float Nearest(Vector3 heroPos)
        {
            float best = float.MaxValue;
            foreach (var imp in imps) best = Mathf.Min(best, Flat(heroPos - imp.transform.position));
            return best;
        }

        public void OnDispelled(Anchutka3D imp)
        {
            imps.Remove(imp);
            if (imps.Count == 0)
            {
                Aggro = false;
                Core.Telemetry3D.Event("morok_flock_cleared").Str("who", "anchutka").At(transform.position).Send();
                MorokNotes.Show("Стая анчутков развеяна");
            }
        }

        /// <summary>Смена суток: развеянная стая собирается снова</summary>
        private void OnPhase(bool night)
        {
            if (imps.Count == 0 && P.regrowOnPhaseChange) Spawn();
        }

        /// <summary>Отладка: развеять всю стаю</summary>
        public void DispelAll(string by)
        {
            foreach (var imp in imps.ToArray()) imp.Dispel(by);
        }

        private static float Flat(Vector3 v) { v.y = 0f; return v.magnitude; }

        private void OnDrawGizmos()
        {
            var p = MorokiProfile3D.Default.anchutka;
            Gizmos.color = new Color(1f, 0.45f, 0.1f, 0.8f);
            DrawCircle(p.wanderRadius);
            Gizmos.color = new Color(1f, 0.45f, 0.1f, 0.3f);
            DrawCircle(p.noticeRadius);
        }

        private void DrawCircle(float r)
        {
            var c = transform.position;
            var prev = c + new Vector3(r, 0f, 0f);
            for (int i = 1; i <= 40; i++)
            {
                float a = i * Mathf.PI * 2f / 40f;
                var next = c + new Vector3(Mathf.Cos(a) * r, 0f, Mathf.Sin(a) * r);
                Gizmos.DrawLine(prev, next);
                prev = next;
            }
        }
    }
}
