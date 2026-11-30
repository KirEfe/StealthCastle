using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Вид ночи: два пресета (F1 → «Ночь: …») и постобработка, плавно смешанная с днём по DayNight3D.Nightness.
    /// Лунная — мир виден в сине-зелёных тонах, светлячок — ориентир. Тёмная — без светлячка видно только
    /// «ведьмино зрение» рядом; свет становится ресурсом (мана).
    /// Ночь читается контрастом: тёмный мир + немногие яркие источники (окна, светлячок, глаза духа) со свечением (bloom).
    /// Создаётся DayNight3D. Значения — в ассете LightingProfile3D (правятся вживую). Выбор пресета и
    /// «светлячок показывает ману» — у игрока в PlayerPrefs (настройка отладки F1).
    /// </summary>
    public class NightLook3D : MonoBehaviour
    {
        public enum Preset { Moonlit, Dark }

        private const string PresetKey = "sc.nightLook";
        private const string ManaKey = "sc.fireflyShowsMana";

        public static NightLook3D Current { get; private set; }
        public static Preset Active { get; private set; } = Preset.Moonlit;
        /// <summary>Светлячок тускнеет и мерцает при нехватке маны</summary>
        public static bool FireflyShowsMana { get; private set; } = true;
        /// <summary>Текущая ночь в профиле активной сцены</summary>
        public static LightingProfile3D.Night Night => NightOf(Profile);

        public static LightingProfile3D.Night NightOf(LightingProfile3D profile) => Active == Preset.Dark ? profile.dark : profile.moonlit;

        private static LightingProfile3D Profile => DayNight3D.Current != null ? DayNight3D.Current.Profile : LightingProfile3D.Default;

        public static string PresetName => Active == Preset.Dark ? "Тёмная" : "Лунная";

        private Volume volume;
        private Bloom bloom;
        private ColorAdjustments color;
        private Vignette vignette;
        private Tonemapping tone;
        private float lastNightness = -1f;
        private LightingProfile3D lastProfile;
        private int lastVersion = -1;

        private void Awake()
        {
            Current = this;
            Active = (Preset)Mathf.Clamp(LoadInt(PresetKey, 0), 0, 1);
            FireflyShowsMana = LoadInt(ManaKey, 1) == 1;
            BuildVolume();
        }

        private void OnDestroy()
        {
            if (Current == this) Current = null;
            if (volume != null && volume.profile != null) Destroy(volume.profile);
        }

        public static void CyclePreset()
        {
            Active = Active == Preset.Moonlit ? Preset.Dark : Preset.Moonlit;
            SaveInt(PresetKey, (int)Active);
            if (Current != null) Current.lastNightness = -1f;
            DayNight3D.Current?.RefreshLight();
        }

        public static void SetFireflyShowsMana(bool on)
        {
            FireflyShowsMana = on;
            SaveInt(ManaKey, on ? 1 : 0);
        }

        private void BuildVolume()
        {
            var go = new GameObject("NightLook_Volume");
            go.transform.SetParent(transform, false);
            volume = go.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = 10f;
            var profile = ScriptableObject.CreateInstance<VolumeProfile>();
            profile.name = "NightLook (runtime)";
            tone = profile.Add<Tonemapping>(true);
            bloom = profile.Add<Bloom>(true);
            color = profile.Add<ColorAdjustments>(true);
            vignette = profile.Add<Vignette>(true);
            volume.profile = profile;
            Apply(0f);
        }

        private void LateUpdate()
        {
            var cam = Camera.main;
            if (cam != null)
            {
                var data = cam.GetUniversalAdditionalCameraData();
                if (data != null && !data.renderPostProcessing) data.renderPostProcessing = true;
            }
            float n = DayNight3D.Current != null ? DayNight3D.Current.Nightness : 0f;
            var p = Profile;
            if (!Mathf.Approximately(n, lastNightness) || p != lastProfile || p.Version != lastVersion) Apply(n);
        }

        private void Apply(float n)
        {
            var p = Profile;
            lastNightness = n;
            lastProfile = p;
            lastVersion = p.Version;
            var d = p.day;
            var v = NightOf(p);
            tone.mode.Override(p.tonemapping);
            bloom.threshold.Override(p.bloomThreshold);
            bloom.scatter.Override(p.bloomScatter);
            bloom.intensity.Override(Mathf.Lerp(d.bloom, v.bloom, n));
            color.postExposure.Override(Mathf.Lerp(d.exposure, v.exposure, n));
            color.saturation.Override(Mathf.Lerp(d.saturation, v.saturation, n));
            color.colorFilter.Override(Color.Lerp(d.filter, v.filter, n));
            vignette.color.Override(p.vignetteColor);
            vignette.smoothness.Override(p.vignetteSmoothness);
            vignette.intensity.Override(Mathf.Lerp(d.vignette, v.vignette, n));
        }

        private static int LoadInt(string key, int fallback)
        {
            try { return PlayerPrefs.GetInt(key, fallback); } catch { return fallback; }
        }

        private static void SaveInt(string key, int value)
        {
            try { PlayerPrefs.SetInt(key, value); PlayerPrefs.Save(); } catch { }
        }
    }
}
