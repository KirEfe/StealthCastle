using UnityEngine;

namespace StealthCastle.Isometric3D.Core
{
    /// <summary>
    /// Камера: фиксированный изометрический вид за героиней (Т1); наклон, дистанция и сдвиг кадра — CameraProfile3D (Т5).
    /// 2026-11-30: общий план уровня (роглайт), ввод мышью, зум и переключение проекции удалены.
    /// </summary>
    [RequireComponent(typeof(Camera))]
    public class CameraSystem3D : MonoBehaviour
    {
        [Header("Target Settings")]
        [SerializeField] private Transform target; // Целевой объект (игрок)
        [SerializeField] private float smoothTime = 0.15f; // Время сглаживания
        [SerializeField] private Vector3 lookAtOffset = new Vector3(0f, 0.5f, 0f); // Точка взгляда относительно цели
        [Tooltip("Т4: сдвиг кадра — точка взгляда по земле вдоль оси камеры, м. Минус — к камере: героиня выше центра, " +
                 "вниз по экрану (за ней) видно больше. Плюс — наоборот. Наклон и дистанцию не меняет")]
        [SerializeField] private float frameShift = 0f;
        [Tooltip("Т5: вид из профиля камеры (Resources/CameraProfile3D). None — поля этой камеры")]
        [SerializeField] private CameraProfile3D.Place place = CameraProfile3D.Place.None;
        [Tooltip("Пусто — профиль по умолчанию. Назначить другой — сравнить варианты")]
        [SerializeField] private CameraProfile3D profileOverride;
        private float appliedPitch = float.NaN, appliedZoom = float.NaN, appliedShift = float.NaN, appliedYaw = float.NaN;

        [Header("Isometric Settings")]
        [SerializeField] private float rotationAngle = 35f; // Угол наклона изометрической камеры (0-90)
        [Tooltip("Поворот камеры вокруг вертикали, градусы (45 — классическая изометрия). При Place ≠ None — из профиля")]
        [SerializeField] private float yawAngle = 45f;
        [SerializeField] private float zoomDistance = 20f; // Дистанция до цели
        [SerializeField] private float minZoom = 5f; // Минимальный зум
        [SerializeField] private float maxZoom = 30f; // Максимальный зум

        [Header("Projection Settings")]
        [SerializeField] private bool useOrthographic = false; // Использовать ортографическую проекцию
        [SerializeField] private float orthographicSize = 10f; // Размер ортографической камеры
        [SerializeField] private float fieldOfView = 60f; // Угол обзора для перспективы

        [Header("Transparency Sorting")]
        [SerializeField] private TransparencySortMode sortMode = TransparencySortMode.CustomAxis;
        [SerializeField] private Vector3 sortAxis = new Vector3(0f, 1f, 0f); // Ось сортировки по Y

        private Camera cameraComponent;
        private Vector3 velocity;
        private float currentZoom;
        private float currentRotationX;
        private float currentRotationY;

        /// <summary>Текущая камера</summary>
        public Camera Camera => cameraComponent;

        /// <summary>Целевой объект</summary>
        public Transform Target
        {
            get => target;
            set
            {
                target = value;
                if (target != null)
                {
                    currentZoom = Mathf.Clamp(zoomDistance, minZoom, maxZoom);
                    CalculateInitialRotation();
                }
            }
        }

        // --- Вид камеры для отладки (F1 → «Камера»): текущие углы и запомненный вид сцены -------------

        /// <summary>Наклон, градусы (10 — почти сбоку, 80 — почти сверху)</summary>
        public float Pitch => currentRotationX;
        /// <summary>Поворот вокруг героини, градусы</summary>
        public float Yaw => currentRotationY;
        /// <summary>Дистанция до героини, м</summary>
        public float Zoom => currentZoom;
        public float ScenePitch => rotationAngle;
        public float SceneZoom => zoomDistance;

        public void SetPitch(float degrees) => currentRotationX = Mathf.Clamp(degrees, 10f, 80f);
        public void SetYaw(float degrees) => currentRotationY = Mathf.Repeat(degrees, 360f);

        private string ViewKey => "sc.camera." + gameObject.scene.name;

