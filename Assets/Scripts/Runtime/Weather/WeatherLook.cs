using ItRained.Core;
using UnityEngine;

namespace ItRained.Weather {
    /// <summary>How each weather state looks; edit Data/Weather/WeatherLook.asset.</summary>
    [CreateAssetMenu(menuName = "It Rained/Weather Look", fileName = "WeatherLook")]
    public sealed class WeatherLook : ScriptableObject {
        [Header("Rain")]
        [SerializeField, Min(0), Tooltip("rain particles alive at once (GDD §9)")] private int _maxRainParticles = 3000;
        [SerializeField, Min(0.1f), Tooltip("s each raindrop lives")] private float _rainLifetime = 1f;
        [SerializeField, Tooltip("drops per second: clear, drizzle, rain, downpour")] private float[] _rainPerSecond = { 0f, 300f, 900f, 2500f };

        [Header("At full darkness (1 = as on a clear day)")]
        [SerializeField, Range(0f, 1f)] private float _darkSun = 0.25f;
        [SerializeField, Range(0f, 1f)] private float _darkAmbient = 0.45f;
        [SerializeField, Range(0f, 1f), Tooltip("skybox exposure")] private float _darkSky = 0.35f;

        [Header("Fog, clear → full darkness")]
        [SerializeField, Tooltip("exponential fog density")] private FloatRange _fog = new FloatRange(0.012f, 0.03f);
        [SerializeField] private Color _clearFogColor = new Color(0.75f, 0.8f, 0.85f);
        [SerializeField] private Color _darkFogColor = new Color(0.33f, 0.36f, 0.4f);

        public int MaxRainParticles => _maxRainParticles;
        public float RainLifetime => _rainLifetime;
        public float DarkSun => _darkSun;
        public float DarkAmbient => _darkAmbient;
        public float DarkSky => _darkSky;
        public FloatRange Fog => _fog;
        public Color ClearFogColor => _clearFogColor;
        public Color DarkFogColor => _darkFogColor;

        public float RainPerSecond(WeatherLevel level) => _rainPerSecond[(int)level];

        public WeatherLookValues Evaluate(float darkness, WeatherLevel level) {
            float d = Mathf.Clamp01(darkness);
            return new WeatherLookValues {
                SunIntensity = Mathf.Lerp(1f, _darkSun, d),
                AmbientScale = Mathf.Lerp(1f, _darkAmbient, d),
                SkyExposure = Mathf.Lerp(1f, _darkSky, d),
                FogDensity = Mathf.Lerp(_fog.Min, _fog.Max, d),
                FogColor = Color.Lerp(_clearFogColor, _darkFogColor, d),
                RainPerSecond = RainPerSecond(level),
            };
        }
    }
}
