using UnityEngine;
using UnityEngine.UI;
using TMPro;

namespace StealthCastle.Isometric3D.Setup
{
    /// <summary>
    /// Собирает HUD из кода: Canvas, EventSystem, HUDController, панель часов суток и панель паузы.
    /// Стоит в канонических сценах. Цель среза — заменить на HUD-префаб (правило «вид в префабах»).
    /// 2026-11-30: панели роглайта (добыча, форма, поимка, победа, вступление, артефакт) удалены;
    /// бывшая панель «Уровень» теперь сразу панель часов.
    /// </summary>
    public class UISetup3D : MonoBehaviour
    {
        [Header("UI Settings")]
        [SerializeField] private bool autoCreateUI = true;
        [SerializeField] private Material defaultMaterial;

        [Header("Clock panel")]
        [Tooltip("Размер панели часов, px (при 1920×1080): шире, чтобы влезли «смеркается» и ускорение часов")]
        [SerializeField] private Vector2 clockSize = new Vector2(440f, 50f);
        [SerializeField] private Vector2 clockOffset = new Vector2(20f, -20f);
        [SerializeField] private float clockFontSize = 24f;

        [Header("References")]
        [SerializeField] private Canvas canvas;

        private UI.HUDController hudController;

        private void Awake()
        {
            if (!autoCreateUI) return;
            CreateCanvas();
            CreateHUDController();
            CreateClockPanel();
            CreatePauseMenu();
        }

        private void CreateCanvas()
        {
            if (canvas == null)
            {
                var canvasGo = new GameObject("MainCanvas");
                canvas = canvasGo.AddComponent<Canvas>();
                canvas.renderMode = RenderMode.ScreenSpaceOverlay;
                canvas.sortingOrder = 100;

                var canvasScaler = canvasGo.AddComponent<CanvasScaler>();
                canvasScaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
                canvasScaler.referenceResolution = new Vector2(1920, 1080);
                canvasScaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;

                canvasGo.AddComponent<GraphicRaycaster>();
            }

            if (FindFirstObjectByType<UnityEngine.EventSystems.EventSystem>() == null)
            {
                var eventSystemGo = new GameObject("EventSystem");
                eventSystemGo.AddComponent<UnityEngine.EventSystems.EventSystem>();
                eventSystemGo.AddComponent<UnityEngine.InputSystem.UI.InputSystemUIInputModule>();
            }
        }

        private void CreateHUDController()
        {
            if (hudController != null) return;
            var hudGo = new GameObject("HUDController");
            hudGo.transform.SetParent(canvas.transform, false);
            hudController = hudGo.AddComponent<UI.HUDController>();
        }

        /// <summary>Часы суток в левом верхнем углу (текст пишет DayNight3D)</summary>
        private void CreateClockPanel()
        {
            var panelGo = new GameObject("ClockPanel");
            panelGo.transform.SetParent(canvas.transform, false);

            var rectTransform = panelGo.AddComponent<RectTransform>();
            rectTransform.anchorMin = new Vector2(0f, 1f);
            rectTransform.anchorMax = new Vector2(0f, 1f);
            rectTransform.pivot = new Vector2(0f, 1f);
            rectTransform.sizeDelta = clockSize;
            rectTransform.anchoredPosition = clockOffset;

            var image = panelGo.AddComponent<Image>();
            image.color = new Color(0f, 0f, 0f, 0.7f);

            var textGo = new GameObject("ClockText");
            textGo.transform.SetParent(panelGo.transform, false);

            var textRect = textGo.AddComponent<RectTransform>();
            textRect.anchorMin = Vector2.zero;
            textRect.anchorMax = Vector2.one;
            textRect.sizeDelta = Vector2.zero;
            textRect.anchoredPosition = Vector2.zero;

            var text = textGo.AddComponent<TextMeshProUGUI>();
            text.text = "";
            text.fontSize = clockFontSize;
            text.color = Color.white;
            text.alignment = TextAlignmentOptions.Center;
            if (defaultMaterial != null) text.fontSharedMaterial = defaultMaterial;

            hudController.BindClockText(text);
        }

        private void CreatePauseMenu()
        {
            var panelGo = new GameObject("PausePanel");
            panelGo.transform.SetParent(canvas.transform, false);
            panelGo.SetActive(false);

            var rectTransform = panelGo.AddComponent<RectTransform>();
            rectTransform.anchorMin = Vector2.zero;
            rectTransform.anchorMax = Vector2.one;
            rectTransform.sizeDelta = Vector2.zero;

            var image = panelGo.AddComponent<Image>();
            image.color = new Color(0f, 0f, 0f, 0.8f);

            var textGo = new GameObject("PauseText");
            textGo.transform.SetParent(panelGo.transform, false);

            var textRect = textGo.AddComponent<RectTransform>();
            textRect.anchorMin = Vector2.zero;
            textRect.anchorMax = Vector2.one;
            textRect.sizeDelta = Vector2.zero;
            textRect.anchoredPosition = Vector2.zero;

            var text = textGo.AddComponent<TextMeshProUGUI>();
            text.text = "ПАУЗА\n\nESC — продолжить";
            text.fontSize = 36;
            text.color = Color.white;
            text.alignment = TextAlignmentOptions.Center;
            if (defaultMaterial != null) text.fontSharedMaterial = defaultMaterial;

            hudController.BindPausePanel(panelGo);
        }
    }
}
