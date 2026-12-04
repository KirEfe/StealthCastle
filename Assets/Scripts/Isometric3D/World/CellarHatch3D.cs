using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Крышка люка в погреб (дом в пне): «E» у люка — открыть/закрыть. Пока закрыта — стремянка вниз не работает,
    /// а по крышке можно ходить (её коллайдер — пол). Компонент стоит на петлях: крышка — дочерний объект lid,
    /// поворачивается вокруг локальной оси X. Все значения — в инспекторе.
    /// </summary>
    public class CellarHatch3D : WorldInteractable3D
    {
        [Tooltip("Поворотная часть (дочерний объект на линии петель)")]
        [SerializeField] private Transform lid;
        [Tooltip("Угол открытой крышки, градусы (больше 90 — откинута за петли и не падает)")]
        [SerializeField] private float openAngle = 110f;
        [Tooltip("Время открытия/закрытия, с")]
        [SerializeField] private float swingSeconds = 0.6f;
        [SerializeField] private bool startOpen;
        [Tooltip("Ключи подсказок (03 §5): закрыт / открыт")]
        [SerializeField] private string openKey = "prompt.hatch.open";
        [SerializeField] private string closeKey = "prompt.hatch.close";
        [Tooltip("Концы стремянок, которые работают только при открытой крышке (верхний конец спуска в погреб)")]
        [SerializeField] private Ladder3D[] gatedLadders = new Ladder3D[0];
        [Tooltip("Прямоугольник проёма (локально, XZ): стоя на крышке, её не открыть — героиня упала бы в погреб")]
        [SerializeField] private Rect blockedArea = new Rect(-0.6f, -1.2f, 1.2f, 1.2f);
        [Tooltip("Точка, от которой меряется «рядом» (локально): середина крышки — подойти можно с любой стороны, а не только к петлям")]
        [SerializeField] private Vector3 interactionOffset = new Vector3(0f, 0f, -0.6f);
        [Tooltip("Когда крышка открыта, у конца стремянки ближе этого расстояния E — спуск, а не «закрыть люк» (одно нажатие — одно действие)")]
        [SerializeField] private float yieldToLadder = 1.3f;
        [Tooltip("Сборщик ставит люку такой допуск по высоте (в погребе люк не срабатывает), м")]
        [SerializeField] private float hatchHeightRange = 1.2f;

        private bool open;
        private float angle;

        public bool IsOpen => open;

        public void Configure(Transform lidTransform, Ladder3D[] ladders, float reach)
        {
            lid = lidTransform;
            gatedLadders = ladders;
            radius = reach;
            heightRange = hatchHeightRange;
        }

        protected override void Start()
        {
            base.Start();
            open = startOpen;
            angle = open ? openAngle : 0f;
            Apply();
        }

        protected override Vector3 InteractionPoint => transform.TransformPoint(interactionOffset);

        protected override string Prompt => StandsOnLid || NearLadder ? null : DialogueSet3D.Text(open ? closeKey : openKey);

        private bool NearLadder
        {
            get
            {
                if (!open || player == null) return false;
                foreach (var l in gatedLadders)
                {
                    if (l == null) continue;
                    var d = player.transform.position - l.transform.position;
                    if (new Vector2(d.x, d.z).magnitude <= yieldToLadder) return true;
                }
                return false;
            }
        }

        private bool StandsOnLid
        {
            get
            {
                if (player == null) return false;
                var p = transform.InverseTransformPoint(player.transform.position);
                return blockedArea.Contains(new Vector2(p.x, p.z));
            }
        }

        protected override void Interact()
        {
            if (StandsOnLid || NearLadder) return;
            open = !open;
        }

        protected override void Update()
        {
            base.Update();
            float target = open ? openAngle : 0f;
            if (!Mathf.Approximately(angle, target))
            {
                float speed = openAngle / Mathf.Max(0.05f, swingSeconds);
                angle = Mathf.MoveTowards(angle, target, speed * Time.deltaTime);
                Apply();
            }
        }

        private void Apply()
        {
            if (lid != null) lid.localRotation = Quaternion.Euler(angle, 0f, 0f);
            // Спуск — только когда крышка откинута полностью
            bool usable = open && angle >= openAngle - 1f;
            foreach (var l in gatedLadders)
                if (l != null) l.enabled = usable;
        }
    }
}
