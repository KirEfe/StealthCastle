using System;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Свет и часы суток в сцене (W2). Само время живёт в GameSession3D (S1) — оно идёт и дома, и в лесу;
    /// этот компонент показывает его: плавная смена света и надпись часов в HUD.
    /// Значения дня и ночи — в ассете LightingProfile3D (правится в инспекторе, в том числе в Play mode).
    /// API (IsNight, Day, SetNight, OnPhaseChanged…) оставлен прежним и пересылает в сессию
    /// </summary>
    public class DayNight3D : MonoBehaviour
    {
        public enum Source { Timer, Debug, Sleep, Caught }

        [SerializeField] private Light sun;
        [Tooltip("Пусто — профиль по умолчанию (Resources/LightingProfile3D). Назначить другой — сравнить варианты")]
        [SerializeField] private LightingProfile3D profileOverride;

        /// <summary>Профиль света этой сцены</summary>
        public LightingProfile3D Profile => profileOverride != null ? profileOverride : LightingProfile3D.Default;

        public static DayNight3D Current { get; private set; }

        /// <summary>true — наступила ночь, false — день (событие сессии)</summary>
        public static event Action<bool> OnPhaseChanged
        {
            add { var s = GameSession3D.Instance; if (s != null) s.PhaseChanged += value; }
            remove { var s = GameSession3D.Existing; if (s != null) s.PhaseChanged -= value; }
        }

        private static GameSession3D S => GameSession3D.Instance;
        public bool IsNight => S.IsNight;
        public int Day => S.Day;
        public float Elapsed => S.Elapsed;
        public float PhaseLength => S.PhaseLength;
        public float Remaining => S.Remaining;
        public float ClockSpeed => S.ClockSpeed;
        /// <summary>0 — полный день, 1 — полная ночь (свет меняется плавно)</summary>
        public float Nightness { get; private set; }

        // Настройки рендера сцены до нас — вернуть при выходе из сцены
        private Color sceneAmbient;
        private bool sceneFog;
        private Color sceneFogColor;
        private float sceneFogDensity;
        private Color dayBackground;
        private LightingProfile3D appliedProfile;
        private int appliedVersion = -1;
        private Camera cam;
        private UI.HUDController hud;
        private string lastClock;

        private void Awake()
        {
            Current = this;
            if (GetComponent<NightLook3D>() == null) gameObject.AddComponent<NightLook3D>(); // Пресет ночи и постобработка
            if (sun == null) sun = RenderSettings.sun;
            sceneAmbient = RenderSettings.ambientLight;
            sceneFog = RenderSettings.fog;
            sceneFogColor = RenderSettings.fogColor;
            sceneFogDensity = RenderSettings.fogDensity;
        }

        private void Start()
        {
            cam = Camera.main;
            if (cam != null) dayBackground = cam.backgroundColor;
            hud = FindFirstObjectByType<UI.HUDController>();
            // Панель «Уровень» забега становится часами: шире, чтобы влезли «смеркается» и ускорение
            if (hud != null && hud.LevelText != null && hud.LevelText.transform.parent is RectTransform panel)
            {
                panel.sizeDelta = new Vector2(440f, panel.sizeDelta.y);
            }
            // Вошли в сцену — свет сразу по текущей фазе; свет героини ночью — Firefly3D
            SnapLight();
        }

        private void OnDestroy()
        {
            if (Current == this) Current = null;
            // Сцена уходит — вернуть общие настройки рендера, чтобы другие сцены не стали ночными
            RenderSettings.ambientLight = sceneAmbient;
            RenderSettings.fog = sceneFog;
            RenderSettings.fogColor = sceneFogColor;
            RenderSettings.fogDensity = sceneFogDensity;
        }

        private void Update()
        {
            float transition = Mathf.Max(0.1f, Core.BalanceProfile3D.Active.duskTransition);
            float target = IsNight ? 1f : 0f;
            var profile = Profile;
            if (!Mathf.Approximately(Nightness, target))
            {
                Nightness = Mathf.MoveTowards(Nightness, target, Time.deltaTime / transition);
                ApplyLight();
            }
            else if (profile != appliedProfile || profile.Version != appliedVersion)
            {
                ApplyLight(); // Правка профиля в инспекторе — сразу
            }
            UpdateClock();
        }

        /// <summary>Переключить фазу сейчас (отладка, сон). Новая фаза начинается с начала</summary>
        public void SetNight(bool night, Source source) => S.SetNight(night, source);
        public void Toggle(Source source) => S.SetNight(!S.IsNight, source);
        /// <summary>Следующее утро (поимка): ночью — рассвет, днём — остаток дня и ночь пропускаются</summary>
        public void SetMorning(Source source) => S.SetMorning(source);
        public float CycleClockSpeed() => S.CycleClockSpeed();

        /// <summary>Свет сразу по фазе, без плавной смены (вход в сцену, затемнение сна и поимки)</summary>
        public void SnapLight()
        {
            Nightness = IsNight ? 1f : 0f;
            ApplyLight();
        }

        /// <summary>Пересчитать свет сейчас (сменили пресет ночи)</summary>
        public void RefreshLight() => ApplyLight();

        private void ApplyLight()
        {
            float n = Nightness;
            var profile = Profile;
            appliedProfile = profile;
            appliedVersion = profile.Version;
            var day = profile.day;
            var night = NightLook3D.NightOf(profile); // Лунная или Тёмная — выбор в F1
            if (sun != null)
            {
                sun.intensity = Mathf.Lerp(day.sunIntensity, day.sunIntensity * night.moon, n);
                sun.color = Color.Lerp(day.sunColor, night.moonColor, n);
            }
            RenderSettings.ambientLight = Color.Lerp(day.ambient, night.ambient, n);
            RenderSettings.fog = day.fog || n > 0.01f;
            RenderSettings.fogMode = FogMode.Exponential;
            RenderSettings.fogColor = Color.Lerp(day.fogColor, night.fog, n);
            RenderSettings.fogDensity = Mathf.Lerp(day.fog ? day.fogDensity : 0f, night.fogDensity, n);
            if (cam != null) cam.backgroundColor = Color.Lerp(dayBackground, night.fog, n);
        }

        private void UpdateClock()
        {
            if (hud == null || hud.LevelText == null) return;
            int seconds = Mathf.CeilToInt(Remaining);
            string phase = IsNight ? "Ночь" : "День";
            string text = $"{phase} {Day}  ·  {seconds / 60}:{seconds % 60:00}";
            if (Remaining <= Core.BalanceProfile3D.Active.duskWarning) text += IsNight ? "  ·  светает" : "  ·  смеркается";
            if (ClockSpeed > 1f) text += $"  ·  ×{ClockSpeed:0}";
            if (text == lastClock) return;
            lastClock = text;
            hud.LevelText.text = text;
        }
    }
}
