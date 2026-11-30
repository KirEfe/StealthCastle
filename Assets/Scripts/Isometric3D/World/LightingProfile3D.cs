using System;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Все настройки света и постобработки дня и ночи — в одном ассете, правятся в инспекторе, в том числе в Play mode
    /// (применяются сразу и остаются после остановки — это ассет, не объект сцены).
    /// Активный профиль: Resources/LightingProfile3D (Assets/Prefabs/Isometric3D/Resources/LightingProfile3D.asset);
    /// для сравнения можно назначить другой профиль в поле DayNight3D «Profile Override» (на корне World / Home).
    /// Читают: DayNight3D (солнце/луна, ambient, туман), NightLook3D (постобработка), Firefly3D (светлячок и «ведьмино зрение»),
    /// WindowGlow3D (окна ночью).
    /// Какая ночь сейчас (Лунная / Тёмная) — F1, выбор хранится у игрока (PlayerPrefs).
    /// </summary>
    [CreateAssetMenu(menuName = "StealthCastle/Lighting Profile", fileName = "LightingProfile3D")]
    public class LightingProfile3D : ScriptableObject
    {
        [Serializable]
        public class Day
        {
            [Header("Солнце")]
            [Min(0f)] public float sunIntensity = 1f;
            public Color sunColor = new Color(1f, 0.96f, 0.88f);
            [Header("Фон и туман")]
            [ColorUsage(false, true)] public Color ambient = new Color(0.45f, 0.48f, 0.52f);
            public bool fog;
            public Color fogColor = new Color(0.6f, 0.68f, 0.72f);
            [Range(0f, 0.1f)] public float fogDensity = 0.005f;
            [Header("Постобработка")]
            [Range(-3f, 3f)] public float exposure;
            [Range(-100f, 100f)] public float saturation;
            public Color filter = Color.white;
            [Range(0f, 1f)] public float vignette = 0.12f;
            [Range(0f, 5f)] public float bloom = 0.35f;
        }

        [Serializable]
        public class Night
        {
            [Header("Луна")]
            [Tooltip("Яркость луны — доля дневной яркости солнца")]
            [Range(0f, 1f)] public float moon = 0.22f;
            public Color moonColor = new Color(0.55f, 0.65f, 1f);
            [Header("Фон и туман")]
            [ColorUsage(false, true)] public Color ambient = new Color(0.09f, 0.12f, 0.18f);
            public Color fog = new Color(0.04f, 0.07f, 0.1f);
            [Range(0f, 0.1f)] public float fogDensity = 0.015f;
            [Header("Постобработка")]
            [Range(-3f, 3f)] public float exposure = -0.25f;
            [Range(-100f, 100f)] public float saturation = -22f;
            public Color filter = new Color(0.8f, 0.93f, 1f);
            [Range(0f, 1f)] public float vignette = 0.3f;
            [Range(0f, 5f)] public float bloom = 1.3f;
            [Header("Героиня")]
            [Tooltip("«Ведьмино зрение» — слабый свет вокруг героини ночью (Firefly3D)")]
            [Range(0f, 5f)] public float sightIntensity = 0.7f;
        }

        [Serializable]
        public class Firefly
        {
            // Вид (цвет, свет и его тени, ядро и ореол, частицы, «ведьмино зрение») — префаб FX_Firefly
            // (Assets/Prefabs/Isometric3D/FX). Здесь — только поведение
            [Header("Ореол дышит")]
            [Range(0f, 0.5f)] public float haloPulse = 0.06f;
            [Tooltip("Частота дыхания ореола, рад/с")] [Min(0f)] public float haloPulseSpeed = 5f;
            [Tooltip("Ядро не меньше этой доли размера при угасании")] [Range(0f, 1f)] public float minCoreScale = 0.3f;
            [Tooltip("Ореол не меньше этой доли размера при тусклом свете")] [Range(0f, 1f)] public float minHaloScale = 0.4f;
            [Header("Мерцание")]
            [Range(0f, 1f)] public float flicker = 0.08f;
            [Min(0f)] public float flickerSpeed = 7f;
            [Header("Полёт вокруг героини")]
            [Min(0f)] public float orbitRadius = 0.7f;
            public float orbitHeight = 1.6f;
            [Min(0f)] public float orbitSpeed = 1.3f;
            [Min(0.01f)] public float followSmoothing = 0.25f;
            [Tooltip("Появляется над героиней на такой высоте, м")] public float spawnHeight = 2f;
            [Tooltip("Покачивание вверх-вниз рядом с героиней, м")] [Min(0f)] public float bobHeight = 0.15f;
            [Tooltip("Частота покачивания рядом с героиней, рад/с")] [Min(0f)] public float bobSpeed = 2.1f;
            [Tooltip("Покачивание, пока ведёт домой (G), м")] [Min(0f)] public float guideBobHeight = 0.2f;
            [Tooltip("Частота покачивания, пока ведёт домой, рад/с")] [Min(0f)] public float guideBobSpeed = 3f;
            [Header("Включение и угасание")]
            [Min(0.1f)] public float fadeSpeed = 4f;
            [Min(0)] public int burstOn = 18;
            [Min(0)] public int burstOff = 30;
            [Header("Показ маны (галка в F1)")]
            [Range(0f, 1f)] public float lowManaFraction = 0.3f;
            [Range(0f, 1f)] public float lowManaBrightness = 0.45f;
            [Range(0f, 1f)] public float lowManaFlicker = 0.45f;
            [Range(0f, 1f)] public float lowManaDropouts = 0.35f;
            [Tooltip("Яркость в провале (доля)")] [Range(0f, 1f)] public float lowManaDropoutDepth = 0.35f;
            [Tooltip("Частота провалов")] [Min(0f)] public float lowManaDropoutSpeed = 3f;
        }

        [Serializable]
        public class Windows
        {
            [Tooltip("Окна домов ночью (стекло MI_WindowGlass)")]
            public Color color = new Color(1f, 0.62f, 0.28f);
            [Min(0f)] public float intensity = 2.2f;
            [Range(0f, 1f)] public float flicker = 0.12f;
            [Tooltip("Частоты двух волн мерцания, рад/с")] public float flickerSpeedA = 3.1f, flickerSpeedB = 1.3f;
            [Tooltip("Сдвиг фазы второй волны (доля фазы окна)")] public float flickerPhaseB = 0.7f;
            [Tooltip("Сдвиг фазы между соседними окнами — чтобы не мигали хором")] public float windowPhaseStep = 1.7f;
        }

        [Header("День")]
        public Day day = new Day();

        [Header("Ночь «Лунная» — мир виден, светлячок — ориентир")]
        public Night moonlit = new Night();

        [Header("Ночь «Тёмная» — без светлячка видно только рядом")]
        public Night dark = new Night
        {
            moon = 0.025f, ambient = new Color(0.012f, 0.017f, 0.03f), fog = new Color(0.008f, 0.012f, 0.022f), fogDensity = 0.035f,
            exposure = -0.9f, saturation = -40f, filter = new Color(0.78f, 0.9f, 1f), vignette = 0.45f, bloom = 1.7f,
            sightIntensity = 1.1f,
        };

        [Header("Светлячок героини")]
        public Firefly firefly = new Firefly();

        [Header("Окна ночью")]
        public Windows windows = new Windows();

        [Header("Постобработка — общее")]
        public TonemappingMode tonemapping = TonemappingMode.Neutral;
        [Tooltip("Свечение получают только точки ярче порога: окна, светлячок, глаза духа")]
        [Range(0f, 3f)] public float bloomThreshold = 0.95f;
        [Range(0f, 1f)] public float bloomScatter = 0.65f;
        public Color vignetteColor = new Color(0.01f, 0.02f, 0.04f);
        [Range(0.01f, 1f)] public float vignetteSmoothness = 0.45f;

        /// <summary>Растёт при каждой правке в инспекторе — свет пересчитывается сразу</summary>
        public int Version { get; private set; }

        private void OnValidate() => Version++;

        private static LightingProfile3D active;

        /// <summary>Профиль по умолчанию (Resources); нет ассета — значения по умолчанию в памяти</summary>
        public static LightingProfile3D Default
        {
            get
            {
                if (active == null) active = Resources.Load<LightingProfile3D>("LightingProfile3D");
                if (active == null)
                {
                    active = CreateInstance<LightingProfile3D>();
                    active.name = "LightingProfile3D (default, no asset)";
                }
                return active;
            }
        }

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.SubsystemRegistration)]
        private static void ResetStatic() => active = null;
    }
}
