using System;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// «Подойди и нажми E» без своей логики: подсказку и действие задаёт тот, кто вешает (пролог: круг камней, ниша камина).
    /// Подсказка null — места сейчас нет (E ничего не делает)
    /// </summary>
    public class ActionSpot3D : WorldInteractable3D
    {
        private Func<string> prompt;
        private Action act;

        public void Init(float range, Func<string> promptText, Action action)
        {
            radius = range;
            prompt = promptText;
            act = action;
        }

        protected override string Prompt => prompt?.Invoke();

        protected override void Interact()
        {
            if (!string.IsNullOrEmpty(Prompt)) act?.Invoke();
        }
    }
}
