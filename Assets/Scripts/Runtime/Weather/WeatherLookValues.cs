using ItRained.Core;
using UnityEngine;

namespace ItRained.Weather {
    /// <summary>What the scene should look like this frame; 1 = as on a clear day.</summary>
    public struct WeatherLookValues {
        public float SunIntensity;
        public float AmbientScale;
        public float SkyExposure;
        public float FogDensity;
        public Color FogColor;
        public float RainPerSecond;
        public Color CloudColor;
    }
}