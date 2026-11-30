using UnityEngine;

namespace StealthCastle.Isometric3D.Mechanics
{
    /// <summary>
    /// Предмет, в который можно замаскироваться в 3D изометрической версии.
    /// </summary>
    [RequireComponent(typeof(Collider))]
    public class DisguisableProp3D : MonoBehaviour
    {
        [Header("Visual Settings")]
        [SerializeField] private Renderer propRenderer; // Рендерер предмета
        [SerializeField] private Color highlightColor = new Color(1f, 0.9f, 0.6f, 1f); // Цвет подсветки
        [SerializeField] private Color selectedColor = new Color(0.8f, 1f, 0.8f, 1f); // Цвет выбранного

        [Header("Outline Settings")]
        [SerializeField] private bool useOutline = true;
        [Tooltip("Материал подсветки (ставится первым слотом, цвет — highlightColor / selectedColor); пусто — из FxLibrary3D")]
        [SerializeField] private Material highlightMaterial;

        [Header("Properties")]
        [SerializeField] private string displayName = "Prop"; // Имя предмета
        [SerializeField] private bool isTreasure; // Является ли сокровищем
        [SerializeField] private bool isOccupied; // Занят ли предмет игроком

        private static readonly int BaseColorId = Shader.PropertyToID("_BaseColor");
        private Material outlineMaterial;
        private Material[] originalMaterials;
        private MaterialPropertyBlock block;
        private bool isHighlighted;
        private bool isSelected;

        /// <summary>Имя предмета</summary>
        public string DisplayName => displayName;

        /// <summary>Назначение имени (для пропов, созданных из кода)</summary>
        public void SetDisplayName(string name) => displayName = name;

        /// <summary>Является ли сокровищем</summary>
        public bool IsTreasure => isTreasure;

        /// <summary>Занят ли предмет</summary>
        public bool IsOccupied() => isOccupied;

        /// <summary>Рендерер предмета</summary>
        public Renderer Renderer => propRenderer;

        private void Awake()
        {
            // Получаем рендерер, если не назначен
            if (propRenderer == null)
            {
                propRenderer = GetComponent<Renderer>();
            }

                        // Сохраняем оригинальные материалы (общие ассеты — без копий)
            if (propRenderer != null) originalMaterials = propRenderer.sharedMaterials;

            // Материал подсветки — ассет (M_FX_PropHighlight); цвет задаётся блоком свойств
            if (useOutline) outlineMaterial = highlightMaterial != null ? highlightMaterial : World.FxLibrary3D.Default.propHighlight;
            block = new MaterialPropertyBlock();
        }

        /// <summary>
        /// Подсветка предмета
        /// </summary>
        public void SetHighlighted(bool highlighted, bool selected = false)
        {
            isHighlighted = highlighted;
            isSelected = selected;

            UpdateVisual();
        }

        /// <summary>
        /// Обновление визуала предмета
        /// </summary>
        private void UpdateVisual()
        {
            if (propRenderer == null) return;

            if (useOutline && outlineMaterial != null && (isHighlighted || isSelected))
            {
                // Первый слот — материал подсветки; URP Lit не знает _OutlineColor — подсветка идёт основным цветом,
                // пока нет настоящего outline-шейдера
                var materials = (Material[])originalMaterials.Clone();
                materials[0] = outlineMaterial;
                propRenderer.sharedMaterials = materials;
                propRenderer.GetPropertyBlock(block, 0);
                block.SetColor(BaseColorId, isSelected ? selectedColor : highlightColor);
                propRenderer.SetPropertyBlock(block, 0);
            }
            else
            {
                // Возвращаем оригинальные материалы
                propRenderer.sharedMaterials = originalMaterials;
                propRenderer.SetPropertyBlock(null, 0);
            }
        }

        /// <summary>
        /// Занятие предмета
        /// </summary>
        public void SetOccupied(bool occupied)
        {
            isOccupied = occupied;
            
            // Если предмет занят, убираем подсветку
            if (occupied)
            {
                SetHighlighted(false, false);
            }
            else
            {
                // Восстанавливаем подсветку, если она была
                if (isHighlighted)
                {
                    UpdateVisual();
                }
            }
        }

        /// <summary>
        /// Получение позиции предмета
        /// </summary>
        public Vector3 GetPosition()
        {
            return transform.position;
        }

        /// <summary>
        /// Получение размера предмета
        /// </summary>
        public Vector3 GetSize()
        {
            if (propRenderer != null)
            {
                return propRenderer.bounds.size;
            }
            return Vector3.one;
        }

        private void OnDrawGizmosSelected()
        {
            // Визуализация коллайдера
            var collider = GetComponent<Collider>();
            if (collider != null)
            {
                Gizmos.color = isOccupied ? Color.red : (isSelected ? Color.green : Color.yellow);
                Gizmos.DrawWireCube(collider.bounds.center, collider.bounds.size);
            }
        }
    }
}