using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Общий «говорящий» объект среза (К4–К6, ЛД12): Леший, Рябина, зарубка на дубе, дневник.
    /// Строки — SliceProfile3D.Talk: срабатывает первая, чьи флаги подходят; по E или сама (auto), когда героиня рядом.
    /// Реплика ставит флаги — так ходит задание. Вешает SliceProfile3D.Bind
    /// </summary>
    public class Talkable3D : WorldInteractable3D
    {
        private SliceProfile3D.Talk talk;

        /// <summary>
        /// Кто говорит, если он ходит (Keeper3D: дед бродит по поляне): от него меряется расстояние и по нему стоит подсказка.
        /// null — сам объект-метка
        /// </summary>
        public Transform Anchor { get; set; }

        public void Init(SliceProfile3D.Talk data)
        {
            talk = data;
            radius = data.radius;
        }

        protected override Vector3 InteractionPoint => Anchor != null ? Anchor.position : transform.position;

        public override Bounds FocusBounds(float fallbackSize = 1f)
        {
            if (Anchor == null) return base.FocusBounds(fallbackSize);
            bool any = false;
            var b = new Bounds(Anchor.position, new Vector3(fallbackSize, 0f, fallbackSize));
            foreach (var r in Anchor.GetComponentsInChildren<Renderer>())
            {
                if (r is ParticleSystemRenderer || r is TrailRenderer || r is LineRenderer) continue;
                if (any) b.Encapsulate(r.bounds); else { b = r.bounds; any = true; }
            }
            return b;
        }

        protected override string Prompt
        {
            get
            {
                var line = Pick(false);
                return line != null ? DialogueSet3D.Text(line.promptKey) : null;
            }
        }

        protected override void Interact()
        {
            var line = Pick(false);
            if (line != null) Say(line);
        }

        protected override void Update()
        {
            base.Update();
            if (talk == null || player == null) return;
            var world = World3D.Current;
            if (world == null || world.Busy) return;
            var d = player.transform.position - InteractionPoint;
            if (new Vector2(d.x, d.z).magnitude > talk.autoRadius || Mathf.Abs(d.y) > heightRange) return;
            var line = Pick(true);
            if (line != null) Say(line);
        }

        /// <summary>Первая подходящая строка: auto — только самосказываемые, иначе — только по E</summary>
        private SliceProfile3D.Line Pick(bool auto)
        {
            if (talk == null) return null;
            var s = GameSession3D.Instance;
            foreach (var line in talk.lines)
            {
                if (line.auto != auto || !Fits(s, line)) continue;
                return line;
            }
            return null;
        }

        private static bool Fits(GameSession3D s, SliceProfile3D.Line line)
        {
            foreach (var f in line.requireFlags) if (!string.IsNullOrEmpty(f) && !s.HasFlag(f)) return false;
            foreach (var f in line.forbidFlags) if (s.HasFlag(f)) return false;
            return true;
        }

        private void Say(SliceProfile3D.Line line)
        {
            var text = DialogueSet3D.Text(line.textKey);
            if (line.appendKeys != null)
                foreach (var key in line.appendKeys)
                    if (!string.IsNullOrEmpty(key)) text += "\n\n" + DialogueSet3D.Text(key);
            UI.SpeechView3D.Say(DialogueSet3D.Speaker(line.textKey), text);
            Core.Telemetry3D.Event("talk").Str("who", name).Str("key", line.textKey).At(transform.position).Send();
            var s = GameSession3D.Instance;
            foreach (var f in line.setFlags) s.SetFlag(f);
        }
    }
}
