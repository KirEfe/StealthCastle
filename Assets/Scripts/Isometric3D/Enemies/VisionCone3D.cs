using UnityEngine;
using UnityEngine.Rendering;

namespace StealthCastle.Isometric3D.Enemies
{
    /// <summary>
    /// Видимый конус зрения стража на полу. Строится лучами с теми же параметрами,
    /// что и EnemyAI3D.CanSeePlayer (направление, дальность, угол, слой препятствий),
    /// поэтому обрезается стенами и показывает ровно ту зону, где игрока замечают.
    /// Цвет — по состоянию: патруль (теплеет со шкалой подозрения), тревога (Investigate/Search), погоня.
    /// Рендерер и материал — префаб FX_VisionCone (ссылка — поле или FxLibrary3D); меш строится лучами каждый кадр.
    /// </summary>
    [RequireComponent(typeof(EnemyAI3D))]
    public class VisionCone3D : MonoBehaviour
    {
        [Tooltip("Префаб конуса (MeshFilter + MeshRenderer с прозрачным материалом); пусто — из FxLibrary3D")]
        [SerializeField] private GameObject conePrefab;
        [SerializeField, Range(8, 64)] private int segments = 32; // Лучей на дугу
        [SerializeField] private float groundOffset = 0.03f; // Над полом, чтобы не мерцал

        [Header("Colors")]
        [SerializeField] private Color patrolColor = new Color(1f, 0.9f, 0.3f, 0.22f);
        [SerializeField] private Color alertColor = new Color(1f, 0.55f, 0.1f, 0.3f);
        [SerializeField] private Color chaseColor = new Color(1f, 0.15f, 0.1f, 0.35f);

        private EnemyAI3D ai;
        private Collider bodyCollider;
        private Transform coneTransform;
        private MeshRenderer coneRenderer;
        private MaterialPropertyBlock block;
        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        private Mesh mesh;
        private Vector3[] vertices;

        private void Awake()
        {
            ai = GetComponent<EnemyAI3D>();
            bodyCollider = GetComponent<Collider>();

            var coneGo = World.FxLibrary3D.Spawn(World.FxLibrary3D.Pick(conePrefab, World.FxLibrary3D.Default.visionCone), "конус зрения", transform, Vector3.zero, Quaternion.identity);
            if (coneGo == null) { enabled = false; return; }
            coneTransform = coneGo.transform;

            mesh = new Mesh { name = "VisionCone" };
            mesh.MarkDynamic();
            vertices = new Vector3[segments + 2];

            // Веер треугольников из центра; угол растёт по часовой при взгляде сверху
            var triangles = new int[segments * 3];
            for (int i = 0; i < segments; i++)
            {
                triangles[i * 3] = 0;
                triangles[i * 3 + 1] = i + 1;
                triangles[i * 3 + 2] = i + 2;
            }
            mesh.vertices = vertices;
            mesh.triangles = triangles;

                        coneGo.GetComponent<MeshFilter>().sharedMesh = mesh;
            coneRenderer = coneGo.GetComponent<MeshRenderer>();
            block = new MaterialPropertyBlock();
        }

        private void OnDestroy()
        {
            if (mesh != null) Destroy(mesh);
        }

        private void LateUpdate()
        {
            // Тело стража не вращается — конус строим в мировых координатах
            coneTransform.rotation = Quaternion.identity;

            Vector3 origin = transform.position;
            Vector3 forward = ai.ViewForward;
            float range = ai.VisionRange;
            float fov = ai.FovDegrees;
            float feet = ai.FeetY;

            vertices[0] = coneTransform.InverseTransformPoint(new Vector3(origin.x, feet + groundOffset, origin.z));
            for (int i = 0; i <= segments; i++)
            {
                float angle = -fov * 0.5f + fov * i / segments;
                Vector3 direction = Quaternion.AngleAxis(angle, Vector3.up) * forward;
                Vector3 point = VisibleEdge(origin, direction, range);
                point.y += groundOffset;
                vertices[i + 1] = coneTransform.InverseTransformPoint(point);
            }

            mesh.vertices = vertices;
            mesh.RecalculateBounds();

            coneRenderer.GetPropertyBlock(block);
            block.SetColor(BaseColorId, ai.CurrentState switch
            {
                EnemyAI3D.EnemyState.Chase => chaseColor,
                EnemyAI3D.EnemyState.Investigate => alertColor,
                EnemyAI3D.EnemyState.Search => alertColor,
                // Патруль: конус теплеет по мере роста шкалы — к порогу проверки он уже цвета тревоги
                _ => Color.Lerp(patrolColor, alertColor, Mathf.Clamp01(ai.Suspicion / Mathf.Max(0.01f, ai.SuspicionCheck))),
            });
            coneRenderer.SetPropertyBlock(block);
        }

        /// <summary>
        /// T2: край конуса по лучу — та же проверка, что зрение духа (EnemyAI3D.CanSeeStandingAt): из глаз в грудь
        /// стоящей героини, земля и стены закрывают. Край лежит на земле (рельеф), а не на уровне ног духа.
        /// Сначала грубо — стена по лучу на уровне груди, потом шагами назад, пока точка не станет видна
        /// </summary>
        private Vector3 VisibleEdge(Vector3 origin, Vector3 direction, float range)
        {
            float distance = range;
            Vector3 eye = ai.EyePosition;
            Vector3 far = origin + direction * range;
            far.y = ai.FeetY + ai.StandingChestHeight;
            if (Physics.Linecast(eye, far, out RaycastHit hit, ai.VisionMask, QueryTriggerInteraction.Ignore))
            {
                distance = Mathf.Min(distance, new Vector2(hit.point.x - origin.x, hit.point.z - origin.z).magnitude);
            }
            float step = Mathf.Max(0.5f, range / 8f);
            Vector3 point = origin + direction * distance;
            point.y = ai.GroundYAt(point);
            for (int k = 0; k < 10 && distance > 0.3f && !ai.CanSeeStandingAt(point); k++)
            {
                distance = Mathf.Max(0.3f, distance - step);
                point = origin + direction * distance;
                point.y = ai.GroundYAt(point);
            }
            return point;
        }
    }
}
