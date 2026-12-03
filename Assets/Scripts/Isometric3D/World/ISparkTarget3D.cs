namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// То, что зажигает искра Огня (FireSpell3D): огонь-маяк (К3), очаг пролога (К26).
    /// FireSpell3D ищет его у задетого коллайдера и выше по иерархии
    /// </summary>
    public interface ISparkTarget3D
    {
        /// <summary>Искра попала. true — искра на этом гаснет; false — летит дальше (огонь уже горит)</summary>
        bool TakeSpark();
    }
}
