// «Окно» в том, что закрывает героиню (WallCutaway3D). Как в BG3: режется, только если героиню реально
// закрывает этот объект (лучи от камеры к точкам на теле — в C#), и только окно по форме её тела.
// Режутся рендереры с битом SC_OCCLUDER_LAYER (стены WallBlock3D, деревья, дома) и только с _SC_CutAmount > 0 —
// его ставит MaterialPropertyBlock объекту, который мешает сейчас. Остальные объекты на этом шейдере
// (бочки, ящики с теми же материалами) ведут себя как обычный URP Lit.
// Углы стен и домов не режутся (_SC_Corner*): там героиню показывает силуэт (проход PlayerOccluded).
// Деревья (_SC_Fade.x = 1) не режутся окном, а растворяются целиком до минимальной видимости.
// Край — точечным растворением (4×4 Bayer): объект остаётся непрозрачным, без сортировки и с тенями.
#ifndef SC_OCCLUDER_CUT_INCLUDED
#define SC_OCCLUDER_CUT_INCLUDED

#define SC_OCCLUDER_LAYER 128u // = WallCutaway3D.OccluderRenderingLayer

// Глобальные (WallCutaway3D)
float4 _SC_CutOrigin; // xyz — грудь героини, w — высота цоколя (мир): ниже не режем
float4 _SC_CutAxis;   // xyz — ось камера → грудь (норм.), w — полуширина окна, м
float4 _SC_CutParams; // x — мягкий край окна, м; y — общая сила 0..1; z — резать всё выше цоколя 0..1; w — расстояние камера → грудь
float4 _SC_CutExtra;  // x — 1 ортографическая камера; y — запас «перед героиней», м; zw — взгляд камеры по полу (XZ, норм.)
float4 _SC_CutShape;  // x — от груди до ног, м; y — от груди до макушки, м; z — радиус нетронутого угла, м; w — мягкость угла, м

// На объект (MaterialPropertyBlock; глобально — 0 и «углы далеко»)
float _SC_CutAmount;  // 0..1 — насколько этот объект сейчас открыт
float4 _SC_Corner01;  // XZ двух углов объекта
float4 _SC_Corner23;  // XZ ещё двух
float4 _SC_Fade;      // Крона (деревья): x — 1 растворять целиком вместо окна; y — до этой высоты (мир) ствол цел;
                      // z — переход ствол → крона, м; w — насколько раствориться (1 − мин. видимость)

bool SC_IsOccluder()
{
    return (GetMeshRenderingLayer() & SC_OCCLUDER_LAYER) != 0u;
}

// Мировая позиция пикселя: обратная проекция той же матрицей, что нарисовала геометрию
float3 SC_PixelWorldPosition(float4 positionCS)
{
    float2 ndc = positionCS.xy / _ScaledScreenParams.xy * 2.0 - 1.0;
    #if UNITY_UV_STARTS_AT_TOP
        ndc.y = -ndc.y;
    #endif
    float4 h = mul(UNITY_MATRIX_I_VP, float4(ndc, positionCS.z, 1.0));
    return h.xyz / h.w;
}

// Окно по форме тела: расстояние (на плоскости героини, поперёк взгляда) до отрезка «ноги — макушка»
float SC_BodyWindow(float3 positionWS)
{
    float3 dir = _SC_CutAxis.xyz;
    float3 v = positionWS - _SC_CutOrigin.xyz;
    float t = dot(v, dir); // < 0 — ближе к камере, чем героиня
    float3 w = v - t * dir;
    // Перспектива: точку ближе к камере переносим на глубину героини — окно одного размера на экране
    float scale = _SC_CutExtra.x > 0.5 ? 1.0 : max((_SC_CutParams.w + t) / max(_SC_CutParams.w, 0.01), 0.05);
    w /= scale;
    float3 up = float3(0, 1, 0) - dir.y * dir; // Вертикаль героини на этой плоскости
    float upLength = max(length(up), 0.05);
    up /= upLength;
    float along = clamp(dot(w, up), -_SC_CutShape.x * upLength, _SC_CutShape.y * upLength);
    float d = length(w - along * up);
    return 1.0 - smoothstep(_SC_CutAxis.w - _SC_CutParams.x, _SC_CutAxis.w, d);
}

// 1 — у угла объекта (не резать), 0 — далеко от углов
float SC_CornerKeep(float3 positionWS)
{
    float2 p = positionWS.xz;
    float d = min(min(distance(p, _SC_Corner01.xy), distance(p, _SC_Corner01.zw)),
                  min(distance(p, _SC_Corner23.xy), distance(p, _SC_Corner23.zw)));
    return 1.0 - smoothstep(_SC_CutShape.z, _SC_CutShape.z + _SC_CutShape.w, d);
}

