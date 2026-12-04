using System.Collections.Generic;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Основа вида HUD на префабе блока 3 (07 §12). Префабы собирает скрипт визуала и пересохраняет их целиком, поэтому
    /// компонентов кода на них нет: Hud3D вешает вид при постановке, вид находит части по именам детей из таблицы 07 §12
    /// (это контракт с визуалом). Нет части — предупреждение один раз, вид работает без неё.
    /// Плавное появление — CanvasGroup корня (Show), время — HudProfile3D.elementFadeSeconds
    /// </summary>
    public abstract class HudView3D : MonoBehaviour
    {
        private CanvasGroup group;
        private float alpha = -1f;

        protected static HudProfile3D P => HudProfile3D.Default;
        protected static World.GameSession3D S => World.GameSession3D.Existing;

        /// <summary>Часть по пути от корня («Parchment/Portrait»); нет — null и предупреждение</summary>
        protected Transform Part(string path, bool warn = true) => Part(transform, path, warn);

        protected Transform Part(Transform from, string path, bool warn = true)
        {
            var t = from.Find(path);
            if (t == null && warn) Debug.LogWarning($"[HUD] {name}: нет части «{path}» (имена — 07 §12)");
            return t;
        }

        protected T Part<T>(string path, bool warn = true) where T : Component => Part<T>(transform, path, warn);

        protected T Part<T>(Transform from, string path, bool warn = true) where T : Component
        {
            var t = Part(from, path, warn);
            if (t == null) return null;
            var c = t.GetComponent<T>();
            if (c == null && warn) Debug.LogWarning($"[HUD] {name}: у «{path}» нет {typeof(T).Name}");
            return c;
        }

        /// <summary>CanvasGroup на части (нет — добавляем)</summary>
        protected static CanvasGroup GroupOf(Transform t)
        {
            if (t == null) return null;
            var g = t.GetComponent<CanvasGroup>();
            return g != null ? g : t.gameObject.AddComponent<CanvasGroup>();
        }

        protected static void SetActive(Component c, bool on) { if (c != null && c.gameObject.activeSelf != on) c.gameObject.SetActive(on); }
        protected static void SetText(TMP_Text t, string s) { if (t != null && t.text != s) t.text = s; }

        /// <summary>Видимость элемента целиком: плавно (или сразу), CanvasGroup корня; не ловит клики, пока скрыт</summary>
        protected void Show(bool on, bool instant = false)
        {
            if (group == null) group = GroupOf(transform);
            float target = on ? 1f : 0f;
            alpha = instant || alpha < 0f ? target : Mathf.MoveTowards(alpha, target, Time.unscaledDeltaTime / P.elementFadeSeconds);
            group.alpha = alpha;
            group.blocksRaycasts = Clickable && alpha > 0.5f;
            group.interactable = Clickable && alpha > 0.5f;
        }

        /// <summary>Элемент ловит клики (окна, карточка конца); остальной HUD прозрачен для мыши</summary>
        protected virtual bool Clickable => false;

        /// <summary>Героиня «дома»: участок пробуждённого дома (туман ушёл) — тут HUD вылазки молчит</summary>
        protected static bool HeroineSafe
        {
            get
            {
                var world = World.World3D.Current;
                var player = Heroine;
                return world != null && player != null && world.IsSafe(player.position);
            }
        }

        private static Transform heroine;
        protected static Transform Heroine
        {
            get
            {
                if (heroine == null)
                {
                    var p = FindFirstObjectByType<Player.PlayerController3D>();
                    heroine = p != null ? p.transform : null;
                }
                return heroine;
            }
        }

        /// <summary>Открыта карточка на весь экран — элементы HUD прячутся</summary>
        protected static bool FullScreenCard => PageCard3D.IsOpen || EndCard3D.IsOpen;

        /// <summary>Дочерние с именем prefix_0, prefix_1, … по порядку</summary>
        protected static List<Transform> Numbered(Transform parent, string prefix)
        {
            var list = new List<Transform>();
            if (parent == null) return list;
            for (int i = 0; ; i++)
            {
                var t = parent.Find(prefix + i);
                if (t == null) break;
                list.Add(t);
            }
            return list;
        }

        protected static void SetSprite(Image img, Sprite s)
        {
            if (img == null) return;
            if (img.sprite != s) img.sprite = s;
            SetActive(img, s != null);
        }
    }
}
