using System.Collections.Generic;
using UnityEngine;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Подсказка действия (02 §16 п. 8, 06 §7.1): плашка UI_PromptPlate над предметом, у которого сейчас E (WorldInteractable3D.Focused).
    /// Текст подсказки — DialogueSet3D («E — открыть»): клавиша iconKey рисуется значком, слово — на плашке.
    /// Несколько действий («E — …» и «ЛКМ — …» в разных строках) — плашки стопкой. Строка без разделителя продолжает предыдущую.
    /// Карточка страницы открыта — плашек нет. Числа — HudProfile3D
    /// </summary>
    public class PromptPlates3D : MonoBehaviour
    {
        private readonly List<PromptPlate3D> plates = new List<PromptPlate3D>();
        private int shown;
        private WorldInteractable3D item;
        private Bounds itemBounds;
        private string text;
        private Hud3D hud;

        private void Awake() => hud = GetComponentInParent<Hud3D>();

        private void LateUpdate()
        {
            var focused = WorldInteractable3D.Focused;
            string now = focused != null && !PageCard3D.IsOpen ? focused.PromptText : null;
            var cam = Camera.main;
            if (string.IsNullOrEmpty(now) || cam == null) { Show(0); item = null; text = null; return; }

            var p = HudProfile3D.Default;
            if (focused != item) { item = focused; itemBounds = item.FocusBounds(p.glintFallbackSize); }
            if (now != text) { text = now; Fill(now, p); }

            var top = new Vector3(itemBounds.center.x, itemBounds.max.y + p.plateLift, itemBounds.center.z);
            var sp = cam.WorldToScreenPoint(top);
            if (sp.z <= 0f || hud == null) { Show(0); return; }
            RectTransformUtility.ScreenPointToLocalPointInRectangle(hud.Root, sp, null, out var local);
            // Корень плашки — опора снизу по центру: первая строка подсказки сверху стопки
            float y = local.y + p.plateScreenOffset.y;
            for (int i = shown - 1; i >= 0; i--)
            {
                var rt = plates[i].Rect;
                rt.anchoredPosition = new Vector2(local.x + p.plateScreenOffset.x, y);
                y += rt.rect.height + p.plateSpacing;
            }
        }

        private readonly List<(string word, bool icon)> lines = new List<(string, bool)>();

        private void Fill(string prompt, HudProfile3D p)
        {
            lines.Clear();
            foreach (var raw in prompt.Split('\n'))
            {
                var line = raw.Trim();
                if (line.Length == 0) continue;
                string keyName = null, word = line;
                int at = string.IsNullOrEmpty(p.keySeparator) ? -1 : line.IndexOf(p.keySeparator, System.StringComparison.Ordinal);
                if (at > 0) { keyName = line.Substring(0, at).Trim(); word = line.Substring(at + p.keySeparator.Length).Trim(); }
                else if (line.StartsWith("[") && line.IndexOf(']') > 1) // «[E]  Подняться» (стремянка)
                {
                    int end = line.IndexOf(']');
                    keyName = line.Substring(1, end - 1).Trim();
                    word = line.Substring(end + 1).Trim();
                }
                else if (lines.Count > 0) // Перенос строки внутри одного действия
                {
                    var last = lines[lines.Count - 1];
                    lines[lines.Count - 1] = (last.word + " " + line, last.icon);
                    continue;
                }
                bool icon = keyName != null && string.Equals(keyName, p.iconKey, System.StringComparison.OrdinalIgnoreCase);
                if (!icon && keyName != null) word = keyName + p.keySeparator + word;
                lines.Add((word, icon));
            }
            int count = 0;
            foreach (var (word, icon) in lines)
            {
                var plate = Plate(count, p);
                if (plate == null) break;
                plate.Set(word, icon);
                count++;
            }
            Show(count);
        }

        private PromptPlate3D Plate(int index, HudProfile3D p)
        {
            while (plates.Count <= index)
            {
                var go = hud != null ? hud.Spawn(p.promptPlate, nameof(HudProfile3D.promptPlate)) : null;
                var plate = go != null ? go.GetComponent<PromptPlate3D>() : null;
                if (plate == null)
                {
                    if (go != null) { Debug.LogWarning($"[HUD] На {go.name} нет PromptPlate3D"); Destroy(go); }
                    enabled = false; // Без префаба — без плашек, предупреждение уже было
                    return null;
                }
                plates.Add(plate);
            }
            return plates[index];
        }

        private void Show(int count)
        {
            shown = count;
            for (int i = 0; i < plates.Count; i++)
                if (plates[i].gameObject.activeSelf != i < count) plates[i].gameObject.SetActive(i < count);
        }
    }
}
