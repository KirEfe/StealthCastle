using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Ресурсы мира (W5): два дневных и ночной лунник. Ночные растут только ночью и ценнее.
    /// 2026-11-30: ресурс «Светлячки» (индекс 3) удалён — путался со Светлячком-проводником; в сценах его не было.
    /// Индексы 0–2 не менялись (их хранят ResourceNode3D в сценах и массивы в сохранении)
    /// </summary>
    public enum ResourceKind3D { Herb, Mushroom, Moonflower }

    public static class Resources3D
    {
        public const int Count = 3;

        public static string Name(ResourceKind3D kind) => kind switch
        {
            ResourceKind3D.Herb => "Травы",
            ResourceKind3D.Mushroom => "Грибы",
            _ => "Лунник",
        };

        public static bool IsNight(ResourceKind3D kind) => kind == ResourceKind3D.Moonflower;

        /// <summary>Ценность единицы — для сравнения дня с ночью в телеметрии</summary>
        public static int Value(ResourceKind3D kind) => IsNight(kind) ? 3 : 1;

        public static Color Tint(ResourceKind3D kind) => kind switch
        {
            ResourceKind3D.Herb => new Color(0.35f, 0.8f, 0.3f),
            ResourceKind3D.Mushroom => new Color(0.85f, 0.35f, 0.25f),
            _ => new Color(0.55f, 0.8f, 1f),
        };
    }
}
