// Low-poly sky clouds: flat-shaded facets, lit tops and shaded undersides, no fog (they sit far beyond the street's
// fog, which would wash them out). The colour comes from WeatherLook via CloudLayer.
Shader "ItRained/CloudUnlit" {
    Properties {
        _BaseColor ("Colour", Color) = (1, 1, 1, 1)
        _Underside ("Underside brightness", Range(0, 1)) = 0.62
        _SunBoost ("Extra brightness facing the sun", Range(0, 0.5)) = 0.12
    }
    SubShader {
        Tags { "RenderType" = "Opaque" "Queue" = "Geometry+10" "RenderPipeline" = "UniversalPipeline" }
        Pass {
            Name "Unlit"
            Tags { "LightMode" = "UniversalForward" }
            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #pragma multi_compile_instancing
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _BaseColor;
                half _Underside;
                half _SunBoost;
            CBUFFER_END

            struct Attributes {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            struct Varyings {
                float4 positionCS : SV_POSITION;
                float3 normalWS : TEXCOORD0;
                UNITY_VERTEX_INPUT_INSTANCE_ID
            };

            Varyings Vert(Attributes input) {
                Varyings output;
                UNITY_SETUP_INSTANCE_ID(input);
                UNITY_TRANSFER_INSTANCE_ID(input, output);
                output.positionCS = TransformObjectToHClip(input.positionOS.xyz);
                output.normalWS = TransformObjectToWorldNormal(input.normalOS);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target {
                UNITY_SETUP_INSTANCE_ID(input);
                float3 n = normalize(input.normalWS);
                half up = saturate(n.y * 0.5 + 0.5);
                half sun = saturate(dot(n, GetMainLight().direction));
                half shade = lerp(_Underside, 1.0, up) + _SunBoost * sun;
                return half4(_BaseColor.rgb * shade, 1.0);
            }
            ENDHLSL
        }
    }
}
