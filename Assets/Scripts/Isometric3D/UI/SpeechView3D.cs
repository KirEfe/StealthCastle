using UnityEngine;
using StealthCastle.Isometric3D.World;

namespace StealthCastle.Isometric3D.UI
{
    /// <summary>
    /// Реплики (02 §16 п. 7, UI_Speech): Speaker — имя (пусто — скрыто), Line — строка; подложка сама по высоте текста.
    /// Say — откуда угодно; реплика живёт в статике и по реальному времени, поэтому сказанное у калитки дочитывается
    /// уже в лесу. Время на экране — SliceProfile3D.speechMinSeconds + speechSecondsPerChar × длина
    /// </summary>
    public class SpeechView3D : HudView3D
    {
        private static string speaker, line;
        private static float until;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() { line = null; speaker = null; }

        /// <summary>Показать реплику: кто говорит (пусто — без подписи) и текст</summary>
        public static void Say(string who, string text)
        {
            if (string.IsNullOrEmpty(text)) return;
            var p = SliceProfile3D.Default;
            speaker = who;
            line = text;
            until = Time.unscaledTime + p.speechMinSeconds + p.speechSecondsPerChar * text.Length;
        }

        /// <summary>Реплика ещё на экране (подсказку лучше показать после неё)</summary>
        public static bool Speaking => !string.IsNullOrEmpty(line) && Time.unscaledTime < until;

        private TMPro.TMP_Text who, text;

        private void Awake()
        {
            who = Part<TMPro.TMP_Text>("Speaker");
            text = Part<TMPro.TMP_Text>("Line");
        }

        private void LateUpdate()
        {
            bool on = Speaking && !PageCard3D.IsOpen;
            if (on)
            {
                bool named = !string.IsNullOrEmpty(speaker);
                SetActive(who, named);
                if (named) SetText(who, speaker);
                SetText(text, line);
            }
            Show(on);
        }
    }
}
