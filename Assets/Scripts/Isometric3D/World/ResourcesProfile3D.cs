using System;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Ресурсы, сумка, сундук и свечи у камина (02 §13, К17–К20): все числа. Тексты — ключами DialogueSet3D.
    /// Ассет — Resources/ResourcesProfile3D
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Resources Profile", fileName = "ResourcesProfile3D")]
    public class ResourcesProfile3D : ScriptableObject
    {
        [Serializable]
        public class Kind
        {
            [Tooltip("Для заметок: какой это вид (индекс = номер в списке)")]
            public string note;
            [Tooltip("Ключ названия в DialogueSet3D")]
            public string nameKey;
            [Tooltip("Сколько ложится в сумку за одно E у точки (воск — дикие соты; улей — hivePortion)")]
            [Min(1)] public int portion = 1;
        }

        [Tooltip("Виды по индексу ResourceKind3D (0 травы … 9 глина; 2 — убранный лунник)")]
        public Kind[] kinds = new Kind[Resources3D.Count];

        [Header("Сумка (К18)")]
        [Min(1)] public int bagSlots = 6;
        [Tooltip("Предел стопки одного вида в ячейке сумки")]
        [Min(1)] public int bagStack = 10;

        [Header("Сундук (К19)")]
        [Min(1)] public int chestSlots = 24;
        [Min(1)] public int chestStack = 40;

        [Header("Свечи у камина (К20)")]
        [Tooltip("Воска на одну свечу")]
        [Min(0)] public int candleWax = 2;
        [Tooltip("Крапивы на одну свечу (фитиль)")]
        [Min(0)] public int candleNettle = 1;
        [Tooltip("Какой вид свечи делает камин (индекс WitchcraftProfile3D.tiers)")]
        [Min(0)] public int candleTier = 0;

        [Header("Точки сбора")]
        [Tooltip("Улей во дворе (ResourceNode3D.hive): воска за одно E, раз в сутки. Ровно одна свеча в день (02 §13) — и первая свеча пролога (К23)")]
        [Min(1)] public int hivePortion = 2;
        [Tooltip("Дальность E у точки сбора, м")]
        [Min(0.3f)] public float gatherRadius = 1.6f;

        [Header("Тексты (ключи DialogueSet3D)")]
        public string gatherPromptKey = "prompt.gather";
        public string bagFullKey = "ui.bag.full";
        public string bagTitleKey = "ui.bag.title";
        public string chestTitleKey = "ui.chest.title";
        public string depositAllKey = "ui.chest.deposit_all";
        public string discardKey = "ui.bag.discard";
        public string bagCloseKey = "ui.bag.close";
        public string chestCloseKey = "ui.chest.close";
        public string hearthPromptKey = "prompt.hearth.candle";
        public string hearthMadeKey = "rjabina.hearth.made";
        public string hearthNothingKey = "rjabina.hearth.nothing";
        public string chestPromptKey = "prompt.chest.open";

        public Kind Get(ResourceKind3D kind)
        {
            int i = (int)kind;
            return kinds != null && i >= 0 && i < kinds.Length ? kinds[i] : null;
        }

        public string NameOf(ResourceKind3D kind)
        {
            var k = Get(kind);
            return k != null && !string.IsNullOrEmpty(k.nameKey) ? DialogueSet3D.Text(k.nameKey) : kind.ToString();
        }

        public int PortionOf(ResourceKind3D kind) => Get(kind)?.portion ?? 1;

        private static ResourcesProfile3D active;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => active = null;

        public static ResourcesProfile3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<ResourcesProfile3D>("ResourcesProfile3D");
                if (active == null)
                {
                    active = CreateInstance<ResourcesProfile3D>();
                    active.name = "ResourcesProfile3D (default, no asset)";
                }
                return active;
            }
        }
    }
}
