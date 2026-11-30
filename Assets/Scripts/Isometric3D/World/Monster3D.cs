using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Расписание монстра (W3) поверх обычного стража. Night — выходит ночью, на рассвете уходит
    /// (если гонится или проверяет — сначала доводит дело до конца, потом исчезает). Always — опасное место, ходит и днём.
    /// Ночные подкрашены фиолетовым: игрок с первого взгляда видит, кто уйдёт с рассветом
    /// </summary>
    [RequireComponent(typeof(Enemies.EnemyAI3D))]
    public class Monster3D : MonoBehaviour
    {
        public enum Schedule { Night, Always }

        [SerializeField] private Schedule schedule = Schedule.Night;
        [SerializeField] private Color nightTint = new Color(0.55f, 0.3f, 0.9f);
        [Tooltip("Ближе этого к героине монстр не появляется: берёт самую дальнюю от неё точку маршрута")]
        [SerializeField] private float minSpawnDistance = 14f;

        private static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        private static readonly int ColorId = Shader.PropertyToID("_Color");

        private Enemies.EnemyAI3D ai;
        private Vector3 home;
        private bool leaving;

        public Schedule ActiveAt => schedule;
        public Enemies.EnemyAI3D AI => ai != null ? ai : ai = GetComponent<Enemies.EnemyAI3D>();
        public bool IsOut => gameObject.activeSelf && !leaving;

        public void SetSchedule(Schedule value) => schedule = value;

        public bool ShouldBeOut(bool night) => schedule == Schedule.Always || night;

        private void Awake()
        {
            home = transform.position;
            if (schedule == Schedule.Night) Tint();
        }

        /// <summary>Выйти: в свою точку, или в дальнюю от героини точку маршрута, если она рядом — нечестно появляться под носом</summary>
        public void Appear(Vector3 playerPosition)
        {
            leaving = false;
            var spot = home;
            var route = AI.Route;
            if (route != null && route.Count > 0 && Flat(spot - playerPosition) < minSpawnDistance)
            {
                float best = -1f;
                for (int i = 0; i < route.Count; i++)
                {
                    var p = route.GetPoint(i);
                    p.y = home.y;
                    float d = Flat(p - playerPosition);
                    if (d > best) { best = d; spot = p; }
                }
            }
            gameObject.SetActive(true);
            AI.ResetForSpawn(spot);
        }

        /// <summary>Уйти: спокойный исчезает сразу, занятый (погоня, проверка, поиск) — когда вернётся к патрулю</summary>
        public void Leave()
        {
            if (!gameObject.activeSelf) return;
            if (AI.CurrentState == Enemies.EnemyAI3D.EnemyState.Patrol) gameObject.SetActive(false);
            else leaving = true;
        }

        private void Update()
        {
            if (leaving && AI.CurrentState == Enemies.EnemyAI3D.EnemyState.Patrol)
            {
                leaving = false;
                gameObject.SetActive(false);
            }
        }

        /// <summary>
        /// Страховка безопасной зоны: монстр физически не заходит на участок (с запасом на радиус тела),
        /// даже если идёт к цели напрямую — без пути по NavMesh страж шагает по прямой
        /// </summary>
        private void FixedUpdate()
        {
            var world = World3D.Current;
            if (world == null) return;
            var zone = world.SafeZone;
            zone.Expand(new Vector3(BodyMargin * 2f, 0f, BodyMargin * 2f));
            if (rb == null) rb = GetComponent<Rigidbody>();
            var p = rb.position;
            if (!zone.Contains(new Vector3(p.x, zone.center.y, p.z))) return;

            // Выталкиваем к ближайшей границе
            float left = p.x - zone.min.x, right = zone.max.x - p.x, back = p.z - zone.min.z, front = zone.max.z - p.z;
            float min = Mathf.Min(Mathf.Min(left, right), Mathf.Min(back, front));
            // С зазором: на самой границе Contains всё ещё true — монстр застрял бы с нулевой скоростью
            const float gap = 0.05f;
            if (min == left) p.x = zone.min.x - gap;
            else if (min == right) p.x = zone.max.x + gap;
            else if (min == back) p.z = zone.min.z - gap;
            else p.z = zone.max.z + gap;
            rb.position = p;
            rb.linearVelocity = Vector3.zero;
        }

        private const float BodyMargin = 1f; // Радиус тела 0,4 + выход за блок NavMesh (до 24,6 м), иначе вытолкнутый монстр не найдёт путь
        private Rigidbody rb;

        private void Tint()
        {
            var block = new MaterialPropertyBlock();
            foreach (var r in GetComponentsInChildren<Renderer>(true))
            {
                // Только тело: манекен или капсула «Visual». Конус обзора, маркер взгляда и индикатор не трогаем
                if (!(r is SkinnedMeshRenderer) && r.name != "Visual") continue;
                // Дух леса со своими материалами не перекрашиваем: оттенок нужен был заготовке-стражу
                if (HasAncestor(r.transform, "SpiritModel")) continue;
                r.GetPropertyBlock(block);
                block.SetColor(BaseColor, nightTint);
                block.SetColor(ColorId, nightTint);
                r.SetPropertyBlock(block);
            }
        }

        private static bool HasAncestor(Transform t, string name)
        {
            for (; t != null; t = t.parent) if (t.name == name) return true;
            return false;
        }

        private static float Flat(Vector3 v) => new Vector2(v.x, v.z).magnitude;
    }
}
