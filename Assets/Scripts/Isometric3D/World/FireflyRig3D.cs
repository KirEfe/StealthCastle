using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Части светлячка в префабе FX_Firefly — по ним Firefly3D оживляет вид. Сам вид (размеры ядра и ореола,
    /// цвета и яркость материалов, свет и его тени, частицы шлейфа, пылинок и вспышки, «ведьмино зрение») —
    /// в объектах префаба. Поведение (полёт, мерцание, угасание, показ маны) — LightingProfile3D → «Светлячок героини»
    /// </summary>
    public class FireflyRig3D : MonoBehaviour
    {
        [Tooltip("Яркое ядро — плоский спрайт лицом к камере; размер — масштаб объекта, яркость — цвет материала (HDR)")]
        public Renderer core;
        [Tooltip("Ореол вокруг ядра")]
        public Renderer halo;
        [Tooltip("Шлейф искр за летящим светлячком")]
        public ParticleSystem trail;
        [Tooltip("Пылинки в круге света")]
        public ParticleSystem motes;
        [Tooltip("Вспышка искр при появлении и угасании")]
        public ParticleSystem burst;
        [Tooltip("Свет светлячка (цвет, дальность, тени; яркость — ночью полная)")]
        public Light glow;
        [Tooltip("«Ведьмино зрение» — слабый свет вокруг героини ночью; при старте переезжает к ней (яркость — ночной блок LightingProfile3D)")]
        public Light sight;
    }
}