        /// <summary>
        /// Т1 (TASK_VISION_SPEED_ZOOM): камера фиксирована — наклон, поворот и дистанция всегда из сцены.
        /// Раньше F1 и колесо запоминали вид в PlayerPrefs; старые ключи удаляем, чтобы чужой кадр не держался
        /// </summary>
        private void ForgetSavedView()
        {
            try
            {
                bool any = false;
                foreach (var suffix in new[] { ".pitch", ".yaw", ".zoom" })
                {
                    if (!PlayerPrefs.HasKey(ViewKey + suffix)) continue;
                    PlayerPrefs.DeleteKey(ViewKey + suffix);
                    any = true;
                }
                if (any) PlayerPrefs.Save();
            }
            catch { }
        }

        private void Awake()
        {
            cameraComponent = GetComponent<Camera>();
            ForgetSavedView();
            SyncProfile();
            currentZoom = Mathf.Clamp(zoomDistance, minZoom, maxZoom);
            
            // Настройка проекции
            UpdateProjection();
            
            // Настройка сортировки прозрачности
            UpdateTransparencySorting();
        }

        private void Start()
        {
            // Вычисляем начальное вращение
            CalculateInitialRotation();

            // Без плавного 'подлёта' из начальной позиции
            if (target != null)
            {
                UpdateCameraRotation();
                transform.position = GetDesiredPosition();
            }
        }

        /// <summary>
        /// Вычисление начального вращения камеры
        /// </summary>
        private void CalculateInitialRotation()
        {
            // Наклон и поворот — из сцены: камера фиксирована, кадр один у всех игроков — метрики уровней держатся
            currentRotationX = Mathf.Clamp(rotationAngle, 10f, 80f);
            currentRotationY = yawAngle;
        }

        /// <summary>
        /// Настройка проекции камеры
        /// </summary>
        private void UpdateProjection()
        {
            cameraComponent.orthographic = useOrthographic;
            
            if (useOrthographic)
            {
                cameraComponent.orthographicSize = orthographicSize;
            }
            else
            {
                cameraComponent.fieldOfView = fieldOfView;
            }
        }

        /// <summary>
        /// Настройка сортировки прозрачности
        /// </summary>
        private void UpdateTransparencySorting()
        {
            cameraComponent.transparencySortMode = sortMode;
            cameraComponent.transparencySortAxis = sortAxis;
        }

        private void LateUpdate()
        {
            if (target == null) return;
            SyncProfile(); // Правки ассета профиля — сразу (в том числе в Play mode)

            // Колесо (дистанция) и средняя кнопка (наклон) кадр больше не меняют — Т1; подстройка — только кнопками F1
            
            // Вычисление позиции камеры
            UpdateCameraPosition();
            
            // Вычисление вращения камеры
            UpdateCameraRotation();
        }

        /// <summary>
        /// Обновление позиции камеры
        /// </summary>
        private void UpdateCameraPosition()
        {
            // Плавное сглаживание позиции
            transform.position = Vector3.SmoothDamp(
                transform.position,
                GetDesiredPosition(),
                ref velocity,
                smoothTime
            );
        }

        /// <summary>
        /// Позиция на орбите вокруг цели: учитывает наклон, поворот и зум
        /// </summary>
        private Vector3 GetDesiredPosition()
        {
            Quaternion rotation = Quaternion.Euler(currentRotationX, currentRotationY, 0f);
            Vector3 groundForward = Quaternion.Euler(0f, currentRotationY, 0f) * Vector3.forward;
            return target.position + lookAtOffset + groundForward * frameShift + rotation * new Vector3(0f, 0f, -currentZoom);
        }

        public float FrameShift => frameShift;

        /// <summary>
        /// Т5: взять вид из профиля камеры. Применяется, когда значение в профиле изменилось — подстройка кнопками F1
        /// держится, пока профиль не тронут
        /// </summary>
        private void SyncProfile()
        {
            var profile = profileOverride != null ? profileOverride : CameraProfile3D.Default;
            var view = profile != null ? profile.Get(place) : null;
            if (view == null) return;
            if (view.pitch != appliedPitch)
            {
                appliedPitch = rotationAngle = view.pitch;
                currentRotationX = Mathf.Clamp(view.pitch, 10f, 80f);
            }
            if (view.zoom != appliedZoom)
            {
                appliedZoom = zoomDistance = view.zoom;
                currentZoom = Mathf.Clamp(view.zoom, minZoom, maxZoom);
            }
            if (view.frameShift != appliedShift) appliedShift = frameShift = view.frameShift;
            if (view.yaw != appliedYaw) appliedYaw = currentRotationY = yawAngle = view.yaw;
        }
        public void SetFrameShift(float meters) => frameShift = meters;

