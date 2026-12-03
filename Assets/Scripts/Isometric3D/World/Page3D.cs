using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Страница гримуара (К8): E — поднять → карточка на весь экран (заголовок, текст сестры, дар) → флаг и дар сразу.
    /// Поднятая страница прячет свой вид (дочерние объекты). Настройки — SliceProfile3D.Page. Вешает SliceProfile3D.Bind
    /// </summary>
    public class Page3D : WorldInteractable3D
    {
        private SliceProfile3D.Page data;

        public void Init(SliceProfile3D.Page page)
        {
            data = page;
            radius = page.radius;
            ApplyTaken();
        }

        private bool Taken => data != null && GameSession3D.Instance.HasFlag(data.flag);

        protected override string Prompt => data != null && !Taken ? DialogueSet3D.Text(data.promptKey) : null;

        protected override void Interact()
        {
            if (data == null || Taken) return;
            var s = GameSession3D.Instance;
            Core.Telemetry3D.Event("page_found").Str("page", name).Str("gift", data.giftId).At(transform.position).Send();
            // Карточка — пауза и момент; дар выдаём после неё, чтобы подсказка про Q пришла уже на живой экран
            UI.PageCard3D.Show(data.giftId, DialogueSet3D.Text(data.titleKey), DialogueSet3D.Speaker(data.bodyKey), DialogueSet3D.Text(data.bodyKey),
                DialogueSet3D.Text(data.giftKey), () =>
                {
                    s.SetFlag(data.flag);
                    s.GiveGift(data.giftId);
                    ApplyTaken();
                });
        }

        private void ApplyTaken()
        {
            if (!Taken) return;
            foreach (Transform child in transform) child.gameObject.SetActive(false);
        }
    }
}
