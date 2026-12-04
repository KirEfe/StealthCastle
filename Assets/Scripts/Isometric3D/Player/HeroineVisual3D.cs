using UnityEngine;

namespace StealthCastle.Isometric3D.Player
{
    /// <summary>
    /// Модель героини: при старте ставит префаб модели (PlayerModel.prefab → с 2026-12-04 HeroineV2Model, одежда — HeroineOutfit3D)
    /// в контейнер модели и переводит его на слой героини (рендерер рисует её силуэт сквозь стены).
    /// 2026-11-30: бывший PlayerDisguiseVisual3D — файл переименован с тем же GUID (.meta), поэтому компонент
    /// в сценах Home и Z1_v2test сохранился вместе со ссылками defaultPlayerModel и modelContainer.
    /// Маскировочная часть (модель предмета, дрожь, «хлоп») удалена вместе с маскировкой в предмет (Р13).
    /// </summary>
    [RequireComponent(typeof(PlayerController3D))]
    public class HeroineVisual3D : MonoBehaviour
    {
        [Header("Player Model")]
        [Tooltip("Префаб модели героини (с аниматором и CharacterAnimDriver3D)")]
        [SerializeField] private GameObject defaultPlayerModel;
        [Tooltip("Контейнер модели (поворачивается PlayerController3D); пусто — создаётся дочерний ModelContainer")]
        [SerializeField] private Transform modelContainer;

        private GameObject currentPlayerModel;

        /// <summary>Экземпляр модели героини в сцене</summary>
        public GameObject CurrentModel => currentPlayerModel;

        private void Awake()
        {
            if (modelContainer == null)
            {
                modelContainer = new GameObject("ModelContainer").transform;
                modelContainer.SetParent(transform, false);
            }
            SetModel(defaultPlayerModel);
        }

        private void OnDestroy() => ClearModel();

        /// <summary>Поставить другую модель героини (null — убрать)</summary>
        public void SetModel(GameObject model)
        {
            ClearModel();
            defaultPlayerModel = model;
            if (model == null) return;
            currentPlayerModel = Instantiate(model, modelContainer);
            currentPlayerModel.transform.localPosition = Vector3.zero;
            currentPlayerModel.transform.localRotation = Quaternion.identity;
            currentPlayerModel.transform.localScale = Vector3.one;
            SetLayerRecursively(currentPlayerModel, gameObject.layer);
        }

        /// <summary>Показать или спрятать модель (затемнения, катсцены)</summary>
        public void SetVisible(bool visible)
        {
            if (currentPlayerModel != null) currentPlayerModel.SetActive(visible);
        }

        private void ClearModel()
        {
            if (currentPlayerModel == null) return;
            Destroy(currentPlayerModel);
            currentPlayerModel = null;
        }

        /// <summary>Модель — на слое героини: рендерер рисует её отдельным проходом и силуэтом сквозь стены</summary>
        private static void SetLayerRecursively(GameObject go, int layer)
        {
            go.layer = layer;
            foreach (Transform child in go.transform) SetLayerRecursively(child.gameObject, layer);
        }
    }
}
