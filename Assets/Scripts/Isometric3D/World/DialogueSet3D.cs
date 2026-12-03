using System;
using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Все тексты среза по ключу (реплики, строки заданий, подсказки, карточка страницы) — одно место для каждого текста.
    /// Источник правды — таблица «ключ → текст» в docs/03_WORLD §5 (пишет геймдизайн); ассет — её перенос.
    /// {0} — подстановка (число маяков, клавиша). Ассет — Resources/DialogueSet3D
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Dialogue Set", fileName = "DialogueSet3D")]
    public class DialogueSet3D : ScriptableObject
    {
        [Serializable]
        public class Entry
        {
            public string key;
            [Tooltip("Подпись говорящего в HUD; пусто — без подписи (подсказка, строка задания, надпись)")]
            public string speaker;
            [TextArea(2, 6)] public string text;
        }

        public List<Entry> entries = new List<Entry>();

        private Dictionary<string, Entry> map;
        private static DialogueSet3D active;
        private static readonly HashSet<string> warned = new HashSet<string>();

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() { active = null; warned.Clear(); }

        public static DialogueSet3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<DialogueSet3D>("DialogueSet3D");
                if (active == null)
                {
                    active = CreateInstance<DialogueSet3D>();
                    active.name = "DialogueSet3D (default, no asset)";
                }
                return active;
            }
        }

        private void OnValidate() => map = null; // Правки в инспекторе — сразу в игре

        public Entry Find(string key)
        {
            if (string.IsNullOrEmpty(key)) return null;
            if (map == null)
            {
                map = new Dictionary<string, Entry>();
                foreach (var e in entries)
                    if (e != null && !string.IsNullOrEmpty(e.key)) map[e.key] = e;
            }
            if (map.TryGetValue(key, out var entry)) return entry;
            if (warned.Add(key)) Debug.LogWarning($"[DialogueSet3D] No text for key '{key}'");
            return null;
        }

        /// <summary>Текст по ключу с подстановкой {0}; ключа нет — сам ключ в скобках (видно в игре, что текста не хватает)</summary>
        public static string Text(string key, params object[] args)
        {
            var e = Default.Find(key);
            var text = e != null ? e.text : $"[{key}]";
            return args != null && args.Length > 0 ? SafeFormat(text, args) : text;
        }

        public static string Speaker(string key) => Default.Find(key)?.speaker;

        private static string SafeFormat(string text, object[] args)
        {
            try { return string.Format(text, args); }
            catch (FormatException) { return text; }
        }
    }
}
