using System.Collections;
using System.Collections.Generic;
using Unity.AI.Navigation;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Мост из корней через овраг (К10). Метка моста лежит посередине, её «вперёд» — от ближнего берега к дальнему.
    /// Дар Земля, направленный в место моста, растит мост с дальнего края (цена разовая); готовый мост — пол (BoxCollider
    /// на слое Ground: по нему ходит героиня) и NavMeshLink между берегами (сетку не перепекаем). Флаг сессии — мост навсегда.
    /// Маны не хватает — отказ без траты. Вид: корни-«до» и мост — префабы FxLibrary3D.rootBridgeHanging / rootBridge
    /// (точка префаба — дальний берег, мост вдоль +Z к ближнему). Настройки — SliceProfile3D.Bridge. Вешает SliceProfile3D.Bind
    /// </summary>
    public class BridgeSite3D : WorldInteractable3D
    {
        private static readonly List<BridgeSite3D> all = new List<BridgeSite3D>();
        public static IReadOnlyList<BridgeSite3D> All => all;

        private SliceProfile3D.Bridge data;
        private Vector3 nearEnd, farEnd;
        private GameObject hanging, bridge, gate;
        private BoxCollider deck;
        private NavMeshLink link;
        private bool growing;

        public bool Built => data != null && GameSession3D.Instance.HasFlag(data.flag);
        /// <summary>Землёй сюда можно: мост не готов и не растёт</summary>
        public bool CanGrow => data != null && !Built && !growing;

        private GameObject hint;

        /// <summary>Подсказка «сюда дар Земля» (С7): ребёнок hintChild у корней над оврагом. Включает EarthGift3D, пока целятся в мост</summary>
        public void SetHint(bool on)
        {
            if (hanging == null || data == null) return;
            if (hint == null)
            {
                var t = string.IsNullOrEmpty(data.hintChild) ? null : hanging.transform.Find(data.hintChild);
                if (t == null) return;
                hint = t.gameObject;
            }
            if (hint.activeSelf != on) hint.SetActive(on);
        }

        public void Init(SliceProfile3D.Bridge config, GameObject wallPiece)
        {
            data = config;
            gate = wallPiece;
            radius = config.promptRadius;
            heightRange = config.promptHeightRange;
            var fwd = transform.forward; fwd.y = 0f; fwd.Normalize();
            nearEnd = OnGround(transform.position - fwd * config.halfLength);
            farEnd = OnGround(transform.position + fwd * config.halfLength);
            var lib = FxLibrary3D.Default;
            if (hanging == null && lib.rootBridgeHanging != null)
                hanging = FxLibrary3D.Spawn(lib.rootBridgeHanging, "корни над оврагом", null, farEnd, Quaternion.LookRotation(nearEnd - farEnd));
            if (Built) Finish(true);
        }

        private void OnEnable() => all.Add(this);
        private void OnDisable() => all.Remove(this);

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => all.Clear();

        private Vector3 OnGround(Vector3 p)
        {
            var from = new Vector3(p.x, p.y + data.groundProbe, p.z);
            return Physics.Raycast(from, Vector3.down, out var hit, data.groundProbe * 2f, Core.GroundFollow3D.GroundMask, QueryTriggerInteraction.Ignore)
                ? hit.point : p;
        }

        /// <summary>Точка прицела Земли — в месте моста (у дальнего берега или над оврагом между берегами)</summary>
        public bool Covers(Vector3 point)
        {
            if (data == null) return false;
            var a = new Vector2(nearEnd.x, nearEnd.z);
            var b = new Vector2(farEnd.x, farEnd.z);
            var p = new Vector2(point.x, point.z);
            var ab = b - a;
            float t = Mathf.Clamp01(Vector2.Dot(p - a, ab) / Mathf.Max(ab.sqrMagnitude, 0.0001f));
            return (a + ab * t - p).magnitude <= data.aimRadius;
        }

        /// <summary>Земля в место моста: растить. Возвращает true — дар ушёл сюда (а не в корни)</summary>
        public bool TryGrow()
        {
            if (data == null || Built || growing) return false;
            var mana = Mana3D.Current;
            if (mana != null && !mana.Spend(data.cost))
            {
                FxLibrary3D.Spawn(FxLibrary3D.Default.earthRootsFizzle, "корни вздрогнули", null, farEnd, Quaternion.identity);
                Core.Telemetry3D.Event("gift_fail").Str("gift", SliceKeys3D.GiftEarth).Str("why", "mana").Str("target", "bridge").At(farEnd).Send();
                return true; // Цель — мост; корни при этом не бьём
            }
            Core.Telemetry3D.Event("bridge_grow").Str("bridge", name).Num("mana", mana != null ? mana.Value : -1f).At(transform.position).Send();
            StartCoroutine(Grow());
            return true;
        }

        private IEnumerator Grow()
        {
            growing = true;
            SetHint(false);
            SpawnBridge();
            // Пыль роста — только здесь, при живом росте; при загрузке готового моста (Finish(true)) её нет
            var dust = FxLibrary3D.PickOrPlaceholder(FxLibrary3D.Default.rootBridgeGrow, null, nameof(FxLibrary3D.rootBridgeGrow));
            if (dust != null)
                FxLibrary3D.Fit(FxLibrary3D.Spawn(dust, "пыль роста моста", null, farEnd, Quaternion.LookRotation(nearEnd - farEnd)),
                    1f, data.growFxBaseSeconds / data.growSeconds); // Пыль снята под growFxBaseSeconds — темп под рост моста
            float len = Vector3.Distance(farEnd, nearEnd);
            for (float t = 0f; t < data.growSeconds; t += Time.deltaTime)
            {
                if (bridge != null) bridge.transform.localScale = new Vector3(1f, 1f, Mathf.Max(0.01f, t / data.growSeconds));
                yield return null;
            }
            GameSession3D.Instance.SetFlag(data.flag);
            Finish(false);
            growing = false;
        }

        private void SpawnBridge()
        {
            if (bridge != null) return;
            var lib = FxLibrary3D.Default;
            if (lib.rootBridge != null)
                bridge = FxLibrary3D.Spawn(lib.rootBridge, "мост из корней", null, farEnd, Quaternion.LookRotation(nearEnd - farEnd));
        }

        /// <summary>Мост готов: вид целиком, пол и связь навигации между берегами</summary>
        private void Finish(bool instant)
        {
            if (instant) SpawnBridge();
            if (bridge != null) bridge.transform.localScale = Vector3.one;
            if (hanging != null) hanging.SetActive(false);
            if (gate != null) gate.SetActive(false); // Стена у края оврага на ширине моста больше не нужна — проход на мост
            if (deck == null)
            {
                // Пол моста — логика (коллайдер), не вид: на слое Ground, чтобы героиня держалась его, как земли
                var go = new GameObject("Мост: пол");
                go.layer = LayerMask.NameToLayer("Ground") >= 0 ? LayerMask.NameToLayer("Ground") : 0;
                var mid = (nearEnd + farEnd) * 0.5f;
                var along = farEnd - nearEnd;
                go.transform.SetPositionAndRotation(mid - Vector3.up * data.deckThickness * 0.5f, Quaternion.LookRotation(along));
                deck = go.AddComponent<BoxCollider>();
                deck.size = new Vector3(data.width, data.deckThickness, along.magnitude + data.deckOverlap * 2f);
                go.transform.SetParent(transform, true);
            }
            if (link == null)
            {
                link = gameObject.AddComponent<NavMeshLink>();
                var dir = (farEnd - nearEnd); dir.y = 0f; dir.Normalize();
                link.startPoint = transform.InverseTransformPoint(OnNavMesh(nearEnd - dir * data.linkInset));
                link.endPoint = transform.InverseTransformPoint(OnNavMesh(farEnd + dir * data.linkInset));
                link.width = data.width;
                link.bidirectional = true;
                link.UpdateLink();
            }
        }

        private Vector3 OnNavMesh(Vector3 p) =>
            UnityEngine.AI.NavMesh.SamplePosition(p, out var hit, data.linkSnap, UnityEngine.AI.NavMesh.AllAreas) ? hit.position : p;

        protected override string Prompt
        {
            get
            {
                var s = GameSession3D.Instance;
                return data != null && !Built && !growing && s.HasGift(SliceKeys3D.GiftEarth) ? DialogueSet3D.Text(data.promptKey) : null;
            }
        }

        protected override Vector3 InteractionPoint => nearEnd;

        protected override void Interact() { } // Мост растят даром (ЛКМ), E ничего не делает

        private void OnDrawGizmosSelected()
        {
            if (data == null) return;
            Gizmos.color = new Color(0.5f, 0.85f, 0.3f);
            Gizmos.DrawLine(nearEnd, farEnd);
            Gizmos.DrawWireSphere(farEnd, data.aimRadius);
        }
    }
}
