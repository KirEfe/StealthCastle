// Призрак сестры (Рябина и др.): тёплое полупрозрачное тело, видна только ближняя к камере поверхность
// (проход глубины до цвета — без «каши» внутренних слоёв), свечение по краю силуэта, подол растворяется в дымку,
// подол колышется, вся фигура плавно покачивается. Всё — настройки материала, без кода и Animator.
// Цвет — цвет вершин (роспись в Blender) × _Tint, текстура _BaseMap по желанию (белая по умолчанию).
// Высоты подола — в метрах модели (ноль — земля, «низ» FBX).
Shader "StealthCastle/Ghost3D"
{
    Properties
    {
        _BaseMap ("Texture (optional)", 2D) = "white" {}
        _Tint ("Tint", Color) = (1, 0.92, 0.8, 1)
        _Alpha ("Body opacity", Range(0, 1)) = 0.55
        [HDR] _Glow ("Inner glow (emission)", Color) = (0.55, 0.32, 0.12, 1)
        _Shade ("Light shaping (0 flat — 1 lit)", Range(0, 1)) = 0.45
        [HDR] _RimColor ("Rim color", Color) = (1, 0.72, 0.35, 1)
        _RimPower ("Rim width (power)", Range(0.5, 8)) = 2.4
        _RimStrength ("Rim strength", Range(0, 4)) = 1.6
        _HemLow ("Hem fully gone at height, m", Float) = 0.08
        _HemHigh ("Hem fully solid at height, m", Float) = 0.6
        _SwayAmp ("Hem sway, m", Range(0, 0.2)) = 0.04
        _SwaySpeed ("Hem sway speed", Range(0, 6)) = 1.6
        _BobAmp ("Float bob, m", Range(0, 0.3)) = 0.06
        _BobSpeed ("Float bob speed", Range(0, 6)) = 1.3
    }
    SubShader
    {
        Tags { "RenderType" = "Transparent" "Queue" = "Transparent" "RenderPipeline" = "UniversalPipeline" }

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
        TEXTURE2D(_BaseMap); SAMPLER(sampler_BaseMap);
        CBUFFER_START(UnityPerMaterial)
            float4 _BaseMap_ST;
            half4 _Tint, _Glow, _RimColor;
            half _Alpha, _Shade, _RimPower, _RimStrength;
            float _HemLow, _HemHigh, _SwayAmp, _SwaySpeed, _BobAmp, _BobSpeed;
        CBUFFER_END

        float3 Displace(float3 p)
        {
            float t = _Time.y;
            float hem = 1.0 - smoothstep(_HemLow, _HemHigh * 1.4, p.y);   // 1 у подола, 0 выше
            p.x += sin(t * _SwaySpeed + p.y * 5.0 + p.z * 3.0) * _SwayAmp * hem;
            p.z += cos(t * _SwaySpeed * 0.8 + p.y * 4.0 + p.x * 3.0) * _SwayAmp * hem;
            p.y += sin(t * _BobSpeed) * _BobAmp;
            return p;
        }
        ENDHLSL

        // 1) Только глубина: дальше рисуется лишь ближняя поверхность
        Pass
        {
            Name "GhostDepth"
            Tags { "LightMode" = "SRPDefaultUnlit" }
            ZWrite On
            ColorMask 0
            Cull Back
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct A { float4 positionOS : POSITION; };
            struct V { float4 positionCS : SV_POSITION; };
            V vert(A i) { V o; o.positionCS = TransformObjectToHClip(Displace(i.positionOS.xyz)); return o; }
            half4 frag(V i) : SV_Target { return 0; }
            ENDHLSL
        }

        // 2) Цвет: полупрозрачно, свечение, край, подол растворяется
        Pass
        {
            Name "GhostColor"
            Tags { "LightMode" = "UniversalForward" }
            ZWrite Off
            ZTest LEqual
            Cull Back
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            struct A { float4 positionOS : POSITION; float3 normalOS : NORMAL; float4 color : COLOR; float2 uv : TEXCOORD0; };
            struct V { float4 positionCS : SV_POSITION; float3 normalWS : TEXCOORD0; float3 viewWS : TEXCOORD1; half4 color : COLOR; float2 uv : TEXCOORD2; float heightOS : TEXCOORD3; };
            V vert(A i)
            {
                V o;
                float3 p = Displace(i.positionOS.xyz);
                float3 pw = TransformObjectToWorld(p);
                o.positionCS = TransformWorldToHClip(pw);
                o.normalWS = TransformObjectToWorldNormal(i.normalOS);
                o.viewWS = GetWorldSpaceViewDir(pw);
                o.color = i.color;
                o.uv = TRANSFORM_TEX(i.uv, _BaseMap);
                o.heightOS = i.positionOS.y;
                return o;
            }
            half4 frag(V i) : SV_Target
            {
                float3 n = normalize(i.normalWS), v = normalize(i.viewWS);
                Light L = GetMainLight();
                half lambert = saturate(dot(n, L.direction)) * 0.5 + 0.5;
                half3 baseCol = i.color.rgb * SAMPLE_TEXTURE2D(_BaseMap, sampler_BaseMap, i.uv).rgb * _Tint.rgb;
                half3 col = baseCol * lerp(1.0, lambert, _Shade) + _Glow.rgb;
                half rim = pow(1.0 - saturate(dot(n, v)), _RimPower) * _RimStrength;
                col += _RimColor.rgb * rim;
                half hem = smoothstep(_HemLow, _HemHigh, i.heightOS);
                half a = saturate(_Alpha + rim * 0.5) * hem;
                return half4(col, a);
            }
            ENDHLSL
        }
    }
}
