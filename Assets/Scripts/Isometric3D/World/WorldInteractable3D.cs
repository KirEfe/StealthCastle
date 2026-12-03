using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// «Подойди и нажми E» в мире (W4–W5): кровать, сундук, позже доска заданий.
    /// Рядом — плашка подсказки над предметом и подсветка (UI.PromptPlates3D, InteractGlint3D — по Focused); E — действие Interact.
    /// Во время затемнения и карточки страницы не работает
    /// </summary>
    public abstract class WorldInteractable3D : MonoBehaviour
    {
        [SerializeField] protected float radius = 2.2f;
        [Tooltip("Разница высот героини и предмета, м: больше — другой этаж, не действует")]
        [SerializeField] protected float heightRange = 2f;

        protected Player.PlayerController3D player;
        private Core.InputSystem3D input;
        private bool near;

        private static float lastNearTime = -10f;

        // Несколько предметов рядом (камин, ниша, Рябина у очага): E и подсказка — только у ближнего с подсказкой.
        // Выбор кадра N действует в кадре N+1 (порядок Update не важен)
        private static WorldInteractable3D bestNow, bestPrev;
        private static float bestNowDistance;
        private static int bestFrame = -1;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() { bestNow = bestPrev = null; bestFrame = -1; lastNearTime = -10f; }

        private static void RollFrame()
        {
            if (bestFrame == Time.frameCount) return;
            bestPrev = bestNow;
            bestNow = null;
            bestNowDistance = float.MaxValue;
            bestFrame = Time.frameCount;
        }

        /// <summary>Героиня у какого-то из них (в этом или прошлом кадре): E — их действие, маскировка молчит</summary>
        public static bool AnyNear => Time.time - lastNearTime < 0.15f;

        /// <summary>Предмет, у которого сейчас подсказка и E (ближний с подсказкой в этом кадре); null — нет. Читать в LateUpdate</summary>
        public static WorldInteractable3D Focused => bestFrame == Time.frameCount && bestNow != null && bestNow.isActiveAndEnabled ? bestNow : null;

        /// <summary>Текст подсказки для HUD («E — открыть»); null — не показывать</summary>
        public string PromptText => Prompt;

        /// <summary>Объём предмета в мире: модели и коллайдеры (включая выключенные модели меток), иначе точка действия с размером fallbackSize</summary>
        public virtual Bounds FocusBounds(float fallbackSize = 1f)
        {
            bool any = false;
            var b = new Bounds(InteractionPoint, Vector3.zero);
            foreach (var r in GetComponentsInChildren<Renderer>())
            {
                if (r is ParticleSystemRenderer || r is TrailRenderer || r is LineRenderer) continue;
                if (any) b.Encapsulate(r.bounds); else { b = r.bounds; any = true; }
            }
            foreach (var c in GetComponentsInChildren<Collider>())
            {
                if (!c.enabled) continue;
                if (any) b.Encapsulate(c.bounds); else { b = c.bounds; any = true; }
            }
            if (!any) b = new Bounds(InteractionPoint, new Vector3(fallbackSize, 0f, fallbackSize));
            return b;
        }

        /// <summary>Текст подсказки; null — не показывать</summary>
        protected abstract string Prompt { get; }
        protected abstract void Interact();

        /// <summary>Откуда меряется расстояние до героини (по умолчанию — сам объект; у люка — середина крышки, а не петли)</summary>
        protected virtual Vector3 InteractionPoint => transform.position;

        protected virtual void Start()
        {
            player = FindFirstObjectByType<Player.PlayerController3D>();
            input = FindFirstObjectByType<Core.InputSystem3D>();
        }

        protected virtual void Update()
        {
            var world = World3D.Current;
            var p = player != null ? player.transform.position - InteractionPoint : Vector3.one * 1000f;
            // По высоте тоже: в доме этажи — с кровати на 1-м нельзя пользоваться доской из погреба (L9)
            RollFrame();
            float distance = new Vector2(p.x, p.z).magnitude;
            near = world != null && !world.Busy && distance <= radius && Mathf.Abs(p.y) <= heightRange;
            if (near) lastNearTime = Time.time;
            bool hasPrompt = near && !string.IsNullOrEmpty(Prompt);
            if (hasPrompt && distance < bestNowDistance) { bestNow = this; bestNowDistance = distance; }
            // Без подсказки (сундук с открытым окном) E работает, только если рядом нет предмета с подсказкой
            bool mine = near && (bestPrev == this || (!hasPrompt && bestPrev == null));
            if (mine && input != null && input.InteractPressed && !UI.PageCard3D.BlocksInput) Interact();
        }
    }
}
