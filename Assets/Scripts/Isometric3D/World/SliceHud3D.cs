using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// ВРЕМЕННЫЙ вывод среза на OnGUI: строка задания (К1), реплики (02 §16, п. 7). Пока открыта карточка страницы — молчит.
    /// Реплика переживает смену сцены (калитка). Активный дар и колесо — Gifts3D. Подсказка, медальон и карточка — уже префабы (UI.Hud3D).
    /// Уйдёт целиком, когда строка задания и реплики переедут в UI.Hud3D; поэтому вид — здесь, а не в профиле.
    /// Создаётся World3D в каждой игровой сцене
    /// </summary>
    public class SliceHud3D : MonoBehaviour
    {
        private static SliceHud3D current;
        private string questLine;
        private GUIStyle questStyle, speechStyle, speakerStyle;
        // Реплика — статично и по реальному времени: сказанное у калитки дочитывается уже в лесу
        private static string speaker, speech;
        private static float speechUntil;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatics() { speech = null; }

        /// <summary>Показать реплику: кто говорит (пусто — без подписи) и текст. Время — SliceProfile3D</summary>
        public static void Say(string who, string text)
        {
            if (string.IsNullOrEmpty(text)) return;
            var p = SliceProfile3D.Default;
            speaker = who;
            speech = text;
            speechUntil = Time.unscaledTime + p.speechMinSeconds + p.speechSecondsPerChar * text.Length;
        }

        /// <summary>Реплика ещё на экране (подсказку лучше показать после неё)</summary>
        public static bool Speaking => !string.IsNullOrEmpty(speech) && Time.unscaledTime < speechUntil;

        private void OnEnable()
        {
            current = this;
            var session = GameSession3D.Instance;
            if (session != null) session.ProgressChanged += Refresh;
            Refresh();
        }

        private void OnDisable()
        {
            if (current == this) current = null;
            var session = GameSession3D.Existing;
            if (session != null) session.ProgressChanged -= Refresh;
        }

        private void Refresh()
        {
            var s = GameSession3D.Existing;
            questLine = QuestDef3D.CurrentLine(s);
        }

        private void OnGUI()
        {
            bool showSpeech = !string.IsNullOrEmpty(speech) && Time.unscaledTime < speechUntil;
            if (UI.PageCard3D.IsOpen || (string.IsNullOrEmpty(questLine) && !showSpeech)) return;
            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            if (questStyle == null)
            {
                questStyle = new GUIStyle(GUI.skin.label) { fontSize = 17, alignment = TextAnchor.UpperCenter, richText = true, wordWrap = true };
                questStyle.normal.textColor = new Color(0.95f, 0.9f, 0.75f);
                speechStyle = new GUIStyle(GUI.skin.box) { fontSize = 18, alignment = TextAnchor.UpperCenter, wordWrap = true, padding = new RectOffset(16, 16, 10, 10) };
                speechStyle.normal.textColor = Color.white;
                speakerStyle = new GUIStyle(GUI.skin.label) { fontSize = 16, fontStyle = FontStyle.Bold, alignment = TextAnchor.LowerCenter };
                speakerStyle.normal.textColor = new Color(1f, 0.8f, 0.5f);
            }
            float w = Screen.width / scale;
            if (!string.IsNullOrEmpty(questLine)) GUI.Label(new Rect(w * 0.5f - 300f, 12f, 600f, 48f), questLine, questStyle);
            if (showSpeech)
            {
                // У низа экрана; подсказка «E — …» — плашкой над предметом (UI.PromptPlates3D)
                float bw = 640f, bh = speechStyle.CalcHeight(new GUIContent(speech), bw);
                float y = 720f * 0.78f - bh;
                GUI.Box(new Rect(w * 0.5f - bw * 0.5f, y, bw, bh), speech, speechStyle);
                if (!string.IsNullOrEmpty(speaker)) GUI.Label(new Rect(w * 0.5f - bw * 0.5f, y - 26f, bw, 24f), speaker, speakerStyle);
            }
            GUI.matrix = Matrix4x4.identity;
        }
    }
}
