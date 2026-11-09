using ItRained.Weather;
using UnityEngine;
using UnityEngine.UI;

namespace ItRained.UI {
    /// <summary>The visor drops overlay: VisorRain's alpha and slide on a full-screen RawImage (shader ItRained/VisorDrops).</summary>
    public sealed class VisorDrops : MonoBehaviour {
        private static readonly int Amount = Shader.PropertyToID("_Amount");
        private static readonly int Slide = Shader.PropertyToID("_Slide");

        [SerializeField] private WeatherLook _look;
        [SerializeField] private RawImage _image;

        private VisorRain _rain;
        private Material _material;

        internal float Alpha => _rain.Alpha;   // tests

        private void Awake() {
            _rain = new VisorRain(_look.VisorAlpha, _look.VisorFadeTime, _look.VisorSlide, _look.VisorSlidePerSpeed);
            _material = new Material(_image.material);   // a copy: the asset never changes
            _image.material = _material;
            _image.enabled = false;
        }

        private void OnDestroy() => Destroy(_material);

        /// <param name="shown">false while the arrival scene is filmed: the camera is no longer the rider's eyes</param>
        public void Apply(float dt, WeatherLevel level, float speed, bool shown) {
            _rain.Tick(dt, level, speed, shown);
            _image.enabled = _rain.Alpha > 0f;
            _material.SetFloat(Amount, _rain.Alpha);
            _material.SetFloat(Slide, _rain.Slide);
        }
    }
}
