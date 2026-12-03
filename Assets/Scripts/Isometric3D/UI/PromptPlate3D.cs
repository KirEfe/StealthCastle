using TMPro;
using UnityEngine;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Вид плашки подсказки действия (UI_PromptPlate): значок клавиши и слово. Где и когда — PromptPlates3D
    /// </summary>
    public class PromptPlate3D : MonoBehaviour
    {
        [Tooltip("Значок клавиши (E). Прячется, когда клавиша другая — тогда она пишется в тексте")]
        [SerializeField] private GameObject key;
        [Tooltip("Слово действия (Plate/Text)")]
        [SerializeField] private TMP_Text text;

        public RectTransform Rect => (RectTransform)transform;

        public void Set(string word, bool showKey)
        {
            if (key != null) key.SetActive(showKey);
            if (text != null) text.text = word;
        }
    }
}
