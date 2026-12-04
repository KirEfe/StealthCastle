// Клочок тумана (M1b): частица в мире (FogField3D — поле вокруг кадра; позже — ручные пятна в локации).
// Мягкий край там, где клочок касается земли и деревьев (глубина кадра), тает у героини (пузырь ясности),
// над участком дома и в кругах FogClearing3D; подсвечивается точечными светами (светлячок, огонь алтаря).
// Цвет и плотность — глобальные параметры, их каждый кадр ставит FogField3D из FogProfile3D.
Shader "StealthCastle/FogParticle3D"
{
    Properties
    {
        _MainTex("Клочок", 2D) = "white" {}
        _AlphaScale("Плотность относительно поля", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" "IgnoreProjector" = "True" "PreviewType" = "Plane" }
        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Blend SrcAlpha OneMinusSrcAlpha
            ZWrite Off
            Cull Off

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile _ _ADDITIONAL_LIGHTS_VERTEX _ADDITIONAL_LIGHTS
            #pragma multi_compile_fragment _ _LIGHT_LAYERS
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

            #define MAX_CLEARINGS 16

            TEXTURE2D(_MainTex);
            SAMPLER(sampler_MainTex);

            CBUFFER_START(UnityPerMaterial)
                float4 _MainTex_ST;
                float _AlphaScale;
            CBUFFER_END

            // Глобальные (FogField3D)
            float4 _FogTint;          // rgb — цвет тумана сейчас (день ↔ ночь)
            float _FogAlpha;          // Плотность клочка при текущей силе тумана
            float4 _FogHero;          // xyz — ноги героини, w — радиус пузыря
            float4 _FogParams;        // x — край пузыря, y — мягкий край у земли (м), z — подсветка точечными светами
            float4 _FogHome;          // xy — центр участка, z — радиус (круг по ограде, FogProfile3D.homePlots), w — круг ясности (К29)
            float4 _FogHomeEdge;      // x — множитель на участке (дом пробуждён), y — край (м), z — множитель, пока дом спит
            int _FogClearingCount;
            float4 _FogClearings[MAX_CLEARINGS];      // xy — центр, z — радиус, w — край
            float _FogClearingFactors[MAX_CLEARINGS];

            struct Attributes
            {
                float4 positionOS : POSITION;
                half4 color : COLOR;
                float2 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                half4 color : COLOR;
                float2 uv : TEXCOORD0;
                float3 positionWS : TEXCOORD1;
                float4 screenPos : TEXCOORD2;
            };

            Varyings Vert(Attributes input)
            {
                Varyings o;
                o.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.screenPos = ComputeScreenPos(o.positionCS);
                o.color = input.color;
                o.uv = TRANSFORM_TEX(input.uv, _MainTex);
                return o;
            }

            float LocalFactor(float2 xz)
            {
                float local = 1.0;
                float homeEdge = max(0.01, _FogHomeEdge.y);
                float homeDist = length(xz - _FogHome.xy);
                // Внутри круга ясности — x, дальше по участку — z (дом спит); край участка размыт наружу, во двор не заходит
                float inner = lerp(_FogHomeEdge.x, _FogHomeEdge.z, smoothstep(0.0, homeEdge, homeDist - _FogHome.w));
                local *= lerp(inner, 1.0, smoothstep(0.0, homeEdge, homeDist - _FogHome.z));
                for (int i = 0; i < _FogClearingCount; i++)
                {
                    float4 c = _FogClearings[i];
                    float t = smoothstep(c.z, c.z + max(0.01, c.w), distance(xz, c.xy));
                    local *= lerp(_FogClearingFactors[i], 1.0, t);
                }
                return local;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                half4 tex = SAMPLE_TEXTURE2D(_MainTex, sampler_MainTex, input.uv);

                // Мягкий край: клочок тает там, где за ним близко земля, ствол, стена
                float2 suv = input.screenPos.xy / input.screenPos.w;
                float sceneEye = LinearEyeDepth(SampleSceneDepth(suv), _ZBufferParams);
                float soft = saturate((sceneEye - input.screenPos.w) / max(0.01, _FogParams.y));

                // Пузырь ясности вокруг героини
                float dist = distance(input.positionWS.xz, _FogHero.xz);
                float bubble = smoothstep(_FogHero.w, _FogHero.w + max(0.01, _FogParams.x), dist);

                float alpha = tex.a * input.color.a * _FogAlpha * _AlphaScale * soft * bubble * LocalFactor(input.positionWS.xz);
                clip(alpha - 0.002);

                // Цвет: туман дня/ночи + подсветка точечными светами (светлячок, огонь)
                half3 col = _FogTint.rgb;
                #if defined(_ADDITIONAL_LIGHTS) || defined(_ADDITIONAL_LIGHTS_VERTEX)
                uint count = GetAdditionalLightsCount();
                for (uint li = 0u; li < count; li++)
                {
                    Light light = GetAdditionalLight(li, input.positionWS);
                    col += light.color * light.distanceAttenuation * _FogParams.z;
                }
                #endif
                return half4(col * tex.rgb * input.color.rgb, saturate(alpha));
            }
            ENDHLSL
        }
    }
}
