using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Узелок с добычей (К13, 02 §11): лежит там, где героиню забрал морок; E — добыча обратно в несённое.
    /// Один на весь мир (GameSession3D). Вид — префаб FxLibrary3D.bundle (тёплый огонёк), сам объект — логика.
    /// Появляется в своей сцене при загрузке (World3D.Awake → SpawnIfHere)
    /// </summary>
    public class Bundle3D : WorldInteractable3D
    {
        public static void SpawnIfHere(UnityEngine.SceneManagement.Scene scene)
        {
            var s = GameSession3D.Instance;
            if (!s.HasBundle || s.BundleScene != scene.name) return;
            var go = new GameObject("Узелок");
            UnityEngine.SceneManagement.SceneManager.MoveGameObjectToScene(go, scene);
            go.transform.position = s.BundlePosition;
            var b = go.AddComponent<Bundle3D>();
            b.radius = SliceProfile3D.Default.bundleRadius;
            FxLibrary3D.Spawn(FxLibrary3D.Default.bundle, "узелок", go.transform, Vector3.zero, Quaternion.identity);
        }

        protected override string Prompt => DialogueSet3D.Text(SliceProfile3D.Default.bundlePromptKey);

        protected override void Interact()
        {
            if (GameSession3D.Instance.TakeBundle()) Destroy(gameObject);
            else MorokNotes.Show(DialogueSet3D.Text(ResourcesProfile3D.Default.bagFullKey)); // Что не влезло — осталось в узелке
        }
    }
}
