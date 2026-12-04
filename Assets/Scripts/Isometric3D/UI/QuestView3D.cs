using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Строка задания (02 §16 п. 6, UI_Quest): текущий шаг первого начатого задания (QuestDef3D.Current).
    /// Parchment/Portrait — дающий шага (QuestDef3D.Step.giver, иначе задания; спрайт — HudProfile3D.portraits);
    /// Parchment/Checks/Check_i/Tick — сделанные шаги задания (лишние Check_i скрыты); шагов больше, чем галочек —
    /// Parchment/Counter «сделано/всего» вместо галочек; Step/Text — строка шага. Нет задания — скрыт
    /// </summary>
    public class QuestView3D : HudView3D
    {
        private Image portrait;
        private Transform checksRoot;
        private readonly List<(Transform root, Transform tick)> checks = new List<(Transform, Transform)>();
        private TMPro.TMP_Text counter, step;
        private bool dirty = true;
        private GameSession3D subscribed;

        private void Awake()
        {
            portrait = Part<Image>("Parchment/Portrait");
            checksRoot = Part("Parchment/Checks");
            foreach (var c in Numbered(checksRoot, "Check_")) checks.Add((c, Part(c, "Tick")));
            counter = Part<TMPro.TMP_Text>("Parchment/Counter");
            step = Part<TMPro.TMP_Text>("Step/Text");
        }

        private void OnDisable()
        {
            if (subscribed != null) subscribed.ProgressChanged -= MarkDirty;
            subscribed = null;
        }

        private void MarkDirty() => dirty = true;

        private void LateUpdate()
        {
            var s = S;
            if (s != null && subscribed != s)
            {
                if (subscribed != null) subscribed.ProgressChanged -= MarkDirty;
                subscribed = s;
                s.ProgressChanged += MarkDirty;
                dirty = true;
            }
            if (dirty) { dirty = false; Refresh(s); }
            Show(shown && !FullScreenCard);
        }

        private bool shown;

        private void Refresh(GameSession3D s)
        {
            var quest = QuestDef3D.Current(s, out var current);
            shown = quest != null;
            if (!shown) return;
            SetText(step, quest.StepText(s, current));
            var sprite = P.PortraitOf(quest.GiverOf(current));
            if (portrait != null) { portrait.sprite = sprite; portrait.enabled = sprite != null; }
            int total = quest.steps.Count, done = 0;
            foreach (var st in quest.steps) if (quest.StepDone(s, st)) done++;
            bool ticks = total <= checks.Count;
            SetActive(checksRoot, ticks);
            SetActive(counter, !ticks);
            if (!ticks) SetText(counter, $"{done}/{total}");
            for (int i = 0; i < checks.Count; i++)
            {
                SetActive(checks[i].root, i < total);
                if (i < total) SetActive(checks[i].tick, quest.StepDone(s, quest.steps[i]));
            }
        }
    }
}
