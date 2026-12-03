using System.Collections.Generic;
using System.IO;
using System.Text;
using System.Text.RegularExpressions;
using StealthCastle.Isometric3D.World;
using UnityEditor;
using UnityEngine;

namespace StealthCastle.Isometric3D.EditorTools
{
    /// <summary>
    /// Тексты среза: таблица «ключ → текст» в docs/03_WORLD.md §5 (правит геймдизайн) → Resources/DialogueSet3D.
    /// Ключ есть — текст и подпись говорящего заменяются; нет — добавляется; повторы ключа в ассете убираются (первый остаётся).
    /// Ключи ассета, которых нет в таблице, не трогаются (пишутся в отчёт). В тексте «/» — новая строка (затемнения fade.*);
    /// пояснение после закрывающей кавычки («…» (шёпотом)) в ассет не идёт
    /// </summary>
    public static class DialogueSync3D
    {
        private const string DocPath = "docs/03_WORLD.md";
        private const string AssetPath = "Assets/Prefabs/Isometric3D/Resources/DialogueSet3D.asset";

        [MenuItem("StealthCastle/3D/Texts/Sync DialogueSet from docs (03_WORLD §5)")]
        public static void SyncMenu() => Debug.Log(Sync());

        public static string Sync()
        {
            var docFile = Path.Combine(Directory.GetParent(Application.dataPath).FullName, DocPath);
            if (!File.Exists(docFile)) return "[DialogueSync3D] Нет " + DocPath;
            var set = AssetDatabase.LoadAssetAtPath<DialogueSet3D>(AssetPath);
            if (set == null) return "[DialogueSync3D] Нет " + AssetPath;

            var rows = Parse(File.ReadAllLines(docFile, Encoding.UTF8));
            Undo.RecordObject(set, "Sync DialogueSet");
            var seen = new HashSet<string>();
            var kept = new List<DialogueSet3D.Entry>();
            int dupes = 0;
            foreach (var e in set.entries)
            {
                if (e == null || string.IsNullOrEmpty(e.key)) continue;
                if (!seen.Add(e.key)) { dupes++; continue; }
                kept.Add(e);
            }
            var byKey = new Dictionary<string, DialogueSet3D.Entry>();
            foreach (var e in kept) byKey[e.key] = e;

            int added = 0, changed = 0;
            foreach (var row in rows)
            {
                if (byKey.TryGetValue(row.key, out var e))
                {
                    if (e.text != row.text || (e.speaker ?? "") != row.speaker) changed++;
                    e.text = row.text;
                    e.speaker = row.speaker;
                }
                else
                {
                    e = new DialogueSet3D.Entry { key = row.key, speaker = row.speaker, text = row.text };
                    kept.Add(e);
                    byKey[row.key] = e;
                    added++;
                }
            }
            var docKeys = new HashSet<string>();
            foreach (var row in rows) docKeys.Add(row.key);
            var orphans = new List<string>();
            foreach (var e in kept) if (!docKeys.Contains(e.key)) orphans.Add(e.key);

            set.entries = kept;
            EditorUtility.SetDirty(set);
            AssetDatabase.SaveAssetIfDirty(set);
            return $"[DialogueSync3D] Таблица: {rows.Count} ключей. Добавлено {added}, изменено {changed}, повторов убрано {dupes}. " +
                   (orphans.Count > 0 ? "Нет в таблице (оставлены): " + string.Join(", ", orphans) : "Лишних ключей нет");
        }

        private struct Row { public string key, speaker, text; }

        // | `ключ` | где | кто | «текст» |
        private static readonly Regex RowRx = new Regex(@"^\|\s*`([a-z0-9_.]+)`\s*\|([^|]*)\|([^|]*)\|(.*)\|\s*$");

        private static List<Row> Parse(string[] lines)
        {
            var rows = new List<Row>();
            bool inSection = false;
            foreach (var line in lines)
            {
                if (line.StartsWith("## ")) inSection = line.StartsWith("## 5.");
                if (!inSection) continue;
                var m = RowRx.Match(line);
                if (!m.Success) continue;
                string who = m.Groups[3].Value.Trim();
                if (who == "—" || who == "-") who = "";
                string text = m.Groups[4].Value.Trim();
                int open = text.IndexOf('«'), close = text.LastIndexOf('»');
                if (open >= 0 && close > open) text = text.Substring(open + 1, close - open - 1);
                text = text.Replace(" / ", "\n");
                rows.Add(new Row { key = m.Groups[1].Value, speaker = who, text = text });
            }
            return rows;
        }
    }
}
