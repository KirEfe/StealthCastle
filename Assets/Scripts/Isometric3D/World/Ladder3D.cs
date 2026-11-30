using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Стремянка (Д27, дом в пне): «E» у одного конца — героиня на другом. Не пандус: подъём на 2,6 м пандусом 28°
    /// занял бы пятую часть стены круглой комнаты, а в доме нет погони. Ставится парой — низ и верх ссылаются друг на друга.
    /// Для проверки путей рядом стоит NavMeshLink (его кладёт сборщик дома)
    /// </summary>
    public class Ladder3D : WorldInteractable3D
    {
        [Tooltip("Куда переносит героиню (точка на полу другого конца)")]
        [SerializeField] private Transform target;
        [Tooltip("Подсказка у этого конца")]
        [SerializeField] private string prompt = "[E]  Подняться";
        [Tooltip("Пауза после переноса, с: в том же кадре нажатие E видит и другой конец (героиня уже у него) — без паузы спуск сразу возвращал наверх")]
        [SerializeField] private float cooldown = 0.35f;
        [Tooltip("Героиня появляется над точкой target на столько, м (потом опускается на пол)")]
        [SerializeField] private float arriveLift = 0.9f;
        [Tooltip("Сборщик ставит концам такой допуск по высоте: у верхнего не срабатывает нижний и наоборот, м")]
        [SerializeField] private float endHeightRange = 1.2f;

        private static float lastUse = -10f; // Общая для всех стремянок: конец, куда перенесли, не срабатывает тем же нажатием

        public void Configure(Transform to, string text, float reach)
        {
            target = to;
            prompt = text;
            radius = reach;
            heightRange = endHeightRange; // Концы на разной высоте: у верхнего не срабатывает нижний и наоборот
        }

        protected override string Prompt => target != null ? prompt : null;

        protected override void Interact()
        {
            if (target == null || player == null || Time.time - lastUse < cooldown) return;
            lastUse = Time.time;
            player.TeleportTo(target.position + Vector3.up * arriveLift);
        }
    }
}
