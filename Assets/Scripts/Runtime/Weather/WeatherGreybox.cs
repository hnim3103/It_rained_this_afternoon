using System;
using UnityEngine;

namespace ItRained.Weather {
    /// <summary>Weather view: sun, ambient, sky, fog, rain and the wet road from WeatherLook; lightning when a warning rumbles (AudioDirector adds the thunder).</summary>
    public sealed class WeatherGreybox : MonoBehaviour {
        private static readonly int SkyExposure = Shader.PropertyToID("_Exposure");
        private static readonly int SkyTop = Shader.PropertyToID("_SkyGradientTop");        // Stylized/Sky gradient
        private static readonly int SkyBottom = Shader.PropertyToID("_SkyGradientBottom");

        [SerializeField] private WeatherLook _look;
        [SerializeField] private Light _sun;
        [SerializeField] private ParticleSystem _rain;
        [SerializeField, Tooltip("the street's road meshes")] private ItRained.Environment.WetRoad _wetRoad;

        private float _clearSunIntensity;
        private Color _clearSkyTop;
        private Color _clearSkyBottom;
        private Color _clearAmbientSky;
        private Color _clearAmbientEquator;
        private Color _clearAmbientGround;
        private Material _sky;
        private Color _tint = Color.white;
        private bool _wasThundering;
        private RoadWetness _wetness;
        private LightningFlash _lightning;
        private float _rainShare = 1f;

        public event Action LightningStruck;

        public float Wetness => _wetness.Value;

        internal float Lightning => _lightning.Light;
        internal ParticleSystem Rain => _rain;

        private void Awake() {
           _clearSunIntensity = _sun.intensity;
           _clearAmbientSky = RenderSettings.ambientSkyColor;
           _clearAmbientEquator = RenderSettings.ambientEquatorColor;
           _clearAmbientGround = RenderSettings.ambientGroundColor;
           UseSky(RenderSettings.skybox);
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Exponential;

            _wetness = new RoadWetness(_look.WetTime, _look.DryTime);
            _lightning = new LightningFlash(_look.FlashBoost, _look.FlashTime, _look.FlashTail, _look.FlashAfterStrike);

            ParticleSystem.MainModule main = _rain.main;
            main.maxParticles = _look.MaxRainParticles;
            main.startLifetime = _look.RainLifetime;
        }

        private void OnDestroy() {
            if (_sky != null) {
                Destroy(_sky);
            }
        }

        /// <summary>Starts the level from its light; null (test levels) keeps the current one.</summary>
        public void Begin(TimeOfDay time) {
            _wetness.Reset();   // each level starts on a dry road
            if (time == null) {
                return;
            }
            _tint = time.SkyTint;
            _sun.transform.rotation = time.SunRotation;
            _sun.color = time.SunColor;
            _clearSunIntensity = time.SunIntensity;
            _clearAmbientSky = time.AmbientSky;
            _clearAmbientEquator = time.AmbientEquator;
            _clearAmbientGround = time.AmbientGround;
            UseSky(time.Sky);
        }

        private void UseSky(Material sky) {
            if (_sky != null) {
                Destroy(_sky);   // the previous level's copy
            }
            _sky = sky != null ? new Material(sky) : null;   // a copy, so the sky asset itself never changes
            RenderSettings.skybox = _sky;
            if (_sky != null && _sky.HasProperty(SkyTop)) {
                _clearSkyTop = _sky.GetColor(SkyTop);
                _clearSkyBottom = _sky.GetColor(SkyBottom);
            }
        }

        public void Apply(WeatherMachine machine, float dt) {
            WeatherLookValues values = _look.Evaluate(machine.Darkness, machine.Level);
            _lightning.Tick(dt);
            float flash = _lightning.Light;
            _sun.intensity = _clearSunIntensity * values.SunIntensity * flash;
            float ambient = values.AmbientScale * flash;
            RenderSettings.ambientIntensity = ambient;   // skybox ambient
            RenderSettings.ambientSkyColor = _clearAmbientSky * ambient;   // gradient ambient
            RenderSettings.ambientEquatorColor = _clearAmbientEquator * ambient;
            RenderSettings.ambientGroundColor = _clearAmbientGround * ambient;
            RenderSettings.fogDensity = values.FogDensity;
            RenderSettings.fogColor = values.FogColor * _tint;
            if (_sky != null) {
                _sky.SetFloat(SkyExposure, values.SkyExposure);   // procedural sky
                if (_sky.HasProperty(SkyTop)) {   // gradient sky: dims toward the fog colour, the horizon meets the fog
                    _sky.SetColor(SkyTop, Color.Lerp(_clearSkyTop * values.SkyExposure, values.FogColor, machine.Darkness * 0.5f));
                    _sky.SetColor(SkyBottom, Color.Lerp(_clearSkyBottom, values.FogColor, machine.Darkness));
                }
            }

            ParticleSystem.EmissionModule emission = _rain.emission;
            emission.rateOverTime = values.RainPerSecond * _rainShare;

            _wetness.Tick(dt, machine.Level != WeatherLevel.Clear);
            _wetRoad.Apply(_wetness.Value, _look.WetSmoothness, _look.WetDarken);

            bool thundering = machine.Phase == WeatherPhase.Warning && machine.Thunder;
            if (thundering && !_wasThundering) {
                _lightning.Strike();
                LightningStruck?.Invoke();
            }
            _wasThundering = thundering;
        }

        public void UseQuality(float rainShare) {
            _rainShare = rainShare;
            ParticleSystem.MainModule main = _rain.main;
            main.maxParticles = Mathf.RoundToInt(_look.MaxRainParticles * rainShare);
        }
    }
}