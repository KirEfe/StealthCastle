using UnityEngine;

namespace StealthCastle.Isometric3D.Enemies
{
    /// <summary>
    /// Шкала подозрения над головой стража: полоска с риской порога проверки и значок —
    /// «?» (проверяет) / «!» (погоня) плюс причина: ● видел, ■ шевельнулся предмет, ♪ услышал.
    /// Всегда повёрнута к камере; пустая шкала у патрульного не показывается.
    /// Добавляется стражу из EnemyAI3D.Awake — префабы стражей трогать не нужно.
    /// Вид (размеры, цвета, материалы, шрифт значка) — префаб FX_SuspicionIndicator (SuspicionIndicatorRig3D; ссылка — FxLibrary3D)
    /// </summary>
    [RequireComponent(typeof(EnemyAI3D))]
    public class SuspicionIndicator3D : MonoBehaviour
    {
        [Tooltip("Префаб шкалы; пусто — из FxLibrary3D")]
        [SerializeField] private GameObject indicatorPrefab;

        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        private EnemyAI3D ai;
        private SuspicionIndicatorRig3D rig;
        private Transform root;
        private MaterialPropertyBlock block;
        private float headHeight;

        private void Awake()
        {
            ai = GetComponent<EnemyAI3D>();
            var body = GetComponent<Collider>();
            headHeight = body != null ? body.bounds.max.y - transform.position.y : 1.1f;
            var go = World.FxLibrary3D.Spawn(World.FxLibrary3D.Pick(indicatorPrefab, World.FxLibrary3D.Default.suspicionIndicator), "шкала подозрения", transform, Vector3.zero, Quaternion.identity);
            rig = go != null ? go.GetComponent<SuspicionIndicatorRig3D>() : null;
            if (rig == null || rig.fillAnchor == null || rig.fill == null || rig.tick == null || rig.icon == null)
            {
                if (go != null) { Debug.LogWarning("[SuspicionIndicator3D] В префабе шкалы нет SuspicionIndicatorRig3D или частей"); Destroy(go); }
                enabled = false;
                return;
            }
            root = go.transform;
            block = new MaterialPropertyBlock();
            root.gameObject.SetActive(false);
        }

        private void LateUpdate()
        {
            float value = ai.Suspicion;
            var state = ai.CurrentState;
            bool visible = value > 0.005f || state != EnemyAI3D.EnemyState.Patrol;
            if (root.gameObject.activeSelf != visible) root.gameObject.SetActive(visible);
            if (!visible) return;

            var cam = Camera.main;
            root.position = transform.position + Vector3.up * (headHeight + rig.aboveHead);
            if (cam != null) root.rotation = cam.transform.rotation;

            rig.fillAnchor.localScale = new Vector3(Mathf.Max(0.001f, value), 1f, 1f);
            var tickPos = rig.tick.localPosition;
            rig.tick.localPosition = new Vector3((ai.SuspicionCheck - 0.5f) * rig.width, tickPos.y, tickPos.z);

            bool chase = state == EnemyAI3D.EnemyState.Chase;
            bool alerted = chase || value >= ai.SuspicionCheck || state != EnemyAI3D.EnemyState.Patrol;
            Color color = chase ? rig.chaseColor : alerted ? rig.checkColor : rig.riseColor;
            rig.fill.GetPropertyBlock(block);
            block.SetColor(BaseColorId, color);
            rig.fill.SetPropertyBlock(block);

            if (!alerted)
            {
                rig.icon.text = "";
                return;
            }
            rig.icon.text = (chase ? "!" : "?") + CauseGlyph(ai.SuspicionCause);
            rig.icon.color = color;
        }

        private static string CauseGlyph(Core.DetectionCause3D cause) => cause switch
        {
            Core.DetectionCause3D.SeenUndisguised => "●",
            Core.DetectionCause3D.SeenMovingForm => "■",
            Core.DetectionCause3D.Noise => "♪",
            _ => "",
        };
    }
}
