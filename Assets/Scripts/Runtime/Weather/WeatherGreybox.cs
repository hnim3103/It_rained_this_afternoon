using UnityEngine;

namespace ItRained.Weather {
    /// <summary>Greybox weather view: sun, ambient, sky, fog and rain from WeatherLook; thunder when a warning rumbles.</summary>
    public sealed class WeatherGreybox : MonoBehaviour {
        private static readonly int SkyExposure = Shader.PropertyToID("_Exposure");

        [SerializeField] private WeatherLook _look;
        [SerializeField] private Light _sun;
        [SerializeField] private ParticleSystem _rain;
        [SerializeField] private AudioSource _thunder;

        private float _clearSunIntensity;
        private Material _sky;
        private bool _wasThundering;

        private void Awake() {
           _clearSunIntensity = _sun.intensity;
           if (RenderSettings.skybox != null) {
                _sky = new Material(RenderSettings.skybox); // a copy, so the skybox asset itself never changes
                RenderSettings.skybox = _sky;
            } 
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Exponential;

            ParticleSystem.MainModule main = _rain.main;
            main.maxParticles = _look.MaxRainParticles;
            main.startLifetime = _look.RainLifetime;
        }

        private void OnDestroy() {
            if (_sky != null) {
                Destroy(_sky);
            }
        }

        public void Apply(WeatherMachine machine) {
            WeatherLookValues values = _look.Evaluate(machine.Darkness, machine.Level);
            _sun.intensity = _clearSunIntensity * values.SunIntensity;
            RenderSettings.ambientIntensity = values.AmbientScale;
            RenderSettings.fogDensity = values.FogDensity;
            RenderSettings.fogColor = values.FogColor;
            if (_sky != null) {
                _sky.SetFloat(SkyExposure, values.SkyExposure);
            }

            ParticleSystem.EmissionModule emission = _rain.emission;
            emission.rateOverTime = values.RainPerSecond;

            bool thundering = machine.Phase == WeatherPhase.Warning && machine.Thunder;
            if (thundering && !_wasThundering) {
                _thunder.Play();
            }
            _wasThundering = thundering;
        }
    }
}