namespace StealthCastle.Isometric3D.World
{
    /// <summary>Сундук в доме (W5): E — сложить всё несённое; сложенное в безопасности и не теряется при поимке</summary>
    public class Chest3D : WorldInteractable3D
    {
        protected override string Prompt
        {
            get
            {
                var inv = Inventory3D.Current;
                if (inv == null) return null;
                string head = inv.CarriedTotal > 0 ? "[E]  Сложить в сундук" : "Сундук";
                return $"{head}\nВ сундуке: {inv.StashText()}";
            }
        }

        protected override void Interact() => Inventory3D.Current?.DepositAll();
    }
}
