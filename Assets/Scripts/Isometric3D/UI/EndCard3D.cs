using UnityEngine;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Карточка конца среза (К28, В15, UI_EndCard): Page/Title, Page/Body, Page/Thanks — тексты end.card.*,
    /// Page/Btn_Home и Page/Btn_Menu — кнопки end.btn.* (ключи — SliceProfile3D.sliceEnd). Свой холст поверх затемнения (HudProfile3D.endCardSortingOrder),
    /// игра на паузе, пока открыта. Кнопка закрывает карточку и вызывает своё действие
    /// </summary>
    public class EndCard3D : HudView3D
    {
        private static EndCard3D open;
        private static float savedScale = 1f;
        private System.Action home, menu;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => open = null;

        public static bool IsOpen => open != null;

        protected override bool Clickable => true;

        /// <summary>Показать карточку; false — нет HUD или префаба (предупреждение)</summary>
        public static bool Open(System.Action onHome, System.Action onMenu)
        {
            if (IsOpen) return true;
            var hud = Hud3D.Current;
            var go = hud != null ? hud.Spawn(P.endCard, nameof(HudProfile3D.endCard)) : null;
            if (go == null) return false;
            var card = go.AddComponent<EndCard3D>();
            var canvas = go.GetComponent<Canvas>();
            if (canvas == null) canvas = go.AddComponent<Canvas>();
            canvas.overrideSorting = true;
            canvas.sortingOrder = P.endCardSortingOrder;
            if (go.GetComponent<GraphicRaycaster>() == null) go.AddComponent<GraphicRaycaster>();
            card.home = onHome;
            card.menu = onMenu;
            card.Fill();
            open = card;
            savedScale = Time.timeScale;
            Time.timeScale = 0f;
            return true;
        }

        private void Fill()
        {
            var k = SliceProfile3D.Default.sliceEnd;
            SetText(Part<TMPro.TMP_Text>("Page/Title"), DialogueSet3D.Text(k.titleKey));
            SetText(Part<TMPro.TMP_Text>("Page/Body"), DialogueSet3D.Text(k.bodyKey));
            SetText(Part<TMPro.TMP_Text>("Page/Thanks"), DialogueSet3D.Text(k.thanksKey));
            Bind("Page/Btn_Home", k.homeButtonKey, () => Close(home));
            Bind("Page/Btn_Menu", k.menuButtonKey, () => Close(menu));
            Show(true, true);
        }

        private void Bind(string path, string key, UnityEngine.Events.UnityAction action)
        {
            var b = Part<Button>(path);
            if (b == null) return;
            b.onClick.AddListener(action);
            SetText(b.GetComponentInChildren<TMPro.TMP_Text>(true), DialogueSet3D.Text(key));
        }

        private void OnDisable() { if (open == this) Close(null); }

        private void Close(System.Action then)
        {
            if (open != this) return;
            open = null;
            Time.timeScale = savedScale;
            if (gameObject.activeInHierarchy) Destroy(gameObject);
            then?.Invoke();
        }
    }
}
