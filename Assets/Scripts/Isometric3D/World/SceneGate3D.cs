using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Переход между сценами (S3): калитка дом ↔ лес. Героиня входит в триггер — короткое затемнение,
    /// загрузка другой сцены, героиня появляется у метки targetSpawn (объект с таким именем в новой сцене).
    /// Частый переход — без перелистывания страницы (страницы — только для важных моментов, S6)
    /// </summary>
    [RequireComponent(typeof(BoxCollider))]
    public class SceneGate3D : MonoBehaviour
    {
        [SerializeField] private string targetScene;
        [SerializeField] private string targetSpawn;
        /// <summary>Сцена, куда ведёт калитка</summary>
        public string TargetScene => targetScene;

        private string openFlag;
        /// <summary>Калитка закрыта, пока не стоит этот флаг сессии (пролог, К22); пусто — открыта. Ставит Prologue3D</summary>
        public void SetOpenFlag(string flag) => openFlag = flag;
        public bool Locked => !string.IsNullOrEmpty(openFlag) && !GameSession3D.Instance.HasFlag(openFlag);

        public void Configure(string scene, string spawn)
        {
            targetScene = scene;
            targetSpawn = spawn;
            GetComponent<BoxCollider>().isTrigger = true;
        }

        private void Awake() => GetComponent<BoxCollider>().isTrigger = true;

        private void OnTriggerEnter(Collider other)
        {
            if (!other.CompareTag("Player") || string.IsNullOrEmpty(targetScene) || Locked) return;
            var world = World3D.Current;
            if (world != null && world.Busy) return;
            GameSession3D.Instance.Travel(targetScene, targetSpawn);
        }
    }
}