        /// <summary>Сразу встать на место за целью, без подлёта (перенос героини в затемнении)</summary>
        public void SnapToTarget()
        {
            if (target == null) return;
            velocity = Vector3.zero;
            UpdateCameraRotation();
            transform.position = GetDesiredPosition();
        }

        /// <summary>
        /// Т4: сколько земли (на высоте ног героини) видно от неё до края кадра: вперёд (вверх по экрану),
        /// назад (вниз), вбок (по горизонтали через героиню). Для метрик левел-дизайна и сравнения сдвига кадра
        /// </summary>
        public Vector3 MeasureGroundView()
        {
            if (target == null || cameraComponent == null) return Vector3.zero;
            var plane = new Plane(Vector3.up, new Vector3(0f, target.position.y - 0.9f, 0f));
            Vector3 feet = target.position - new Vector3(0f, 0.9f, 0f);
            Vector3 groundForward = Quaternion.Euler(0f, currentRotationY, 0f) * Vector3.forward;
            Vector3 screenFeet = cameraComponent.WorldToViewportPoint(feet);
            float Along(Vector3 viewport)
            {
                var ray = cameraComponent.ViewportPointToRay(viewport);
                return plane.Raycast(ray, out float t) ? Vector3.Dot(ray.GetPoint(t) - feet, groundForward) : 0f;
            }
            float forward = Along(new Vector3(screenFeet.x, 1f, 0f));
            float back = -Along(new Vector3(screenFeet.x, 0f, 0f));
            var sideRay = cameraComponent.ViewportPointToRay(new Vector3(1f, screenFeet.y, 0f));
            float side = plane.Raycast(sideRay, out float ts) ? Vector3.Distance(sideRay.GetPoint(ts), feet) : 0f;
            return new Vector3(forward, back, side);
        }

        /// <summary>
        /// Обновление вращения камеры
        /// </summary>
        private void UpdateCameraRotation()
        {
            // Устанавливаем вращение камеры
            Quaternion rotation = Quaternion.Euler(
                currentRotationX, 
                currentRotationY, 
                0f
            );
            
            transform.rotation = rotation;
        }

        /// <summary>
        /// Установка целевого объекта
        /// </summary>
        public void SetTarget(Transform newTarget)
        {
            Target = newTarget;
        }

        /// <summary>
        /// Установка дистанции зума
        /// </summary>
        public void SetZoom(float zoom)
        {
            currentZoom = Mathf.Clamp(zoom, minZoom, maxZoom);
        }

        /// <summary>
        /// Сброс камеры к дефолтным настройкам
        /// </summary>
        public void ResetCamera()
        {
            currentZoom = zoomDistance;
            currentRotationX = rotationAngle;
            currentRotationY = yawAngle;
        }

        /// <summary>
        /// Установка угла наклона камеры
        /// </summary>
        public void SetRotationAngle(float angle)
        {
            rotationAngle = Mathf.Clamp(angle, 0f, 90f);
            currentRotationX = rotationAngle;
        }

        /// <summary>
        /// Получение направления взгляда камеры в мировых координатах
        /// </summary>
        public Vector3 GetCameraForwardDirection()
        {
            return cameraComponent.transform.forward;
        }

        /// <summary>
        /// Получение позиции камеры
        /// </summary>
        public Vector3 GetCameraPosition()
        {
            return cameraComponent.transform.position;
        }

        /// <summary>
        /// Проверка, виден ли объект камерой
        /// </summary>
        public bool IsObjectVisible(GameObject obj)
        {
            if (obj == null) return false;
            
            Vector3 viewportPoint = cameraComponent.WorldToViewportPoint(obj.transform.position);
            return viewportPoint.x > 0 && viewportPoint.x < 1 && 
                   viewportPoint.y > 0 && viewportPoint.y < 1 && 
                   viewportPoint.z > 0;
        }
    }
}