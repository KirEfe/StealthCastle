using UnityEngine;
using UnityEngine.Serialization;
using TMPro;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// HUD (uGUI): часы суток (текст пишет DayNight3D) и панель паузы. Элементы пока создаёт UISetup3D из кода;
    /// цель среза — HUD-префаб.
    /// 2026-11-30: панели роглайта (уровень, добыча, форма-маскировка, поимка, победа, вступление, артефакт) удалены.
    /// </summary>
    public class HUDController : MonoBehaviour
    {
        [Header("Day clock")]
        [FormerlySerializedAs("levelText")]
        [SerializeField] private TextMeshProUGUI clockText;

        [Header("Pause Menu")]
        [SerializeField] private GameObject pausePanel;

        /// <summary>Строка часов суток (День/Ночь, время до смены)</summary>
        public TextMeshProUGUI ClockText => clockText;

        // Привязка UI-элементов, созданных из кода (UISetup3D)
        public void BindClockText(TextMeshProUGUI text) => clockText = text;
        public void BindPausePanel(GameObject panel) => pausePanel = panel;

        public void ShowPauseMenu()
        {
            if (pausePanel != null) pausePanel.SetActive(true);
        }

        public void HidePauseMenu()
        {
            if (pausePanel != null) pausePanel.SetActive(false);
        }

        public void SetHUDVisible(bool visible) => gameObject.SetActive(visible);
    }
}
