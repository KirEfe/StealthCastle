using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Хранитель леса (К4, К7, ЛД10): следит за флагом «пришёл в себя». Переключает дочерние состояния (груда → поднялся),
    /// один раз ослабляет туман во всём лесу (GameSession3D.SaveKeeper) и включает приют без тумана.
    /// Разговор — отдельно (Talkable3D на том же объекте). Вешает SliceProfile3D.Bind
    /// </summary>
    public class Keeper3D : MonoBehaviour
    {
        private SliceProfile3D.Keeper data;
        private FogClearing3D refuge;
        private GameObject heap, risen;

        public void Init(SliceProfile3D.Keeper keeper, Transform refugeAt)
        {
            data = keeper;
            heap = Child(keeper.heapChild) ?? Place(keeper.heapPrefab, keeper.heapChild, keeper.heapScale, keeper.heapOffset, keeper.heapEuler);
            risen = Child(keeper.risenChild) ?? Place(keeper.risenPrefab, keeper.risenChild, keeper.risenScale, keeper.risenOffset, keeper.risenEuler);
            if (refuge == null)
            {
                // Логический круг тумана, не визуал: FogClearing3D только считает силу тумана
                var go = new GameObject("Приют Хранителя");
                go.transform.SetParent(refugeAt, false);
                refuge = go.AddComponent<FogClearing3D>();
            }
            refuge.factor = keeper.refugeFactor;
            refuge.radius = keeper.refugeRadius;
            refuge.edge = keeper.refugeEdge;
            Apply();
        }

        /// <summary>Поставить вид состояния из префаба внутрь метки; логику префаба (MonoBehaviour) убрать — остаются модель и Animator</summary>
        private GameObject Place(GameObject prefab, string childName, float scale, Vector3 offset, Vector3 euler)
        {
            if (prefab == null) return null;
            var go = Instantiate(prefab, transform);
            go.name = childName;
            go.transform.localPosition = offset;
            go.transform.localRotation = Quaternion.Euler(euler);
            go.transform.localScale = prefab.transform.localScale * scale;
            foreach (var mb in go.GetComponentsInChildren<MonoBehaviour>(true)) Destroy(mb);
            foreach (var c in go.GetComponentsInChildren<Collider>(true)) c.enabled = false;
            return go;
        }

        private GameObject Child(string childName)
        {
            if (string.IsNullOrEmpty(childName)) return null;
            var t = transform.Find(childName);
            return t != null ? t.gameObject : null;
        }

        private void OnEnable()
        {
            var s = GameSession3D.Instance;
            if (s != null) s.ProgressChanged += Apply;
        }

        private void OnDisable()
        {
            var s = GameSession3D.Existing;
            if (s != null) s.ProgressChanged -= Apply;
        }

        private void Apply()
        {
            if (data == null) return;
            var s = GameSession3D.Instance;
            bool saved = s.HasFlag(data.savedFlag);
            if (heap != null) heap.SetActive(!saved);
            if (risen != null) risen.SetActive(saved);
            if (refuge != null) refuge.gameObject.SetActive(saved);
            if (saved && !s.HasFlag(data.countedFlag))
            {
                s.SetFlag(data.countedFlag); // Сначала флаг: SaveKeeper → ProgressChanged → Apply не должен посчитать дважды
                s.SaveKeeper();
                Core.Telemetry3D.Event("keeper_awake").Str("who", name).At(transform.position).Send();
            }
        }
    }
}