// 0 — точку оставить, 1 — убрать
float SC_CutMask(float3 positionWS)
{
    // «Перед героиней» — по полу, а не по наклонной оси: иначе низ стены у самых ног считался бы позади
    float ahead = -dot(positionWS.xz - _SC_CutOrigin.xz, _SC_CutExtra.zw);
    float inFront = saturate((ahead - _SC_CutExtra.y) / 0.3);
    float cut = _SC_Fade.x > 0.5
        // Крона — целиком и равномерно (точечно), низ ствола цел: у большой кроны окно оставляло осколки ветвей
        ? _SC_Fade.w * saturate((positionWS.y - _SC_Fade.y) / max(_SC_Fade.z, 0.01)) * _SC_CutAmount * _SC_CutParams.y
        : SC_BodyWindow(positionWS) * inFront * (1.0 - SC_CornerKeep(positionWS)) * _SC_CutAmount * _SC_CutParams.y;
    float mask = max(cut, _SC_CutParams.z);
    float above = saturate((positionWS.y - _SC_CutOrigin.w) / 0.04);
    return mask * above;
}

float SC_Bayer4(float2 pixel)
{
    static const float bayer[16] = { 0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5 };
    uint2 p = uint2(pixel) & 3u;
    return (bayer[p.y * 4u + p.x] + 0.5) / 16.0;
}

// Изнанка как лицо (листва, трава): ключ материала _SC_TWO_SIDED; заодно ставить _Cull = 0 — тени с обеих сторон
bool SC_TwoSided()
{
    #if defined(_SC_TWO_SIDED)
        return true;
    #else
        return false;
    #endif
}

// Срез и грани. Проходы идут с Cull Off: обычный объект отбрасывает изнанку сам (как Cull Back),
// у стены изнанка видна только в разрезе — её красим затенённым цветом материала (SC_InteriorColor)
void SC_ApplyCut(float4 positionCS, bool frontFace)
{
    bool occluder = SC_IsOccluder();
    if (!frontFace && !occluder && !SC_TwoSided()) clip(-1.0);
    if (occluder && (_SC_CutAmount * _SC_CutParams.y > 0.001 || _SC_CutParams.z > 0.001))
    {
        float mask = SC_CutMask(SC_PixelWorldPosition(positionCS));
        clip(1.0 - mask - SC_Bayer4(positionCS.xy));
    }
}

// Изнанку красим «цветом среза», только когда объект сейчас режется окном (или общий план) — тогда её видно в разрезе.
// Иначе изнанка видна лишь в складках сетки (модели Hunyuan3D после упрощения: мелкий треугольник загнут от камеры) —
// там освещаем как лицо: нормаль вершины смотрит наружу. Раньше складки горели плоскими светлыми треугольниками
bool SC_ShowInterior()
{
    return _SC_Fade.x < 0.5 && (_SC_CutAmount * _SC_CutParams.y > 0.001 || _SC_CutParams.z > 0.001);
}

half3 SC_InteriorColor()
{
    return _BaseColor.rgb * 0.45;
}

// --- Обёртки проходов URP Lit --------------------------------------------------------------

#if defined(SC_PASS_FORWARD)
void OccluderForwardFragment(
    Varyings input
    , bool frontFace : SV_IsFrontFace
    , out half4 outColor : SV_Target0
#ifdef _WRITE_RENDERING_LAYERS
    , out uint outRenderingLayers : SV_Target1
#endif
)
{
    SC_ApplyCut(input.positionCS, frontFace);
    if (!frontFace && SC_TwoSided())
    {
        input.normalWS = -input.normalWS; // Изнанка листа освещается как лицо
    }
    else if (!frontFace && SC_ShowInterior())
    {
        outColor = half4(SC_InteriorColor(), 1.0);
        #ifdef _WRITE_RENDERING_LAYERS
            outRenderingLayers = EncodeMeshRenderingLayer();
        #endif
        return;
    }
    LitPassFragment(input, outColor
#ifdef _WRITE_RENDERING_LAYERS
        , outRenderingLayers
#endif
    );
}
#endif

#if defined(SC_PASS_DEPTH)
half OccluderDepthOnlyFragment(Varyings input, bool frontFace : SV_IsFrontFace) : SV_TARGET
{
    SC_ApplyCut(input.positionCS, frontFace);
    return DepthOnlyFragment(input);
}
#endif

#if defined(SC_PASS_DEPTH_NORMALS)
void OccluderDepthNormalsFragment(
    Varyings input
    , bool frontFace : SV_IsFrontFace
    , out half4 outNormalWS : SV_Target0
#ifdef _WRITE_RENDERING_LAYERS
    , out uint outRenderingLayers : SV_Target1
#endif
)
{
    SC_ApplyCut(input.positionCS, frontFace);
    DepthNormalsFragment(input, outNormalWS
#ifdef _WRITE_RENDERING_LAYERS
        , outRenderingLayers
#endif
    );
}
#endif

#endif
