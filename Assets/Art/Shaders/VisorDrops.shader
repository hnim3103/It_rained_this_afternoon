// Rain on the visor, for a full-screen UI RawImage: beaded drops that form and fade in place, and a layer of drops
// running down the glass. Procedural (no texture); _Amount and _Slide come from VisorDrops (VisorRain rules).
// Each drop is a dark rim, a faint body and a bright highlight: it reads as water without sampling the screen.
Shader "ItRained/VisorDrops" {
    Properties {
        [PerRendererData] _MainTex ("Unused (UI)", 2D) = "white" {}
        _Amount ("Alpha", Range(0, 1)) = 0
        _Slide ("Slide (screen heights)", Float) = 0
        _Beads ("Bead rows across the screen height", Float) = 9
        _Runners ("Running drop rows across the screen height", Float) = 5
    }
    SubShader {
        Tags { "Queue" = "Transparent" "RenderType" = "Transparent" "IgnoreProjector" = "True" "PreviewType" = "Plane" }
        Cull Off
        ZWrite Off
        ZTest [unity_GUIZTestMode]
        Blend SrcAlpha OneMinusSrcAlpha
        Pass {
            CGPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "UnityCG.cginc"

            float _Amount;
            float _Slide;
            float _Beads;
            float _Runners;

            struct Attributes { float4 vertex : POSITION; float2 uv : TEXCOORD0; };
            struct Varyings { float4 position : SV_POSITION; float2 uv : TEXCOORD0; };

            Varyings Vert(Attributes input) {
                Varyings output;
                output.position = UnityObjectToClipPos(input.vertex);
                output.uv = input.uv;
                return output;
            }

            float2 Hash(float2 p) {
                p = float2(dot(p, float2(127.1, 311.7)), dot(p, float2(269.5, 183.3)));
                return frac(sin(p) * 43758.5453);
            }

            // One drop per grid cell (some cells empty): returns (darkness, highlight) coverage.
            float2 Drop(float2 p, float stretch, float presence) {
                float2 cell = floor(p);
                float2 local = frac(p) - 0.5;
                float2 r = Hash(cell);
                float2 r2 = Hash(cell + 17.3);
                float radius = lerp(0.12, 0.3, r.x);
                float2 centre = (r2 - 0.5) * (0.9 - 2.0 * radius);
                float2 d2 = (local - centre) / float2(1.0, stretch);
                float d = length(d2) / radius;
                float on = step(0.35, r.y) * presence;
                float rim = smoothstep(1.0, 0.85, d) - smoothstep(0.8, 0.45, d);
                rim *= lerp(0.35, 1.0, saturate(0.5 - d2.y / radius * 0.5));   // water sits heavy at the bottom of a drop
                float body = smoothstep(1.0, 0.7, d);
                float shine = smoothstep(0.2, 0.0, length(d2 / radius - float2(-0.3, 0.4)));
                return float2(rim * 0.55 + body * 0.18, shine) * on;
            }

            half4 Frag(Varyings input) : SV_Target {
                float aspect = _ScreenParams.x / _ScreenParams.y;
                float2 screen = float2(input.uv.x * aspect, input.uv.y);

                // Beads: each cell's drop forms and dries on its own clock.
                float2 bp = screen * _Beads;
                float phase = frac(_Time.y * 0.12 + Hash(floor(bp) + 3.1).x);
                float life = smoothstep(0.0, 0.08, phase) * (1.0 - smoothstep(0.75, 1.0, phase));
                float2 beads = Drop(bp, 1.0, life);

                // Runners: a coarser grid that slides down the screen, drops stretched along the run.
                float2 rp = float2(screen.x * _Runners, (screen.y + _Slide) * _Runners * 0.6);
                float2 runners = Drop(rp, 1.6, 1.0);

                float dark = max(beads.x, runners.x);
                float shine = max(beads.y, runners.y);
                half3 colour = lerp(half3(0.08, 0.1, 0.13), half3(1.0, 1.0, 1.0), saturate(shine * 1.5));
                half alpha = saturate(max(dark, shine * 0.9)) * _Amount;
                return half4(colour, alpha);
            }
            ENDCG
        }
    }
}
