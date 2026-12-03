using UnityEngine;
using UnityEngine.UI;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// HUD на префабах (02 §16, 06 §7.1): экранный холст и элементы из HudProfile3D. Создаётся World3D в каждой игровой сцене
    /// (дочерний холст «HUD»), уходит вместе со сценой. Каждый элемент — свой префаб со своим компонентом, который сам решает,
    /// когда он виден. Сейчас: плашки подсказки (PromptPlates3D), медальон (Medallion3D), карточка страницы (PageCard3D — по вызову).
    /// Остальное (мана, свечи, дары, сутки, задание, реплики, сумка) пока на OnGUI — переезжает сюда тем же путём
    /// </summary>
    public class Hud3D : MonoBehaviour
    {
        public static Hud3D Current { get; private set; }

        /// <summary>Корень холста: сюда ставятся элементы</summary>
        public RectTransform Root { get; private set; }

        private void Awake()
        {
            Current = this;
            Build();
        }

        private void OnDestroy() { if (Current == this) Current = null; }

        private void Build()
        {
            var p = HudProfile3D.Default;
            var go = new GameObject("HUD (префабы)", typeof(RectTransform));
            go.layer = LayerMask.NameToLayer("UI");
            go.transform.SetParent(transform, false);
            var canvas = go.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay;
            canvas.sortingOrder = p.sortingOrder;
            var scaler = go.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = p.referenceResolution;
            scaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
            scaler.matchWidthOrHeight = p.matchWidthOrHeight;
            Root = (RectTransform)go.transform;

            // Порядок = слои: позже — выше. Карточка ставится по вызову и всегда последней
            go.AddComponent<PromptPlates3D>();
            Spawn(p.medallion, nameof(HudProfile3D.medallion));
        }

        /// <summary>Поставить элемент HUD из префаба; null — префаб не задан (предупреждение)</summary>
        public GameObject Spawn(GameObject prefab, string field)
        {
            if (prefab == null)
            {
                Debug.LogWarning($"[HUD] HudProfile3D.{field} не задан — элемента не будет");
                return null;
            }
            var go = Instantiate(prefab, Root, false);
            go.name = prefab.name;
            return go;
        }
    }
}
