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

        [Header("Wet road")]
        [SerializeField, Min(0.01f), Tooltip("s of rain to soak the road")] private float _wetTime = 5f;
        [SerializeField, Min(0.01f), Tooltip("s without rain to dry it")] private float _dryTime = 20f;
        [SerializeField, Range(0f, 1f), Tooltip("road smoothness when soaked (dry keeps the material's own)")] private float _wetSmoothness = 0.85f;
        [SerializeField, Range(0f, 1f), Tooltip("× the road colour when soaked")] private float _wetDarken = 0.7f;

        [Header("Splashes at the traffic's wheels")]
        [SerializeField, Range(0f, 1f), Tooltip("road wetness the spray starts at")] private float _splashMinWetness = 0.5f;
        [SerializeField, Min(0f), Tooltip("drops a second per m/s of the vehicle on a soaked road")] private float _splashPerSpeed = 6f;
        [SerializeField, Min(0f), Tooltip("m from the player, ahead or behind, that vehicles spray")] private float _splashRange = 40f;
        [SerializeField, Min(0), Tooltip("splash particles alive at once (the pool)")] private int _maxSplashParticles = 200;
        [SerializeField, Tooltip("m/s up a drop leaves the road at")] private FloatRange _splashRise = new FloatRange(1.2f, 2.6f);
        [SerializeField, Range(0f, 1f), Tooltip("share of the vehicle's speed the spray keeps (it falls behind the wheel)")] private float _splashCarry = 0.5f;

        [Header("Visor drops")]
        [SerializeField, Tooltip("drop alpha: clear, drizzle, rain, downpour")] private float[] _visorAlpha = { 0f, 0.3f, 0.45f, 0.6f };
        [SerializeField, Min(0.01f), Tooltip("s for the alpha to change by 1")] private float _visorFadeTime = 2f;
        [SerializeField, Tooltip("screen heights a second the running drops slide when standing")] private float _visorSlide = 0.05f;
        [SerializeField, Tooltip("extra screen heights a second per m/s of speed")] private float _visorSlidePerSpeed = 0.01f;

        [Header("Lightning")]
        [SerializeField, Min(1f), Tooltip("× the sun and ambient light during a flash")] private float _flashBoost = 3f;
        [SerializeField, Min(0.01f), Tooltip("s a flash lasts")] private float _flashTime = 0.1f;
        [SerializeField, Min(0f), Tooltip("s after the flash: a second, weaker strike and the glow fading (follow-through)")] private float _flashTail = 0.45f;
        [SerializeField, Range(0f, 1f), Tooltip("share of the boost the second strike reaches")] private float _flashAfterStrike = 0.6f;

        [Header("Clouds")]
        [SerializeField, Min(1), Tooltip("cloud slots in the sky")] private int _cloudCount = 36;
        [SerializeField, Tooltip("× the cloud model's size, rolled per cloud")] private FloatRange _cloudSize = new FloatRange(1.5f, 3f);
        [SerializeField, Range(0f, 1f), Tooltip("share of the slots out on a clear day (fair-weather puffs)")] private float _clearCloudCover = 0.25f;
        [SerializeField, Range(0.01f, 0.5f), Tooltip("cover over which one cloud grows from nothing to full size")] private float _cloudFade = 0.1f;
        [SerializeField] private Color _clearCloudColor = new Color(0.97f, 0.97f, 0.98f);
        [SerializeField] private Color _darkCloudColor = new Color(0.34f, 0.36f, 0.41f);
        [SerializeField, Tooltip("m above the road")] private FloatRange _cloudHeight = new FloatRange(45f, 80f);
        [SerializeField, Tooltip("m from the road's centre line, both sides")] private FloatRange _cloudSideDistance = new FloatRange(0f, 160f);
        [SerializeField, Tooltip("m ahead of the player the clouds spread over")] private float _cloudSpan = 400f;
        [SerializeField, Tooltip("m/s the clouds drift toward the player")] private float _cloudDrift = 1.5f;

        public int CloudCount => _cloudCount;
        public float ClearCloudCover => _clearCloudCover;
        public float CloudFade => _cloudFade;
        public FloatRange CloudSize => _cloudSize;
        public FloatRange CloudHeight => _cloudHeight;
        public FloatRange CloudSideDistance => _cloudSideDistance;
        public float CloudSpan => _cloudSpan;
        public float CloudDrift => _cloudDrift;

        public float WetTime => _wetTime;
        public float DryTime => _dryTime;
        public float WetSmoothness => _wetSmoothness;
        public float WetDarken => _wetDarken;
        public float SplashMinWetness => _splashMinWetness;
        public float SplashPerSpeed => _splashPerSpeed;
        public float SplashRange => _splashRange;
        public int MaxSplashParticles => _maxSplashParticles;
        public FloatRange SplashRise => _splashRise;
        public float SplashCarry => _splashCarry;
        public float[] VisorAlpha => _visorAlpha;
        public float VisorFadeTime => _visorFadeTime;
        public float VisorSlide => _visorSlide;
        public float VisorSlidePerSpeed => _visorSlidePerSpeed;
        public float FlashBoost => _flashBoost;
        public float FlashTime => _flashTime;
        public float FlashTail => _flashTail;
        public float FlashAfterStrike => _flashAfterStrike;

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
                CloudColor = Color.Lerp(_clearCloudColor, _darkCloudColor, d),
            };
        }
    }
}
