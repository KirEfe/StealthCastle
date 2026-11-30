using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>Короткая строка о мороках над полоской маны (касание, развеян)</summary>
    public class MorokNotes : MonoBehaviour
    {
        private static MorokNotes instance;
        private string text;
        private float shownAt = -10f;
        private GUIStyle style;

        public static void Show(string message)
        {
            if (instance == null)
            {
                var go = new GameObject("MorokNotes");
                instance = go.AddComponent<MorokNotes>();
            }
            instance.text = message;
            instance.shownAt = Time.time;
        }

        private void OnGUI()
        {
            if (Time.time - shownAt > 1.6f || string.IsNullOrEmpty(text)) return;
            float scale = Screen.height / 720f;
            GUI.matrix = Matrix4x4.Scale(new Vector3(scale, scale, 1f));
            if (style == null)
            {
                style = new GUIStyle(GUI.skin.label) { fontSize = 16, alignment = TextAnchor.MiddleLeft, richText = true };
                style.normal.textColor = new Color(1f, 0.6f, 0.35f);
            }
            GUI.Label(new Rect(18f, 156f, 500f, 24f), text, style);
            GUI.matrix = Matrix4x4.identity;
        }

        private void OnDestroy() { if (instance == this) instance = null; }
    }
}
