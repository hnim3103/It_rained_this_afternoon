using UnityEngine;

namespace ItRained.Weather {
    /// <summary>
    /// Rain on the rider's visor: the drops' alpha fades (1 per fadeTime) toward the rain level's alpha, or to 0 while
    /// hidden; Slide, in screen heights, grows faster the faster the bike goes.
    /// </summary>
    public sealed class VisorRain {
        private readonly float[] _alpha;
        private readonly float _fadeTime;
        private readonly float _slide;
        private readonly float _slidePerSpeed;

        /// <param name="alpha">per WeatherLevel: clear, drizzle, rain, downpour</param>
        public VisorRain(float[] alpha, float fadeTime, float slide, float slidePerSpeed) {
            _alpha = alpha;
            _fadeTime = Mathf.Max(0.0001f, fadeTime);
            _slide = slide;
            _slidePerSpeed = slidePerSpeed;
        }

        public float Alpha { get; private set; }
        public float Slide { get; private set; }

        public void Tick(float dt, WeatherLevel level, float speed, bool shown) {
            float target = shown ? _alpha[(int)level] : 0f;
            Alpha = Mathf.MoveTowards(Alpha, target, dt / _fadeTime);
            Slide += (_slide + Mathf.Max(0f, speed) * _slidePerSpeed) * dt;
        }
    }
}
