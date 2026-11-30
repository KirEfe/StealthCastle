// Пучок травы (детали террейна, GPU instancing). Приём стилизованной травы:
// нормаль — вверх, как у земли (свет на траве = свет на земле, пучок сливается), цвет — от «цвета земли» у корня
// к светлым кончикам; ветер качает кончики (высота — альфа цвета вершины, 0 у корня, 1 на кончике).
// Красный канал цвета вершины = 1 — головка цветка (_AccentColor). Тени принимает, сам не отбрасывает.
Shader "StealthCastle/GrassTuft3D"
{
    Properties
    {
        _BaseColor ("Цвет у земли", Color) = (0.33, 0.42, 0.22, 1)
        _TipColor ("Цвет кончиков", Color) = (0.62, 0.68, 0.36, 1)
        _AccentColor ("Цветок (головки)", Color) = (1, 0.88, 0.4, 1)
        _RootDarken ("Темнее у корня", Range(0, 1)) = 0.12
        _WindStrength ("Ветер: размах, м", Float) = 0.06
        _WindSpeed ("Ветер: скорость", Float) = 1.4
        _WindScale ("Ветер: размер волны", Float) = 0.18
        _ShadowStrength ("Сила тени", Range(0, 1)) = 0.75
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor, _TipColor, _AccentColor;
            half _RootDarken, _ShadowStrength;
            float _WindStrength, _WindSpeed, _WindScale;
        CBUFFER_END

        float3 WindWorld(float3 positionOS, half height)
        {
            float3 ws = TransformObjectToWorld(positionOS);
            float t = _Time.y * _WindSpeed + (ws.x + ws.z) * _WindScale;
            float2 sway = float2(sin(t), sin(t * 0.73 + 1.7)) * _WindStrength * height * height;
            ws.xz += sway;
            return ws;
        }
        ENDHLSL

        Pass
        {
            Name "ForwardLit"
            Tags { "LightMode" = "UniversalForward" }
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT _SHADOWS_SOFT_LOW _SHADOWS_SOFT_MEDIUM _SHADOWS_SOFT_HIGH
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            struct Attributes { float4 positionOS : POSITION; half4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; float3 positionWS : TEXCOORD0; half4 color : TEXCOORD1; half fog : TEXCOORD2; UNITY_VERTEX_INPUT_INSTANCE_ID };

            Varyings vert(Attributes i)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(i);
                UNITY_TRANSFER_INSTANCE_ID(i, o);
                float3 ws = WindWorld(i.positionOS.xyz, i.color.a);
                o.positionWS = ws;
                o.positionCS = TransformWorldToHClip(ws);
                o.color = i.color;
                o.fog = ComputeFogFactor(o.positionCS.z);
                return o;
            }

            half4 frag(Varyings i) : SV_Target
            {
                UNITY_SETUP_INSTANCE_ID(i);
                half h = saturate(i.color.a);
                half3 col = lerp(_BaseColor.rgb * (1 - _RootDarken), _TipColor.rgb, h);
                col = i.color.r > 0.5 ? _AccentColor.rgb : col;
                Light light = GetMainLight(TransformWorldToShadowCoord(i.positionWS));
                half ndl = saturate(light.direction.y);                      // Нормаль — вверх, как у земли
                half shadow = lerp(1, light.shadowAttenuation, _ShadowStrength);
                half3 lit = col * (light.color * ndl * shadow + SampleSH(half3(0, 1, 0)));
                lit = MixFog(lit, i.fog);
                return half4(lit, 1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode" = "DepthOnly" }
            ZWrite On
            ColorMask R
            Cull Off
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_instancing
            struct Attributes { float4 positionOS : POSITION; half4 color : COLOR; UNITY_VERTEX_INPUT_INSTANCE_ID };
            struct Varyings { float4 positionCS : SV_POSITION; };
            Varyings vert(Attributes i)
            {
                Varyings o;
                UNITY_SETUP_INSTANCE_ID(i);
                o.positionCS = TransformWorldToHClip(WindWorld(i.positionOS.xyz, i.color.a));
                return o;
            }
            half frag(Varyings i) : SV_Target { return 0; }
            ENDHLSL
        }
    }
}
