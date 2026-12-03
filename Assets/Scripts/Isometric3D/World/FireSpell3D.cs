using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Первое заклинание — огненная искра (дар Рябины, CONCEPT «Магия и бой»). ЛКМ — бросить искру в точку под курсором
    /// (цель или земля — CursorAim3D). Стоит маны. Попала в морока (Morok3D) — развеивает его (вернётся
    /// со сменой суток); попала в алтарь с задутой свечой — зажигает её; в стену или дерево — гаснет.
    /// Добавляется в игре сам (World3D). Числа полёта и попадания — WitchcraftProfile3D;
    /// вид — префаб FX_FireSpark (Assets/Prefabs/Isometric3D/FX, ссылка — FxLibrary3D)
    /// </summary>
    public class FireSpell3D : MonoBehaviour, IGift3D
    {
        [Tooltip("Префаб искры; пусто — из FxLibrary3D")]
        [SerializeField] private GameObject sparkPrefab;

        private static WitchcraftProfile3D P => WitchcraftProfile3D.Default;
        private Player.PlayerController3D player;
        private Core.InputSystem3D input;
        private float readyAt;
        private readonly List<Spark> sparks = new List<Spark>();
        private readonly Collider[] hits = new Collider[16];
        private string note;
        private float noteTime = -10f;

        private class Spark
        {
            public Transform body;
            public FxProjectile3D fx;
            public Vector3 dir;
            public float travelled;
        }

        public static FireSpell3D Current { get; private set; }
        private void Awake() => Current = this;
        private void OnDestroy() { if (Current == this) Current = null; }

        private void Start()
        {
            player = FindFirstObjectByType<Player.PlayerController3D>();
            if (player == null) { enabled = false; return; }
            input = FindFirstObjectByType<Core.InputSystem3D>();
        }

        private void Update()
        {
            var world = World3D.Current;
            bool pressed = input != null ? input.AttackPressed : Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame;
            bool blocked = world != null && world.Busy;
            // ЛКМ теперь разводит Gifts3D (активный дар, К11); без него — как раньше
            if (pressed && !blocked && GetComponent<Gifts3D>() == null) Cast();
            for (int i = sparks.Count - 1; i >= 0; i--)
            {
                var s = sparks[i];
                if (s.body == null) { sparks.RemoveAt(i); continue; }
                var end = Fly(s);
                if (end == Flight.Flying) continue;
                if (s.fx != null) s.fx.Release(end == Flight.Hit);
                else Destroy(s.body.gameObject);
                sparks.RemoveAt(i);
            }
        }

        // --- Дар Огонь (IGift3D) ---
        public string GiftId => SliceKeys3D.GiftFire;
        public float GiftCost => P.fireManaCost;

        public void Cast()
        {
            var p = P;
            if (player == null || Time.time < readyAt) return;
            var mana = Mana3D.Current;
            if (mana != null && !mana.Spend(p.fireManaCost)) { Note("Не хватает маны"); return; }
            readyAt = Time.time + p.fireCooldown;
            var origin = Feet() + Vector3.up * p.fireHeight;
            var dir = Aim(p, origin);
            player.FaceFor(dir, p.fireFaceSeconds); // Сразу лицом к цели (Diablo, Hades, PoE), искра — у неё спереди
            var at = origin + dir * p.fireSpawnAhead;
            var cast = FxLibrary3D.Default.fireCast;
            if (cast != null) FxLibrary3D.Spawn(cast, "вспышка запуска искры", null, at, Quaternion.LookRotation(dir));
            var made = Make(at, dir);
            if (made != null) { made.travelled = p.fireSpawnAhead; sparks.Add(made); }
            Core.Telemetry3D.Event("spell_fire").Num("mana", mana != null ? mana.Value : -1f).At(player.transform.position).Send();
        }

        /// <summary>
        /// Куда летит искра (CursorAim3D, тот же расчёт, что у корней Земли): цель под курсором (или рядом — fireAimStickRadius),
        /// иначе точка на земле. Летит в её сторону с высоты пояса (fireHeight) параллельно земле — низкие цели ловит
        /// столбик попадания — и дальше, до первой преграды или за край экрана. Нет камеры — вперёд, куда смотрит героиня
        /// </summary>
        private Vector3 Aim(WitchcraftProfile3D p, Vector3 origin)
        {
            if (CursorAim3D.GroundPoint(p, Feet(), out var ground))
            {
                bool target = CursorAim3D.SparkTarget(p, ground, p.fireAimStickRadius, player.transform, out var aim);
                var d = (target ? aim : ground) - origin;
                d.y = 0f;
                if (d.sqrMagnitude > 0.01f) return d.normalized;
            }
            var f = player.transform.forward; f.y = 0f;
            return f.sqrMagnitude > 0.01f ? f.normalized : Vector3.forward;
        }

        /// <summary>Ступни героини: низ её коллайдера. Позиция героини — центр капсулы (~0,9 м над землёй), от неё высота пояса уехала бы к голове</summary>
        private Vector3 Feet()
        {
            var pos = player.transform.position;
            var col = player.GetComponent<Collider>();
            if (col != null && col.enabled) pos.y = col.bounds.min.y;
            return pos;
        }

        private Spark Make(Vector3 at, Vector3 dir)
        {
            var go = FxLibrary3D.Spawn(FxLibrary3D.Pick(sparkPrefab, FxLibrary3D.Default.fireSpark), "искра", null, at, Quaternion.LookRotation(dir));
            if (go == null) return null;
            return new Spark { body = go.transform, fx = go.GetComponent<FxProjectile3D>(), dir = dir };
        }

        private enum Flight { Flying, Hit, Expired }

        /// <summary>Шаг полёта: летит дальше или кончилась (цель, преграда, край экрана) — всегда со вспышкой</summary>
        private Flight Fly(Spark s)
        {
            var p = P;
            float step = p.fireSpeed * Time.deltaTime;
            s.body.position += s.dir * step;
            s.travelled += step;
            // Столбик от искры вниз почти до земли: попадает и в низкий алтарь, и в зверя ниже по склону.
            // Землю (слой Ground) здесь не считаем — это поиск целей
            var top = s.body.position;
            var bottom = top - Vector3.up * Mathf.Max(0f, p.fireHeight - p.fireHitRadius);
            int groundLayer = LayerMask.NameToLayer("Ground");
            int mask = groundLayer >= 0 ? ~(1 << groundLayer) : ~0;
            int n = Physics.OverlapCapsuleNonAlloc(bottom, top, p.fireHitRadius, hits, mask, QueryTriggerInteraction.Collide);
            for (int i = 0; i < n; i++)
            {
                var c = hits[i];
                if (c == null || c.transform.IsChildOf(player.transform)) continue;
                var morok = c.GetComponentInParent<Morok3D>();
                if (morok != null)
                {
                    if (morok.Dispelled) continue; // Уже дымится — летим дальше
                    Core.Telemetry3D.Event("spell_hit").Str("target", morok.name).At(morok.transform.position).Send();
                    morok.Dispel("spark");
                    return Flight.Hit;
                }
                var altar = c.GetComponentInParent<Altar3D>();
                if (altar != null) { if (altar.Relight()) Note("Искра зажгла свечу на алтаре"); return Flight.Hit; }
                var target = c.GetComponentInParent<ISparkTarget3D>(); // Огонь-маяк, очаг пролога
                if (target != null && target.TakeSpark()) return Flight.Hit;
            }
            // Преграда — только если в этом шаге не задета цель, и только у самого огонька (fireObstacleRadius):
            // широкий столбик попадания в тесном доме гасил искру о кресло и столбы полатей раньше очага (2026-12-02)
            // Земля здесь — тоже преграда: склон выше пояса гасит искру, а не прячет её в холме до края экрана
            n = Physics.OverlapSphereNonAlloc(top, p.fireObstacleRadius, hits, ~0, QueryTriggerInteraction.Ignore);
            for (int i = 0; i < n; i++)
            {
                var c = hits[i];
                if (c == null || c.isTrigger || c.transform.IsChildOf(player.transform)) continue;
                if (c.GetComponentInParent<Morok3D>() != null) continue; // Дымящийся морок — летим дальше
                return Flight.Hit; // Стена, дерево, камень
            }
            // За краем экрана (fireScreenMargin) — гаснет со вспышкой; fireRange — предел на случай без камеры
            var cam = Camera.main;
            if (cam != null)
            {
                var v = cam.WorldToViewportPoint(top);
                float m = p.fireScreenMargin;
                if (v.z <= 0f || v.x < -m || v.x > 1f + m || v.y < -m || v.y > 1f + m) return Flight.Hit;
            }
            if (s.travelled >= p.fireRange) return Flight.Hit;
            return Flight.Flying;
        }

        private void Note(string text) { note = text; noteTime = Time.time; }

        /// <summary>Строка для полоски маны</summary>
        public string StateText
        {
            get
            {
                string recent = Time.time - noteTime < 2.5f ? $"  <color=#FFB070>{note}</color>" : "";
                return $"[ЛКМ] искра −{P.fireManaCost:0}{recent}";
            }
        }
    }
}
