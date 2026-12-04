using UnityEngine;
using UnityEngine.UI;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// HUD на префабах (02 §16, 06 §7.1): экранный холст и элементы из HudProfile3D. Создаётся World3D в каждой игровой сцене
    /// (дочерний холст «HUD»), уходит вместе со сценой. Каждый элемент — свой префаб и свой вид, который сам решает, когда он
    /// виден. Префабы блока 3 без кода (их пересобирает скрипт визуала) — вид вешается здесь (Spawn&lt;T&gt;) и находит части по
    /// именам из 07 §12. По вызову: окна сумки и сундука (InventoryWindowView3D), карточка страницы (PageCard3D), конец среза (EndCard3D)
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
            go.AddComponent<GraphicRaycaster>(); // Клики по окнам сумки и сундука
            Root = (RectTransform)go.transform;
            EnsureEventSystem();

            // Порядок = слои: позже — выше. Окна и карточки ставятся по вызову и всегда последними
            Spawn<LowManaFogView3D>(p.lowManaFog, nameof(HudProfile3D.lowManaFog));
            Spawn<DayDialView3D>(p.dayDial, nameof(HudProfile3D.dayDial));
            Spawn<QuestView3D>(p.quest, nameof(HudProfile3D.quest));
            Spawn<ManaView3D>(p.mana, nameof(HudProfile3D.mana));
            Spawn<CandlesView3D>(p.candles, nameof(HudProfile3D.candles));
            Spawn<GiftsView3D>(p.gifts, nameof(HudProfile3D.gifts));
            Spawn<BagHudView3D>(p.bagHud, nameof(HudProfile3D.bagHud));
            Spawn(p.medallion, nameof(HudProfile3D.medallion));
            Spawn<SpeechView3D>(p.speech, nameof(HudProfile3D.speech));
            go.AddComponent<PromptPlates3D>();
            Spawn<GiftWheelView3D>(p.giftWheel, nameof(HudProfile3D.giftWheel));
        }

        /// <summary>Поставить элемент и повесить на него вид (префабы блока 3 — без кода, 07 §12)</summary>
        public T Spawn<T>(GameObject prefab, string field) where T : Component
        {
            var go = Spawn(prefab, field);
            if (go == null) return null;
            var view = go.GetComponent<T>();
            return view != null ? view : go.AddComponent<T>();
        }

        /// <summary>Окнам нужен EventSystem; обычно его ставит UISetup3D, здесь — на случай сцены без него</summary>
        private static void EnsureEventSystem()
        {
            if (FindFirstObjectByType<UnityEngine.EventSystems.EventSystem>() != null) return;
            var es = new GameObject("EventSystem");
            es.AddComponent<UnityEngine.EventSystems.EventSystem>();
            es.AddComponent<UnityEngine.InputSystem.UI.InputSystemUIInputModule>();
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
