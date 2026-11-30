// Контур «вывернутой оболочкой»: меш раздут по нормалям и рисуется изнанкой одним цветом.
// Вешается вторым материалом на рендерер персонажа — силуэт читается на любом полу (визуальная лаборатория V2).
// Чернильный контур мира (дом в пне, природа, блокинг — EditorTools/WorldInk3D) — тот же шейдер, материал M_outline_ink
Shader "StealthCastle/Outline3D"
{
    Properties
    {
        _Color ("Color", Color) = (0.05, 0.05, 0.08, 1)
        _Width ("Width (m, world)", Float) = 0.03
        _SmoothNormalsInTangents ("Smooth normals baked into tangents", Float) = 0
    }
    SubShader
    {
        Tags { "RenderType" = "Opaque" "RenderPipeline" = "UniversalPipeline" "Queue" = "Geometry+10" }
        Pass
        {
            Name "Outline"
            Tags { "LightMode" = "SRPDefaultUnlit" }
            Cull Front
            ZWrite On

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _Color;
                float _Width;
                float _SmoothNormalsInTangents;
                half4 _BaseColor; // Не используется; нужен OccluderCut.hlsl (цвет среза) для компиляции
            CBUFFER_END

            // Контур на объекте, который режется у героини (стены, деревья — WallCutaway3D): режется вместе с ним —
            // тот же бит слоя рендеринга и MaterialPropertyBlock рендерера. Иначе на месте растворённой кроны оставался обвод
            #include "OccluderCut.hlsl"

            // Low-poly модели с жёсткими гранями рвут оболочку по швам: для них сглаженная нормаль запечена
            // в тангенты (тангенты Unity скинит вместе с костями, в отличие от UV)
            struct Attributes { float4 positionOS : POSITION; float3 normalOS : NORMAL; float4 tangentOS : TANGENT; };
            struct Varyings { float4 positionCS : SV_POSITION; };

            Varyings vert (Attributes input)
            {
                Varyings output;
                float3 direction = _SmoothNormalsInTangents > 0.5 ? input.tangentOS.xyz : input.normalOS;
                // Толщина — в метрах мира: у моделей с масштабом (заборы Quaternius ×100, деревья ×1,5) она не раздувается
                float3 positionWS = TransformObjectToWorld(input.positionOS.xyz);
                positionWS += normalize(TransformObjectToWorldNormal(direction)) * _Width;
                output.positionCS = TransformWorldToHClip(positionWS);
                return output;
            }

            half4 frag (Varyings input) : SV_Target
            {
                SC_ApplyCut(input.positionCS, true);
                return _Color;
            }
            ENDHLSL
        }
    }
}
