using System.Collections.Generic;
using UnityEngine;
using UnityEngine.InputSystem;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Первое заклинание — огненная искра (дар Рябины, CONCEPT «Магия и бой»). ЛКМ — бросить искру туда, куда
    /// указывает курсор. Стоит маны. Попала во врага — снимает с него морок (враг развеивается, вернётся
    /// со сменой суток); попала в алтарь с задутой свечой — зажигает её; в стену или дерево — гаснет.
    /// Добавляется в игре сам (World3D). Числа полёта и попадания — WitchcraftProfile3D;
    /// вид — префаб FX_FireSpark (Assets/Prefabs/Isometric3D/FX, ссылка — FxLibrary3D)
    /// </summary>
    public class FireSpell3D : MonoBehaviour
    {
        [Tooltip("Префаб искры; пусто — из FxLibrary3D")]
        [SerializeField] private GameObject sparkPrefab;

        private static WitchcraftProfile3D P => WitchcraftProfile3D.Default;
        private Player.PlayerController3D player;
        private Mechanics.DisguiseSystem3D disguise;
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
            disguise = player.GetComponent<Mechanics.DisguiseSystem3D>();
            input = FindFirstObjectByType<Core.InputSystem3D>();
        }

        private void Update()
        {
            var world = World3D.Current;
            bool pressed = input != null ? input.AttackPressed : Mouse.current != null && Mouse.current.leftButton.wasPressedThisFrame;
            bool blocked = (world != null && world.Busy) || (disguise != null && (disguise.IsSelecting || disguise.IsDisguised));
            if (pressed && !blocked) TryCast();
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

        private void TryCast()
        {
            var p = P;
            if (Time.time < readyAt) return;
            var mana = Mana3D.Current;
            if (mana != null && !mana.Spend(p.fireManaCost)) { Note("Не хватает маны"); return; }
            readyAt = Time.time + p.fireCooldown;
            var origin = player.transform.position + Vector3.up * p.fireHeight;
            var dir = AimDirection(origin);
            var spark = Make(origin + dir * 0.4f, dir);
            if (spark != null) sparks.Add(spark);
            Core.Telemetry3D.Event("spell_fire").Num("mana", mana != null ? mana.Value : -1f).At(player.transform.position).Send();
        }

        /// <summary>Курсор на земле (плоскость на высоте полёта); нет камеры — куда смотрит героиня</summary>
        private Vector3 AimDirection(Vector3 origin)
        {
            var cam = Camera.main;
            var mouse = Mouse.current;
            if (cam != null && mouse != null)
            {
                var ray = cam.ScreenPointToRay(mouse.position.ReadValue());
                var plane = new Plane(Vector3.up, origin);
                if (plane.Raycast(ray, out float enter))
                {
                    var d = ray.GetPoint(enter) - origin;
                    d.y = 0f;
                    if (d.sqrMagnitude > 0.01f) return d.normalized;
                }
            }
            var f = player.transform.forward; f.y = 0f;
            return f.sqrMagnitude > 0.01f ? f.normalized : Vector3.forward;
        }

        private Spark Make(Vector3 at, Vector3 dir)
        {
            var go = FxLibrary3D.Spawn(FxLibrary3D.Pick(sparkPrefab, FxLibrary3D.Default.fireSpark), "искра", null, at, Quaternion.LookRotation(dir));
            if (go == null) return null;
            return new Spark { body = go.transform, fx = go.GetComponent<FxProjectile3D>(), dir = dir };
        }

        private enum Flight { Flying, Hit, Expired }

        /// <summary>Шаг полёта: летит дальше, попала или догорела</summary>
        private Flight Fly(Spark s)
        {
            var p = P;
            float step = p.fireSpeed * Time.deltaTime;
            s.body.position += s.dir * step;
            s.travelled += step;
            if (s.travelled >= p.fireRange) return Flight.Expired;
            // Столбик от искры вниз почти до земли: попадает и в низкий алтарь, и в зверя ниже по склону.
            // Землю (слой Ground) не считаем — искра летит над рельефом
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
                var enemy = c.GetComponentInParent<Enemies.EnemyAI3D>();
                if (enemy != null) { Dispel(enemy); return Flight.Hit; }
                var altar = c.GetComponentInParent<Altar3D>();
                if (altar != null) { if (altar.Relight()) Note("Искра зажгла свечу на алтаре"); return Flight.Hit; }
                if (!c.isTrigger) return Flight.Hit; // Стена, дерево, камень
            }
            return Flight.Flying;
        }

        /// <summary>Снять морок: враг развеивается (монстр вернётся со сменой суток)</summary>
        private void Dispel(Enemies.EnemyAI3D enemy)
        {
            Core.Telemetry3D.Event("spell_hit").Str("target", enemy.name).At(enemy.transform.position).Send();
            Note("Морок развеян");
            var monster = enemy.GetComponent<Monster3D>();
            if (monster != null) { enemy.GiveUpChase(); monster.gameObject.SetActive(false); }
            else enemy.SilentKill();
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
