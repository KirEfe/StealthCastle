using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Комплект героини (07_PIPELINE §9.1, требование к коду 2): тело, два варианта волос и вещи по слотам.
    /// Стартовый комплект — список items; надевает HeroineOutfit3D. Правится в инспекторе ассета
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Outfit", fileName = "Outfit")]
    public class Outfit : ScriptableObject
    {
        [Header("Тело")]
        [Tooltip("Материал видимых зон тела (кожа, бельё)")]
        public Material bodyMaterial;
        [Tooltip("Материал спрятанной зоны: не рисуется ни в каком проходе (шейдер StealthCastle/HiddenZone3D)")]
        public Material hiddenZoneMaterial;

        [Header("Волосы (слой 0)")]
        [Tooltip("Волосы без шляпы")]
        public OutfitItem hairFree;
        [Tooltip("Волосы под шляпу: надеваются, если на героине вещь с hatHair")]
        public OutfitItem hairHat;

        [Header("Вещи")]
        [Tooltip("Стартовый комплект: в слоте одна вещь, при повторе слота берётся последняя")]
        public List<OutfitItem> items = new List<OutfitItem>();

        [Header("Контур")]
        [Tooltip("Материал контура (шейдер Outline3D) — скиннится вместе с каждой вещью; пусто — без контура")]
        public Material outline;
    }
}
