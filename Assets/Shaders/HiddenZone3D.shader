// Спрятанная зона тела героини (под одеждой, 07_PIPELINE §9.1): не рисуется ни в каком проходе.
// Проход с тегом, которого URP не знает, никогда не выбирается — нет ни вызова отрисовки, ни тени, ни глубины.
// Очередь вне «непрозрачных»: силуэт героини сквозь стены (PlayerOccluded, подмена материала) её тоже не рисует
Shader "StealthCastle/HiddenZone3D"
{
    SubShader
    {
        Tags { "RenderPipeline" = "UniversalPipeline" "Queue" = "Overlay+100" "RenderType" = "Transparent" }
        Pass
        {
            Name "Hidden"
            Tags { "LightMode" = "StealthCastleNever" }
            ColorMask 0
            ZWrite Off

            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            float4 vert (float4 positionOS : POSITION) : SV_POSITION { return TransformObjectToHClip(positionOS.xyz); }
            half4 frag () : SV_Target { clip(-1); return 0; }
            ENDHLSL
        }
    }
}
