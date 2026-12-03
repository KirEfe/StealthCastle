using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Общее для мороков (docs/03_WORLD §6): бесплотные порождения тумана. Их не убивают — развеивают: искра (FireSpell3D),
    /// позже Воздух. Касание отнимает ману (Touch), а не жизнь
    /// </summary>
    public abstract class Morok3D : MonoBehaviour
    {
        /// <summary>Уже развеян (ещё дымится или исчез)</summary>
        public bool Dispelled { get; protected set; }

        private float heldUntil = -1f;
        /// <summary>Держат корни (дар Земля, К9): не двигается и не бросается; искра развеивает как обычно</summary>
        public bool Held => Time.time < heldUntil;

        /// <summary>Корни схватили на seconds секунд. false — уже развеян</summary>
        public virtual bool Hold(float seconds)
        {
            if (Dispelled) return false;
            heldUntil = Mathf.Max(heldUntil, Time.time + seconds);
            return true;
        }

        /// <summary>Попала искра: развеять. false — не берёт (уже развеян)</summary>
        public abstract bool Dispel(string by);

        /// <summary>Касание морока: отнимает ману у героини. Ноль в тумане — «морок забирает» (Mana3D → World3D.MorokTakes)</summary>
        protected static void Touch(float mana, string who, Vector3 at)
        {
            var m = Mana3D.Current;
            if (m == null || mana <= 0f) return;
            m.Drain(mana);
            MorokNotes.Show($"{who}: −{mana:0} маны");
            Core.Telemetry3D.Event("morok_touch").Str("who", who).Num("mana", mana).Num("left", m.Value).At(at).Send();
        }

        /// <summary>Героиню сейчас нельзя трогать: дом, затемнение, только вошла в сцену</summary>
        protected static bool HeroineUntouchable(Vector3 heroine)
        {
            var world = World3D.Current;
            return world == null || world.Busy || world.InArrivalGrace || world.IsSafe(heroine);
        }
    }
}
