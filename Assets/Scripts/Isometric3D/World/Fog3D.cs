using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Сила тумана (M1a): общая сила × ночь × местные круги. Общая живёт в сессии (спасённые Хранители) и переживает
    /// переходы между сценами; числа — FogProfile3D. Читают: Mana3D (расход маны), HUD, F1; позже — вид тумана (M1b),
    /// «морок забирает» (M2), появление мороков
    /// </summary>
    public static class Fog3D
    {
        private static FogProfile3D P => FogProfile3D.Default;

        /// <summary>Общая сила на весь лес: начальная × savedKeeperFactor^спасённых Хранителей</summary>
        public static float Global => P.baseStrength * Mathf.Pow(P.savedKeeperFactor, GameSession3D.Instance.KeepersSaved);

        /// <summary>Ночью — nightMultiplier, днём — 1</summary>
        public static float PhaseFactor => GameSession3D.Instance.IsNight ? P.nightMultiplier : 1f;

        /// <summary>Местные круги: участок дома (homeFactor) и все FogClearing3D, перемноженные</summary>
        public static float LocalFactor(Vector3 position)
        {
            var world = World3D.Current;
            if (world != null && world.IsSafe(position)) return P.homeFactor;
            float factor = 1f;
            var clearings = FogClearing3D.All;
            for (int i = 0; i < clearings.Count; i++) factor *= clearings[i].FactorAt(position);
            return factor;
        }

        public static float StrengthAt(Vector3 position) => Global * PhaseFactor * LocalFactor(position);

        /// <summary>Маны в секунду, которые туман тянет в этой точке</summary>
        public static float ManaDrainAt(Vector3 position) => StrengthAt(position) * P.manaDrainPerStrength;
    }
}
