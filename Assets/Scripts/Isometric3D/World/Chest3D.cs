namespace StealthCastle.Isometric3D.World
{
    /// <summary>Сундук дома (К19): E — окно сундука рядом с сумкой; раскладка руками и «Выложить всё». Сложенное в безопасности</summary>
    public class Chest3D : WorldInteractable3D
    {
        protected override string Prompt => InventoryWindow3D.IsOpen ? null : DialogueSet3D.Text(ResourcesProfile3D.Default.chestPromptKey);

        protected override void Interact()
        {
            if (InventoryWindow3D.IsOpen) InventoryWindow3D.Close();
            else InventoryWindow3D.Open(true);
        }
    }
}
