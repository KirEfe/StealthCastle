using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Затемнение на весь экран с подписью (сон, «морок забирает», калитка, конец среза) — свой холст поверх HUD
    /// (HudProfile3D.fadeSortingOrder), живёт между сценами. Затемняют несколько хозяев (World3D сцены, GameSession3D в дороге,
    /// SliceEnd3D): на экране — самый тёмный, подпись — его. Хозяин уничтожен — его затемнение снимается
    /// </summary>
    public class ScreenFade3D : MonoBehaviour
    {
        private static ScreenFade3D instance;
        private readonly Dictionary<Object, (float alpha, string text)> owners = new Dictionary<Object, (float, string)>();
        private readonly List<Object> dead = new List<Object>();
        private Image black;
        private TMPro.TextMeshProUGUI label;
        private Canvas canvas;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => instance = null;

        /// <summary>Затемнение от owner: alpha 0 — снять; text — подпись на чёрном (пусто — без неё)</summary>
        public static void Set(Object owner, float alpha, string text = null)
        {
            if (owner == null) return;
            if (alpha <= 0f && instance == null) return;
            var f = Get();
            if (alpha <= 0f) f.owners.Remove(owner);
            else f.owners[owner] = (Mathf.Clamp01(alpha), text);
        }

        private static ScreenFade3D Get()
        {
            if (instance != null) return instance;
            var p = HudProfile3D.Default;
            var go = new GameObject("Затемнение (ScreenFade3D)", typeof(RectTransform));
            DontDestroyOnLoad(go);
            go.layer = LayerMask.NameToLayer("UI");
            instance = go.AddComponent<ScreenFade3D>();
            var c = instance.canvas = go.AddComponent<Canvas>();
            c.renderMode = RenderMode.ScreenSpaceOverlay;
            c.sortingOrder = p.fadeSortingOrder;
            var scaler = go.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = p.referenceResolution;
            scaler.matchWidthOrHeight = p.matchWidthOrHeight;

            instance.black = Stretch(new GameObject("Black", typeof(RectTransform)), go.transform).AddComponent<Image>();
            instance.black.color = Color.black;
            instance.black.raycastTarget = true; // Пока темно — клики в мир и HUD не проходят
            var t = Stretch(new GameObject("Text", typeof(RectTransform)), go.transform);
            instance.label = t.AddComponent<TMPro.TextMeshProUGUI>();
            instance.label.alignment = TMPro.TextAlignmentOptions.Center;
            instance.label.fontSize = p.fadeFontSize;
            instance.label.color = p.fadeTextColor;
            instance.label.raycastTarget = false;
            if (p.fadeFont != null) instance.label.font = p.fadeFont;
            c.enabled = false;
            return instance;
        }

        private static GameObject Stretch(GameObject go, Transform parent)
        {
            go.transform.SetParent(parent, false);
            var r = (RectTransform)go.transform;
            r.anchorMin = Vector2.zero;
            r.anchorMax = Vector2.one;
            r.offsetMin = r.offsetMax = Vector2.zero;
            return go;
        }

        /// <summary>Текущая темнота (0 — нет)</summary>
        public static float Alpha => instance != null && instance.canvas.enabled ? instance.black.color.a : 0f;

        // Хозяева только пишут значения; холст сводит их сам каждый кадр (и снимает затемнение уничтоженных хозяев)
        private void LateUpdate()
        {
            float a = 0f;
            string text = null;
            dead.Clear();
            foreach (var pair in owners)
            {
                if (pair.Key == null) { dead.Add(pair.Key); continue; }
                if (pair.Value.alpha >= a) { a = pair.Value.alpha; text = pair.Value.text; }
            }
            foreach (var d in dead) owners.Remove(d);
            bool on = a > 0f;
            if (canvas.enabled != on) canvas.enabled = on;
            if (!on) return;
            black.color = new Color(0f, 0f, 0f, a);
            label.text = text ?? "";
            label.alpha = a;
        }
    }
}
