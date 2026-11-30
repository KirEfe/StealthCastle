using UnityEngine;
using UnityEngine.SceneManagement;
#if UNITY_EDITOR
using UnityEditor.SceneManagement;
#endif

namespace StealthCastle.Isometric3D.Core
{
    /// <summary>
    /// Менеджер игры: живёт между сценами (синглтон), держит отладочную панель F1, состояние «игра / пауза / загрузка»,
    /// перезагрузку сцены и живое применение баланса к героине.
    /// 2026-11-30: роглайт (забег, уровни, хаб, добыча, вступление, победа и поимка) удалён — в игре один проигрыш,
    /// «морок забирает» (World3D), и его ведёт мир, а не менеджер.
    /// </summary>
    public class GameManager3D : MonoBehaviour
    {
        public static GameManager3D Instance { get; private set; }

        [Header("References")]
        [SerializeField] private Player.PlayerController3D playerController;

        /// <summary>Loading — сцена грузится; Playing — героиня в мире (дом или лес); Paused — пауза</summary>
        public enum GameState { Loading, Playing, Paused }
        public GameState CurrentState { get; private set; } = GameState.Loading;
        public bool IsPlaying => CurrentState == GameState.Playing;

        private int initializedSceneHandle = -1;

        private void Awake()
        {
            if (Instance != null && Instance != this)
            {
                Destroy(gameObject);
                return;
            }
            Instance = this;
            DontDestroyOnLoad(gameObject);
#if UNITY_EDITOR || DEVELOPMENT_BUILD
            // Отладочная панель F1 живёт вместе с менеджером — во всех сценах
            if (GetComponent<Testing.DebugPanel3D>() == null) gameObject.AddComponent<Testing.DebugPanel3D>();
#endif
        }

        private void OnEnable() => SceneManager.sceneLoaded += OnSceneLoaded;
        private void OnDisable() => SceneManager.sceneLoaded -= OnSceneLoaded;

        /// <summary>Менеджер переживает загрузку сцены — заново находим героиню и отдаём ей управление</summary>
        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (Instance != this || scene.handle == initializedSceneHandle) return;
            InitializeScene();
        }

        private void Start()
        {
            // Для сцены, с которой стартовала игра, sceneLoaded уже пришёл раньше Start — не инициализируем дважды
            if (initializedSceneHandle != SceneManager.GetActiveScene().handle) InitializeScene();
        }

        private void InitializeScene()
        {
            initializedSceneHandle = SceneManager.GetActiveScene().handle;
            Time.timeScale = 1f;
            if (playerController == null) playerController = FindFirstObjectByType<Player.PlayerController3D>();
            SetGameState(GameState.Playing);
        }

        public void SetGameState(GameState newState)
        {
            CurrentState = newState;
            if (newState == GameState.Playing) playerController?.SetInputEnabled(true);
            else if (newState == GameState.Paused) playerController?.SetInputEnabled(false);
            Debug.Log($"[GameManager3D] Game state changed to: {newState}");
        }

        /// <summary>Перезагрузка текущей сцены (сброс сохранения мира)</summary>
        public void ReloadActiveScene()
        {
            var scene = SceneManager.GetActiveScene();
            Time.timeScale = 1f;
            SetGameState(GameState.Loading);
#if UNITY_EDITOR
            // В редакторе сцене не нужно быть в Build Settings
            EditorSceneManager.LoadSceneInPlayMode(scene.path, new LoadSceneParameters(LoadSceneMode.Single));
#else
            SceneManager.LoadScene(scene.name);
#endif
        }

        /// <summary>Профиль баланса изменён в F8: героине — сразу</summary>
        public void ReapplyBalance()
        {
            if (playerController != null) BalanceProfile3D.Active.ApplyToPlayer(playerController);
        }

        public void PauseGame()
        {
            if (CurrentState != GameState.Playing) return;
            SetGameState(GameState.Paused);
            Time.timeScale = 0f;
        }

        public void ResumeGame()
        {
            if (CurrentState != GameState.Paused) return;
            SetGameState(GameState.Playing);
            Time.timeScale = 1f;
        }
    }
}
