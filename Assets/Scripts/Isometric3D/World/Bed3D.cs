namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Кровать в доме (W4): ночью «спать до утра», днём «ждать ночи».
    /// Ночь можно проспать — поэтому ночная награда должна быть заметно лучше дневной (W5–W6)
    /// </summary>
    public class Bed3D : WorldInteractable3D
    {
        protected override string Prompt => DayNight3D.Current == null ? null
            : DayNight3D.Current.IsNight ? "[E]  Спать до утра" : "[E]  Ждать ночи";

        protected override void Interact() => World3D.Current?.Sleep();
    }
}
