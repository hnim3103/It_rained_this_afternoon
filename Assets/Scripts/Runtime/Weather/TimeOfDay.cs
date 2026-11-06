using UnityEngine;

namespace ItRained.Weather {
    /// <summary>One lighting preset (Docs/art_direction.md §5); WeatherGreybox darkens from it.</summary>
    [CreateAssetMenu(menuName = "It Rained/Time Of Day", fileName = "TimeOfDay")]
    public sealed class TimeOfDay : ScriptableObject {
        [SerializeField, Range(-10f, 90f), Tooltip("° above the horizon")] private float _sunElevation = 25f;
        [SerializeField, Range(0f, 360f), Tooltip("° where the sun stands: 0 = straight ahead (+Z), 90 = right")] private float _sunHeading;
        [SerializeField] private Color _sunColor = Color.white;
        [SerializeField, Min(0f), Tooltip("0 = sun off (night)")] private float _sunIntensity = 1f;
        [SerializeField] private Color _ambientSky = Color.grey;
        [SerializeField] private Color _ambientEquator = Color.grey;
        [SerializeField] private Color _ambientGround = Color.grey;
        [SerializeField] private Material _sky;
        [SerializeField] private bool _lampsOn;
        [SerializeField, Tooltip("multiplies the fog and cloud colours: white by day, dark blue at night")] private Color _skyTint = Color.white;

        // The light travels away from where the sun stands, tilted down by its elevation.
        public Quaternion SunRotation => Quaternion.Euler(_sunElevation, _sunHeading + 180f, 0f);
        public Color SunColor => _sunColor;
        public float SunIntensity => _sunIntensity;
        public Color AmbientSky => _ambientSky;
        public Color AmbientEquator => _ambientEquator;
        public Color AmbientGround => _ambientGround;
        public Material Sky => _sky;
        public bool LampsOn => _lampsOn;
        public Color SkyTint => _skyTint;

        internal void Configure(float sunElevation, float sunHeading, Color sunColor, float sunIntensity,
            Color ambientSky, Color ambientEquator, Color ambientGround, Material sky, bool lampsOn, Color skyTint) {
            _sunElevation = sunElevation;
            _sunHeading = sunHeading;
            _sunColor = sunColor;
            _sunIntensity = sunIntensity;
            _ambientSky = ambientSky;
            _ambientEquator = ambientEquator;
            _ambientGround = ambientGround;
            _sky = sky;
            _lampsOn = lampsOn;
            _skyTint = skyTint;
        }
    }
}
