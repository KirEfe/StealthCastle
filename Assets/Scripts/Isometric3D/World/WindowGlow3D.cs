using System.Collections.Generic;
using UnityEngine;

namespace StealthCastle.Isometric3D.World
{
    /// <summary>
    /// Окна светятся тёплым ночью (по DayNight3D.Nightness): стекло MI_WindowGlass* с включённой эмиссией,
    /// цвет — через MaterialPropertyBlock на нужный слот материала (общий ассет не меняется).
    /// Вешается на корень, собирает окна детей в Start. Окна мерцают слегка вразнобой — живой огонь внутри.
    /// </summary>
    public class WindowGlow3D : MonoBehaviour
    {
        // Цвет, яркость и мерцание — LightingProfile3D → «Окна ночью»

        private static readonly int EmissionId = Shader.PropertyToID("_EmissionColor");

        private readonly List<(Renderer renderer, int slot, float phase)> windows = new();
        private MaterialPropertyBlock block;
        private float lastLevel = -1f;

        private void Start()
        {
            block = new MaterialPropertyBlock();
            int index = 0;
            foreach (var r in GetComponentsInChildren<Renderer>(true))
            {
                var materials = r.sharedMaterials;
                for (int i = 0; i < materials.Length; i++)
                {
                    if (materials[i] != null && materials[i].name.StartsWith("MI_WindowGlass"))
                    {
                        // URP снимает _EMISSION с материала при почти чёрной эмиссии — включаем сами
                        if (!materials[i].IsKeywordEnabled("_EMISSION")) materials[i].EnableKeyword("_EMISSION");
                        windows.Add((r, i, index++)); // Фаза = номер окна × windowPhaseStep (профиль)
                    }
                }
            }
        }

        private void Update()
        {
            var cycle = DayNight3D.Current;
            float night = cycle != null ? cycle.Nightness : 0f;
            if (night <= 0.001f && lastLevel <= 0.001f) return; // Днём не трогаем
            lastLevel = night;
            foreach (var (renderer, slot, phase) in windows)
            {
                if (renderer == null) continue;
                var look = (DayNight3D.Current != null ? DayNight3D.Current.Profile : LightingProfile3D.Default).windows;
                float ph = phase * look.windowPhaseStep;
                float wobble = 1f + look.flicker * Mathf.Sin(Time.time * look.flickerSpeedA + ph) * Mathf.Sin(Time.time * look.flickerSpeedB + ph * look.flickerPhaseB);
                renderer.GetPropertyBlock(block, slot);
                block.SetColor(EmissionId, look.color * (look.intensity * night * wobble));
                renderer.SetPropertyBlock(block, slot);
            }
        }
    }
}
