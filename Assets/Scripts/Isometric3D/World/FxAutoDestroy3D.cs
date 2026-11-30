using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>Разовый эффект (вспышка, клуб дыма) удаляет себя через lifetime секунд — настраивается в префабе</summary>
    public class FxAutoDestroy3D : MonoBehaviour
    {
        [Tooltip("Через сколько секунд удалить эффект (дольше самой долгой частицы)")]
        [Min(0.05f)] public float lifetime = 1.5f;

        private void Start() => Destroy(gameObject, lifetime);
    }
}
