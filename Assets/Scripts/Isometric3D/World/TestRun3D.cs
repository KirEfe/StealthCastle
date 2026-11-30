using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Тестовый забег (только в редакторе): генератор собирает не случайный уровень, а старт → выбранные куски → выход.
    /// Цепочка и флаг лежат в EditorPrefs: статические поля сбрасываются при входе в Play mode.
    /// Флаг ставит кнопка «Играть» (инспектор куска или генератора) и снимает выход из Play mode —
    /// следующий обычный запуск снова собирает случайные уровни.
    /// </summary>
    public static class TestRun3D
    {
        public const string ChainKey = "StealthCastle.TestRun.Chain";   // Пути ассетов PieceData3D через '|'
        public const string ActiveKey = "StealthCastle.TestRun.Active";

        /// <summary>Идёт тестовый забег</summary>
        public static bool Active
        {
            get
            {
#if UNITY_EDITOR
                return Application.isPlaying && UnityEditor.EditorPrefs.GetBool(ActiveKey, false) && LoadChain().Count > 0;
#else
                return false;
#endif
            }
        }

        /// <summary>Сохранённая цепочка кусков (в редакторе; в сборке — пусто)</summary>
        public static List<PieceData3D> LoadChain()
        {
            var chain = new List<PieceData3D>();
#if UNITY_EDITOR
            string raw = UnityEditor.EditorPrefs.GetString(ChainKey, "");
            foreach (var path in raw.Split('|'))
            {
                if (string.IsNullOrEmpty(path)) continue;
                var data = UnityEditor.AssetDatabase.LoadAssetAtPath<PieceData3D>(path);
                if (data != null && data.Prefab != null) chain.Add(data);
            }
#endif
            return chain;
        }

#if UNITY_EDITOR
        public static void SaveChain(IEnumerable<PieceData3D> chain)
        {
            var paths = new List<string>();
            foreach (var data in chain)
            {
                if (data == null) continue;
                paths.Add(UnityEditor.AssetDatabase.GetAssetPath(data));
            }
            UnityEditor.EditorPrefs.SetString(ChainKey, string.Join("|", paths));
        }
#endif
    }
}
