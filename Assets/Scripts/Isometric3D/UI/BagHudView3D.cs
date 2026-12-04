using UnityEngine;
using UnityEngine.UI;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Сумка в HUD (02 §16 п. 9, UI_BagHud): без рисунка содержимого (решение автора 2026-12-04) — Count/Text «занято/всего»
    /// ячеек; все ячейки заняты — Bag выкл., BagFull и FullLabel вкл. При подборе — Pickup «+N» с иконкой вида
    /// (появление/видно/угасание — HudProfile3D.pickupTimes), отказ «сумка полна» — вспышка Flash.
    /// Видна вне дома, когда в сумке что-то есть, и ещё bagShowAfterPickupSeconds после подбора; при открытом окне — скрыта
    /// </summary>
    public class BagHudView3D : HudView3D
    {
        private Transform bag, bagFull, fullLabel;
        private TMPro.TMP_Text count, pickupText;
        private CanvasGroup pickup, flash;
        private Image pickupIcon;
        private float pickupAt = -100f, flashAt = -100f;

        private void Awake()
        {
            bag = Part("Bag");
            bagFull = Part("BagFull");
            fullLabel = Part("FullLabel");
            count = Part<TMPro.TMP_Text>("Count/Text");
            pickup = GroupOf(Part("Pickup"));
            pickupIcon = Part<Image>("Pickup/Icon");
            pickupText = Part<TMPro.TMP_Text>("Pickup/Text");
            flash = GroupOf(Part("Flash"));
            if (pickup != null) pickup.alpha = 0f;
            if (flash != null) flash.alpha = 0f;
            var fullText = Part<TMPro.TMP_Text>("FullLabel/Text", false);
            SetText(fullText, DialogueSet3D.Text(ResourcesProfile3D.Default.bagFullKey));
        }

        private void OnEnable()
        {
            Inventory3D.Gathered += OnGathered;
            Inventory3D.Refused += OnRefused;
        }

        private void OnDisable()
        {
            Inventory3D.Gathered -= OnGathered;
            Inventory3D.Refused -= OnRefused;
        }

        private void OnGathered(ResourceKind3D kind, int n)
        {
            pickupAt = Time.unscaledTime;
            SetSprite(pickupIcon, P.IconOf(kind));
            SetText(pickupText, "+" + n);
        }

        private void OnRefused() => flashAt = Time.unscaledTime;

        private void LateUpdate()
        {
            var s = S;
            if (s == null || FullScreenCard || InventoryWindow3D.IsOpen) { Show(false, true); return; }
            var store = s.Bag;
            int used = 0;
            for (int i = 0; i < store.SlotCount; i++) if (!store[i].Empty) used++;
            bool full = used >= store.SlotCount;
            SetText(count, string.Format(P.bagCountFormat, used, store.SlotCount));
            SetActive(bag, !full);
            SetActive(bagFull, full);
            SetActive(fullLabel, full);

            float now = Time.unscaledTime;
            var t = P.pickupTimes;
            float since = now - pickupAt;
            float a = since < t.x ? since / Mathf.Max(0.001f, t.x)
                    : since < t.x + t.y ? 1f
                    : 1f - (since - t.x - t.y) / Mathf.Max(0.001f, t.z);
            if (pickup != null) pickup.alpha = Mathf.Clamp01(a);
            float f = 1f - (now - flashAt) / P.refuseFlashSeconds;
            if (flash != null) flash.alpha = Mathf.Clamp01(f);

            bool recent = now - pickupAt < P.bagShowAfterPickupSeconds || f > 0f;
            Show((used > 0 && !HeroineSafe) || recent);
        }
    }
}
