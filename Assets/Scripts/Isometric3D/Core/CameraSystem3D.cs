using UnityEngine;
using UnityEngine.InputSystem;

namespace StealthCastle.Isometric3D.Core
{
    /// <summary>
    /// Система камеры для 3D изометрической игры.
    /// Поддерживает классический изометрический вид и дополнительные функции.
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
        private float appliedPitch = float.NaN, appliedZoom = float.NaN, appliedShift = float.NaN;

        [Header("Isometric Settings")]
        [SerializeField] private float rotationAngle = 35f; // Угол наклона изометрической камеры (0-90)
        [SerializeField] private float zoomDistance = 20f; // Дистанция до цели
        [SerializeField] private float minZoom = 5f; // Минимальный зум
        [SerializeField] private float maxZoom = 30f; // Максимальный зум
        [SerializeField] private float zoomSpeed = 5f; // Скорость зума
        [SerializeField] private float rotationSpeed = 2f; // Скорость вращения
        [Tooltip("Поворот вокруг героини средней кнопкой мыши. Выключен: стороны света постоянны — карту мира легче запомнить")]
        [SerializeField] private bool allowYawRotation = false;

        [Header("Projection Settings")]
        [SerializeField] private bool useOrthographic = false; // Использовать ортографическую проекцию
        [SerializeField] private float orthographicSize = 10f; // Размер ортографической камеры
        [SerializeField] private float fieldOfView = 60f; // Угол обзора для перспективы

        [Header("Transparency Sorting")]
        [SerializeField] private TransparencySortMode sortMode = TransparencySortMode.CustomAxis;
        [SerializeField] private Vector3 sortAxis = new Vector3(0f, 1f, 0f); // Ось сортировки по Y

        [Header("Level Overview")]
        [SerializeField] private float overviewTransitionTime = 1.2f; // Отъезд к общему плану и возврат, с
        [SerializeField] private float overviewPadding = 1.05f; // Запас по краям общего плана

        private Camera cameraComponent;
        private Vector3 velocity;
        private float currentZoom;
        private float currentRotationX;
        private float currentRotationY;

        // Общий план уровня: 0 — камера у игрока, 1 — весь уровень в кадре
        private bool overviewActive;
        private float overviewBlend;
        private Vector3 overviewCenter;
        private float overviewDistance;

        /// <summary>Текущая камера</summary>
        public Camera Camera => cameraComponent;

        /// <summary>Длительность перехода к общему плану и обратно, с</summary>
        public float OverviewTransitionTime => overviewTransitionTime;

        /// <summary>Общий план показан или камера ещё не вернулась к игроку</summary>
        public bool IsOverview => overviewActive || overviewBlend > 0.5f;

        /// <summary>
        /// Показать уровень целиком: тот же изометрический угол, камера отъезжает так, чтобы границы влезли в кадр
        /// </summary>
        public void ShowOverview(Bounds levelBounds)
        {
            overviewCenter = levelBounds.center;
            overviewDistance = FitDistance(levelBounds);
            overviewActive = true;
        }

        /// <summary>Вернуть камеру к игроку (плавно, за OverviewTransitionTime)</summary>
        public void HideOverview()
        {
            overviewActive = false;
        }

        /// <summary>
        /// Дистанция, на которой сфера вокруг границ уровня целиком влезает в кадр по обеим осям
        /// </summary>
        private float FitDistance(Bounds bounds)
        {
            float radius = bounds.extents.magnitude * overviewPadding;
            float verticalHalf = cameraComponent.fieldOfView * 0.5f * Mathf.Deg2Rad;
            float horizontalHalf = Mathf.Atan(Mathf.Tan(verticalHalf) * cameraComponent.aspect);
            return radius / Mathf.Sin(Mathf.Min(verticalHalf, horizontalHalf));
        }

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
            currentRotationY = 45f; // 45 — классический изометрический угол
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
        /// Бывший ввод мышью (колесо, средняя кнопка). Не вызывается: камера фиксирована (Т1). Оставлен для отладки
        /// </summary>
        private void HandleInputDebug()
        {
            // Проект использует только Input System — legacy Input бросает исключение
            var mouse = Mouse.current;
            if (mouse == null) return;

            // Вращение камеры (опционально)
            if (mouse.middleButton.isPressed) // Средняя кнопка мыши
            {
                // 0.1 — чувствительность, как у legacy "Mouse X/Y"
                Vector2 mouseDelta = mouse.delta.ReadValue() * 0.1f;

                if (allowYawRotation) currentRotationY += mouseDelta.x * rotationSpeed;
                currentRotationX -= mouseDelta.y * rotationSpeed;
                
                // Ограничиваем углы вращения
                currentRotationX = Mathf.Clamp(currentRotationX, 10f, 80f);
            }
        }

        /// <summary>
        /// Обновление позиции камеры
        /// </summary>
        private void UpdateCameraPosition()
        {
            // Переход к общему плану — по реальному времени, чтобы не зависеть от паузы
            float targetBlend = overviewActive ? 1f : 0f;
            overviewBlend = Mathf.MoveTowards(overviewBlend, targetBlend, Time.unscaledDeltaTime / Mathf.Max(0.01f, overviewTransitionTime));

            if (overviewBlend > 0f)
            {
                // Плавный разгон и торможение; на blend = 0 позиция совпадает с обычной — стык без рывка
                float eased = Mathf.SmoothStep(0f, 1f, overviewBlend);
                Quaternion rotation = Quaternion.Euler(currentRotationX, currentRotationY, 0f);
                Vector3 overviewPosition = overviewCenter + rotation * new Vector3(0f, 0f, -overviewDistance);
                transform.position = Vector3.Lerp(GetDesiredPosition(), overviewPosition, eased);
                velocity = Vector3.zero;
                return;
            }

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
        }
        public void SetFrameShift(float meters) => frameShift = meters;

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
        /// Увеличение зума
        /// </summary>
        public void ZoomIn()
        {
            currentZoom = Mathf.Max(currentZoom - zoomSpeed * Time.deltaTime, minZoom);
        }

        /// <summary>
        /// Уменьшение зума
        /// </summary>
        public void ZoomOut()
        {
            currentZoom = Mathf.Min(currentZoom + zoomSpeed * Time.deltaTime, maxZoom);
        }

        /// <summary>
        /// Сброс камеры к дефолтным настройкам
        /// </summary>
        public void ResetCamera()
        {
            currentZoom = zoomDistance;
            currentRotationX = rotationAngle;
            currentRotationY = 45f;
        }

        /// <summary>
        /// Переключение между ортографической и перспективной проекцией
        /// </summary>
        public void ToggleProjection()
        {
            useOrthographic = !useOrthographic;
            UpdateProjection();
        }

        /// <summary>
        /// Установка ортографической проекции
        /// </summary>
        public void SetOrthographic(bool orthographic)
        {
            useOrthographic = orthographic;
            UpdateProjection();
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