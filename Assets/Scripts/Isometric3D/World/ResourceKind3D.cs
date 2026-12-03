using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Ресурсы мира (02 §13). Индекс вида хранят ResourceNode3D в сценах и сумка/сундук в сохранении — номера НЕ менять.
    /// 2 — лунник, убран (2026-11-30): номер не переиспользуется, иначе оставшиеся в сцене лунники молча стали бы другим видом.
    /// Названия, порция, видимость — ResourcesProfile3D
    /// </summary>
    public enum ResourceKind3D
    {
        Herb = 0,
        Mushroom = 1,
        [InspectorName("(убран) Лунник")] Moonflower = 2,
        Wax = 3,
        Nettle = 4,
        Wood = 5,
        Resin = 6,
        Berry = 7,
        Birchbark = 8,
        Clay = 9,
    }

    public static class Resources3D
    {
        /// <summary>Размер массивов «по видам» (включая убранный лунник — его место пустует)</summary>
        public const int Count = 10;

        public static bool Removed(ResourceKind3D kind) => kind == ResourceKind3D.Moonflower;

        public static string Name(ResourceKind3D kind) => ResourcesProfile3D.Default.NameOf(kind);

        /// <summary>Ночных ресурсов сейчас нет (лунник убран; ночные — открытый вопрос, 02 §13)</summary>
        public static bool IsNight(ResourceKind3D kind) => false;

        /// <summary>Ценность единицы — для телеметрии</summary>
        public static int Value(ResourceKind3D kind) => 1;
    }
}
