using System;
using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Задание (К1): шаги с условиями. Состояния у задания нет — только флаги и счётчики сессии (GameSession3D).
    /// Текущий шаг = первый невыполненный, поэтому строка в HUD всегда совпадает с ходом игры.
    /// Текст шага — по ключу из DialogueSet3D (у каждого текста одно место). Ассеты — Resources/Quests; ключи флагов — SliceKeys3D
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Quest", fileName = "Quest")]
    public class QuestDef3D : ScriptableObject
    {
        [Serializable]
        public class Step
        {
            [Tooltip("Ключ строки в DialogueSet3D (кто дал — уже в тексте). {0} — значение счётчика шага")]
            public string textKey;
            [Tooltip("Шаг выполнен, когда стоит этот флаг (пусто — смотрим счётчик)")]
            public string doneFlag;
            [Tooltip("Или когда счётчик дошёл до цели")]
            public string counter;
            [Min(1)] public int target = 1;
            [Tooltip("Кто дал этот шаг — портрет в HUD (HudProfile3D.portraits). Пусто — giver задания")]
            public string giver;
        }

        [Tooltip("Кто дал задание — портрет в HUD (HudProfile3D.portraits: leshy, rjabina, zemlyanika, medallion)")]
        public string giver;

        [Tooltip("Задание видно, когда стоит этот флаг (пусто — с начала игры)")]
        public string startFlag;
        [Tooltip("Задания с меньшим номером показываются первыми (в HUD одна строка)")]
        public int order;
        public List<Step> steps = new List<Step>();

        public bool Started(GameSession3D s) => string.IsNullOrEmpty(startFlag) || s.HasFlag(startFlag);

        public bool StepDone(GameSession3D s, Step step) =>
            !string.IsNullOrEmpty(step.doneFlag) ? s.HasFlag(step.doneFlag)
            : !string.IsNullOrEmpty(step.counter) && s.GetCounter(step.counter) >= step.target;

        /// <summary>Первый невыполненный шаг; null — задание выполнено</summary>
        public Step CurrentStep(GameSession3D s)
        {
            foreach (var step in steps)
                if (!StepDone(s, step)) return step;
            return null;
        }

        public string GiverOf(Step step) => step != null && !string.IsNullOrEmpty(step.giver) ? step.giver : giver;

        public string StepText(GameSession3D s, Step step)
        {
            int n = string.IsNullOrEmpty(step.counter) ? 0 : Mathf.Min(s.GetCounter(step.counter), step.target);
            return DialogueSet3D.Text(step.textKey, n);
        }

        // --- Все задания --------------------------------------------------------------------

        private static QuestDef3D[] all;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => all = null;

        public static QuestDef3D[] All
        {
            get
            {
                if (all == null)
                {
                    all = Resources.LoadAll<QuestDef3D>("Quests");
                    Array.Sort(all, (a, b) => a.order != b.order ? a.order.CompareTo(b.order) : string.CompareOrdinal(a.name, b.name));
                }
                return all;
            }
        }

        /// <summary>Строка HUD: текущий шаг первого начатого и невыполненного задания; null — заданий нет</summary>
        public static string CurrentLine(GameSession3D s)
        {
            var quest = Current(s, out var step);
            return quest != null ? quest.StepText(s, step) : null;
        }

        /// <summary>Задание в HUD: первое начатое и невыполненное, и его текущий шаг; null — заданий нет</summary>
        public static QuestDef3D Current(GameSession3D s, out Step step)
        {
            step = null;
            if (s == null) return null;
            foreach (var quest in All)
            {
                if (!quest.Started(s)) continue;
                step = quest.CurrentStep(s);
                if (step != null) return quest;
            }
            return null;
        }
    }
}
