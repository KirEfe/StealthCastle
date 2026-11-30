using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Метка корня префаба огня (FX_CandleFlame, FX_AltarFire): по ней алтарь и свеча находят свой огонь —
    /// и тот, что игра поставила сама, и тот, что уже стоит в префабе предмета на точке Flame.
    /// Зажечь / погасить — целиком (пламя, искры, свет)
    /// </summary>
    public class FxFire3D : MonoBehaviour
    {
        public bool Lit => gameObject.activeSelf;

        public void SetLit(bool lit)
        {
            if (gameObject.activeSelf != lit) gameObject.SetActive(lit);
        }

        /// <summary>Свет огня (если есть в префабе)</summary>
        public FxLight3D Light => GetComponentInChildren<FxLight3D>(true);
    }
}
