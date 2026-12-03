using System;
using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>Дар, который умеет применяться по ЛКМ (К11). Числа дара — в WitchcraftProfile3D</summary>
    public interface IGift3D
    {
        string GiftId { get; }
        float GiftCost { get; }
        void Cast();
    }

    /// <summary>
    /// Дары (02 §6, К11): какие есть, в каком порядке на колесе, что дано с начала, как работает Q.
    /// Числа самих даров (цена, радиус, время) — в WitchcraftProfile3D. Ассет — Resources/GiftsProfile3D
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Gifts Profile", fileName = "GiftsProfile3D")]
    public class GiftsProfile3D : ScriptableObject
    {
        [Serializable]
        public class Gift
        {
            [Tooltip("id дара (SliceKeys3D.Gift*)")]
            public string id;
            [Tooltip("Ключ названия в DialogueSet3D")]
            public string nameKey;
        }

        [Tooltip("Все дары по кругу колеса (8 к концу игры)")]
        public List<Gift> gifts = new List<Gift>();
        [Tooltip("Дары с начала игры, только если пролог выключен (SliceProfile3D.prologue.enabled). С прологом Огонь даёт ниша камина (К25)")]
        public string[] startGifts = { SliceKeys3D.GiftFire };

        [Header("Колесо даров (Q)")]
        [Tooltip("Q держат дольше — открывается колесо; короче — предыдущий дар, с (реальное время)")]
        [Min(0.05f)] public float wheelHoldSeconds = 0.25f;
        [Tooltip("Пока колесо открыто, время идёт медленнее: мана, мороки и сутки (1 — как обычно)")]
        [Range(0.01f, 1f)] public float wheelTimeScale = 0.15f;
        [Tooltip("Курсор ближе к центру колеса — ничего не выбрано, пиксели при высоте экрана 720")]
        [Min(0f)] public float wheelDeadZone = 30f;

        [Header("Подсказка про смену дара (один раз, когда даров стало два)")]
        public string switchHintKey = "hint.gift.switch";
        public string switchHintFlag = SliceKeys3D.HintGiftSwitchShown;

        public Gift Find(string id) => gifts.Find(g => g.id == id);
        public string NameOf(string id) { var g = Find(id); return g != null ? DialogueSet3D.Text(g.nameKey) : id; }

        private static GiftsProfile3D active;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() => active = null;

        public static GiftsProfile3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<GiftsProfile3D>("GiftsProfile3D");
                if (active == null)
                {
                    active = CreateInstance<GiftsProfile3D>();
                    active.name = "GiftsProfile3D (default, no asset)";
                }
                return active;
            }
        }
    }
}
