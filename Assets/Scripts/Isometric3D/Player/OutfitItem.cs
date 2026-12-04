using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Слот одежды героини. Номер слота — его слой (изнутри наружу), таблица «Слоты и слои» в 07_PIPELINE §9.1.
    /// В слоте одна вещь: новая заменяет старую
    /// </summary>
    public enum OutfitSlot
    {
        Hair = 0,   // слой 0 — тело: волосы «свободные» или «под шляпу» (вещь выбирает Outfit, не игрок)
        Legs = 1,
        Upper = 2,
        Lower = 3,
        Feet = 4,
        Belt = 5,
        Cloak = 6,
        Head = 7,
        Back = 8,
    }

    /// <summary>
    /// Вещь героини (07_PIPELINE §9.1, требование к коду 1): модель на общем скелете тела, какие зоны тела прячет,
    /// какие волосы под ней, пружины ткани. Надевает HeroineOutfit3D. Всё правится в инспекторе ассета
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Outfit Item", fileName = "OutfitItem")]
    public class OutfitItem : ScriptableObject
    {
        [Tooltip("Слот (он же слой одежды): в слоте одна вещь")]
        public OutfitSlot slot = OutfitSlot.Upper;

        [Header("Модель")]
        [Tooltip("Игровая модель (LOD1, «игра»): FBX со скелетом Mixamo, кости ищутся на теле по имени")]
        public GameObject model;
        [Tooltip("Материал игровой модели (ткань в один слой — двусторонний)")]
        public Material material;
        [Tooltip("Витрина (LOD0) для инвентаря и смены одежды; пусто — та же игровая модель")]
        public GameObject showcaseModel;
        [Tooltip("Материал витрины; пусто — материал игровой модели")]
        public Material showcaseMaterial;
        [Tooltip("Перекраска: умножается на цвет материала (белый — как в текстуре)")]
        public Color tint = Color.white;

        [Header("Тело под вещью")]
        [Tooltip("Зоны тела, которые вещь прячет: конец имени материала зоны (Z_Hips → Heroine_Body_Z_Hips)")]
        public string[] hidesZones = new string[0];
        [Tooltip("Под вещью волосы «под шляпу» (прижатые), а не свободные")]
        public bool hatHair;

        [Header("Пружины ткани")]
        [Tooltip("Профили пружин вещи (по профилю — цепочки костей с его префиксом): создаются вместе с вещью")]
        public ClothSpringProfile3D[] springs = new ClothSpringProfile3D[0];
    }
}
