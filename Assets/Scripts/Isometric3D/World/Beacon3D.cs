using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Огонь-маяк луга (К3): зажигается искрой (FireSpell3D), горит всегда, мороки его не гасят, состояние — флаг сессии.
    /// Горящий даёт маленький островок без тумана (FogClearing3D): мана там не тратится и не копится.
    /// Вид огня — префаб FxLibrary3D.beaconFire (пока нет — огонь алтаря). Вешает LoopCircle3D
    /// </summary>
    public class Beacon3D : WorldInteractable3D, ISparkTarget3D
    {
        private LoopCircle3D owner;
        private SliceProfile3D.Circle data;
        private FogClearing3D islet;
        private GameObject fire, stand;
        private Vector3 flameLocal; // Где огонь: сокет основания или высота из профиля

        public bool Lit => GameSession3D.Instance.HasFlag(Flag);
        private string Flag => SliceKeys3D.BeaconLitPrefix + name;

        public void Init(LoopCircle3D circle, SliceProfile3D.Circle config)
        {
            owner = circle;
            data = config;
            radius = config.beaconPromptRadius;
            // Цель для искры: триггер-сфера (логика попадания, не вид)
            var hit = GetComponent<SphereCollider>();
            if (hit == null) hit = gameObject.AddComponent<SphereCollider>();
            hit.isTrigger = true;
            hit.radius = config.beaconHitRadius;
            if (islet == null)
            {
                var go = new GameObject("Островок маяка");
                go.transform.SetParent(transform, false);
                islet = go.AddComponent<FogClearing3D>();
            }
            islet.factor = 0f;
            islet.radius = config.beaconIsletRadius;
            islet.edge = config.beaconIsletEdge;
            if (stand == null && FxLibrary3D.Default.beaconBase != null)
                stand = FxLibrary3D.Spawn(FxLibrary3D.Default.beaconBase, "основание маяка", transform, Vector3.zero, Quaternion.identity);
            // Огонь — в сокет основания (дочерний объект с именем beaconFlameSocket), нет сокета — на высоте из профиля
            flameLocal = Vector3.up * config.beaconFlameHeight;
            if (stand != null && !string.IsNullOrEmpty(config.beaconFlameSocket))
                foreach (var t in stand.GetComponentsInChildren<Transform>(true))
                    if (t.name == config.beaconFlameSocket) { flameLocal = transform.InverseTransformPoint(t.position); break; }
            hit.center = flameLocal; // Искра целится в огонь
            Apply();
        }

        public bool TakeSpark() { Ignite(); return true; } // Искра гаснет о маяк, даже горящий

        /// <summary>Искра попала. true — зажгла (был тёмный)</summary>
        public bool Ignite()
        {
            if (data == null || Lit) return false;
            GameSession3D.Instance.SetFlag(Flag);
            Apply();
            owner.OnBeaconLit(this);
            return true;
        }

        private void Apply()
        {
            bool lit = Lit;
            if (islet != null) islet.gameObject.SetActive(lit);
            if (lit && fire == null)
            {
                var lib = FxLibrary3D.Default;
                fire = FxLibrary3D.Spawn(FxLibrary3D.Pick(lib.beaconFire, lib.altarFire), "огонь маяка", transform,
                    flameLocal, Quaternion.identity);
            }
            if (fire != null) fire.SetActive(lit);
        }

        protected override string Prompt => data != null && !Lit ? DialogueSet3D.Text(data.beaconPromptKey) : null;

        protected override void Interact() { } // Зажигают искрой (ЛКМ), E ничего не делает
    }
}
