using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Части вида анчутка в префабе FX_Anchutka (пока заглушка из примитивов): по ним Anchutka3D разжигает глаза
    /// и выключает попадание, когда бесёнок развеян. Размер, цвета (материалы), дымный хвост, объём попадания — в префабе
    /// </summary>
    public class AnchutkaRig3D : MonoBehaviour
    {
        [Tooltip("Глаза-угольки: в замахе разгораются (яркость — множитель к цвету их материала)")]
        public Renderer[] eyes = new Renderer[0];
        [Tooltip("Объём, в который попадает искра (триггер)")]
        public Collider hitbox;
    }
}
