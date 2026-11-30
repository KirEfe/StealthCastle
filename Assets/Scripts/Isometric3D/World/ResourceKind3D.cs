using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>Ресурсы мира (W5): два дневных и два ночных. Ночные растут только ночью и ценнее</summary>
    public enum ResourceKind3D { Herb, Mushroom, Moonflower, Firefly }

    public static class Resources3D
    {
        public const int Count = 4;

        public static string Name(ResourceKind3D kind) => kind switch
        {
            ResourceKind3D.Herb => "Травы",
            ResourceKind3D.Mushroom => "Грибы",
            ResourceKind3D.Moonflower => "Лунник",
            _ => "Светлячки",
        };

        public static bool IsNight(ResourceKind3D kind) => kind == ResourceKind3D.Moonflower || kind == ResourceKind3D.Firefly;

        /// <summary>Ценность единицы — для заданий (W6) и сравнения дня с ночью в телеметрии</summary>
        public static int Value(ResourceKind3D kind) => IsNight(kind) ? 3 : 1;

        public static Color Tint(ResourceKind3D kind) => kind switch
        {
            ResourceKind3D.Herb => new Color(0.35f, 0.8f, 0.3f),
            ResourceKind3D.Mushroom => new Color(0.85f, 0.35f, 0.25f),
            ResourceKind3D.Moonflower => new Color(0.55f, 0.8f, 1f),
            _ => new Color(1f, 0.9f, 0.35f),
        };
    }
}
