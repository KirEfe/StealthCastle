using TMPro;
using UnityEngine;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Карточка страницы на весь экран (К8, К25; 02 §16 п. 11): префаб по дару страницы (HudProfile3D.pageCards), тексты — в Title/Body/Who/Gift.
    /// Игра на паузе, пока открыта; закрыть — E, пробел, Esc или ЛКМ, не раньше SliceProfile3D.cardMinSeconds.
    /// Сцена выгружается с открытой карточкой — карточка закрывается (пауза не остаётся, награда выдаётся).
    /// HUD нет или префаба нет — карточки нет, награда сразу (предупреждение)
    /// </summary>
    public class PageCard3D : MonoBehaviour
    {
        [SerializeField] private TMP_Text title;
        [SerializeField] private TMP_Text body;
        [Tooltip("Кто пишет. Нет автора — объект прячется")]
        [SerializeField] private TMP_Text who;
        [SerializeField] private TMP_Text gift;

        private static PageCard3D open;
        private static System.Action closed;
        private static float shownAt, savedScale = 1f;
        private static int closedFrame = -1;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() { open = null; closed = null; closedFrame = -1; }

        public static bool IsOpen => open != null;
        /// <summary>Карточка открыта или закрылась в этом кадре — клик, которым её закрыли, не должен применить дар</summary>
        public static bool BlocksInput => IsOpen || closedFrame == Time.frameCount;

        /// <summary>Показать карточку страницы дара giftId; onClosed — после закрытия (флаг, дар)</summary>
        public static void Show(string giftId, string titleText, string whoText, string bodyText, string giftText, System.Action onClosed)
        {
            if (IsOpen) return;
            var hud = Hud3D.Current;
            var go = hud != null ? hud.Spawn(HudProfile3D.Default.PageCardFor(giftId), nameof(HudProfile3D.pageCards)) : null;
            var card = go != null ? go.GetComponent<PageCard3D>() : null;
            if (card == null)
            {
                if (go != null) Destroy(go);
                Debug.LogWarning($"[HUD] Карточка страницы «{giftId}» не показана (нет Hud3D или PageCard3D на префабе) — награда сразу");
                onClosed?.Invoke();
                return;
            }
            card.transform.SetAsLastSibling();
            var own = card.GetComponent<Canvas>(); // Свой порядок: поверх всего uGUI-HUD (часы)
            if (own == null) own = card.gameObject.AddComponent<Canvas>();
            own.overrideSorting = true;
            own.sortingOrder = HudProfile3D.Default.cardSortingOrder;
            card.Fill(titleText, whoText, bodyText, giftText);
            open = card;
            closed = onClosed;
            shownAt = Time.unscaledTime;
            savedScale = Time.timeScale;
            Time.timeScale = 0f;
        }

        private void Fill(string titleText, string whoText, string bodyText, string giftText)
        {
            if (title != null) title.text = titleText;
            if (body != null) body.text = bodyText ?? "";
            if (gift != null) gift.text = giftText;
            if (who != null)
            {
                bool any = !string.IsNullOrEmpty(whoText);
                who.gameObject.SetActive(any);
                if (any) who.text = string.Format(HudProfile3D.Default.whoFormat, whoText);
            }
        }

        private void Update()
        {
            if (open != this || Time.unscaledTime - shownAt < SliceProfile3D.Default.cardMinSeconds) return;
            var kb = UnityEngine.InputSystem.Keyboard.current;
            var mouse = UnityEngine.InputSystem.Mouse.current;
            bool close = (kb != null && (kb.eKey.wasPressedThisFrame || kb.spaceKey.wasPressedThisFrame || kb.escapeKey.wasPressedThisFrame))
                         || (mouse != null && mouse.leftButton.wasPressedThisFrame);
            if (close) Close();
        }

        private void OnDisable() { if (open == this) Close(); }

        private void Close()
        {
            if (open != this) return;
            open = null;
            closedFrame = Time.frameCount;
            Time.timeScale = savedScale;
            var done = closed;
            closed = null;
            if (gameObject.activeInHierarchy) Destroy(gameObject);
            done?.Invoke();
        }
    }
}
