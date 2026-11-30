using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// «Подойди и нажми E» в мире (W4–W5): кровать, сундук, позже доска заданий.
    /// Рядом — подсказка внизу экрана; E — действие Interact. Во время затемнения не работает
    /// </summary>
    public abstract class WorldInteractable3D : MonoBehaviour
    {
        [SerializeField] protected float radius = 2.2f;
        [Tooltip("Разница высот героини и предмета, м: больше — другой этаж, не действует")]
        [SerializeField] protected float heightRange = 2f;

        protected Player.PlayerController3D player;
        private Core.InputSystem3D input;
        private GUIStyle style;
        private bool near;

        private static float lastNearTime = -10f;

        /// <summary>Героиня у какого-то из них (в этом или прошлом кадре): E — их действие, маскировка молчит</summary>
        public static bool AnyNear => Time.time - lastNearTime < 0.15f;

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
            near = world != null && !world.Busy && new Vector2(p.x, p.z).magnitude <= radius && Mathf.Abs(p.y) <= heightRange;
            if (near) lastNearTime = Time.time;
            if (near && input != null && input.InteractPressed) Interact();
        }

        private void OnGUI()
        {
            if (!near) return;
            string text = Prompt;
            if (string.IsNullOrEmpty(text)) return;
            if (style == null)
            {
                style = new GUIStyle(GUI.skin.box) { fontSize = Mathf.RoundToInt(Screen.height / 36f), alignment = TextAnchor.MiddleCenter, wordWrap = true };
                style.normal.textColor = Color.white;
            }
            int lines = text.Split('\n').Length;
            float w = Screen.height * 0.75f, h = style.fontSize * 1.45f * lines + style.fontSize;
            GUI.Box(new Rect((Screen.width - w) * 0.5f, Screen.height * 0.92f - h, w, h), text, style);
        }
    }
}
