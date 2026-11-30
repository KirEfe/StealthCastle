using TMPro;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Табличка над проёмом развилки: какая награда ждёт за этим выходом.
    /// Без коллайдера — висит над проходом и не мешает ни движению, ни обзору стражей.
    /// Генератор (G2) прячет табличку над входом, награды (C1) пишут сюда свой значок.
    /// </summary>
    public class ExitSign3D : MonoBehaviour
    {
        [SerializeField] private ConnectionPoint3D.Dir door;
        [SerializeField] private TMP_Text label;

        public ConnectionPoint3D.Dir Door => door;

        public void Configure(ConnectionPoint3D.Dir dir, TMP_Text text)
        {
            door = dir;
            label = text;
        }

        public void SetReward(string text, Color color)
        {
            if (label == null) return;
            label.text = text;
            label.color = color;
        }

        public void SetVisible(bool visible) => gameObject.SetActive(visible);
    }
}
