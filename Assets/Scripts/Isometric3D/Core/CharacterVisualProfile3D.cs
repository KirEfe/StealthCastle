using System;
using UnityEngine;

namespace StealthCastle.Isometric3D.Core
{
    /// <summary>
    /// Что выбрано в визуальной лаборатории (V2): модель, цвет, контур, кольцо, масштаб и анимации
    /// для героини и стража. Лаборатория пишет сюда кнопкой «Сохранить»; игра начнёт брать отсюда,
    /// когда выбор будет сделан (следующей задачей). Ассет — Resources/CharacterVisualProfile3D.
    /// </summary>
    [CreateAssetMenu(fileName = "CharacterVisualProfile3D", menuName = "StealthCastle/3D Character Visual Profile")]
    public class CharacterVisualProfile3D : ScriptableObject
    {
        public const string ResourcePath = "CharacterVisualProfile3D";

        [Serializable]
        public class Look
        {
            public string model = "capsule";            // capsule / mannequin_f / mannequin_m / witch_proxy
            public Color tint = Color.white;
            [Range(0f, 2f)] public float glow;          // Подсветка (эмиссия) поверх цвета
            [Range(0.6f, 1.8f)] public float scale = 1f;
            public bool outline;
            public Color outlineColor = new Color(0.05f, 0.05f, 0.08f);
            [Range(0f, 0.12f)] public float outlineWidth = 0.03f; // В метрах мира
            public bool ring;                           // Цветное кольцо под ногами
            public Color ringColor = Color.white;
            public bool matchAnimSpeed = true;          // Скорость клипа = скорость движения / скорость клипа
            public string[] clips = new string[0];      // Клип на режим: [стоит, крадётся, шаг, бег]
            public float[] clipSpeeds = new float[0];   // Естественная скорость клипа, м/с (подбирается на глаз)
        }

        /// <summary>Опыт со светом: полумрак коридоров, факелы стражей и настенные факелы (пока без влияния на механику)</summary>
        [Serializable]
        public class Lighting
        {
            [Range(0f, 1.5f)] public float ambient = 1f;   // Множитель окружающего света сцены
            [Range(0f, 1.5f)] public float sun = 1f;       // Множитель направленного света
            public bool guardTorches;
            public Color torchColor = new Color(1f, 0.56f, 0.24f); // Живой огонь, ~1900 K
            [Range(0f, 10f)] public float torchIntensity = 3f;
            [Range(1f, 14f)] public float torchRange = 6f;
            public bool flicker = true;
            public bool wallTorches;
            [Range(0, 8)] public int wallCount = 4;
            [Range(0f, 10f)] public float wallIntensity = 3f;
            [Range(1f, 14f)] public float wallRange = 5f;
        }

        public Lighting lighting = new Lighting();

        public Look heroine = new Look { tint = new Color(0.35f, 0.45f, 1f) };
        public Look guard = new Look { tint = new Color(0.9f, 0.25f, 0.2f) };

        [Header("Speeds tried in the lab (m/s)")]
        public float sneakSpeed = 2f;
        public float walkSpeed = 5f;
        public float runSpeed = 8f;
    }
}
