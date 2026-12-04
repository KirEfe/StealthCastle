using UnityEngine;
using UnityEngine.Serialization;
using TMPro;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Панель паузы (uGUI, создаёт UISetup3D из кода). Часы текстом убраны 2026-12-04 — сутки показывает UI_DayDial (Hud3D).
    /// 2026-11-30: панели роглайта (уровень, добыча, форма-маскировка, поимка, победа, вступление, артефакт) удалены.
    /// </summary>
    public class HUDController : MonoBehaviour
    {
        [Header("Pause Menu")]
        [SerializeField] private GameObject pausePanel;

        // Привязка UI-элементов, созданных из кода (UISetup3D)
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
