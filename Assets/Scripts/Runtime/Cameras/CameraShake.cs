using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>
    /// Crash shake by decaying trauma (game-feel skill): a kick sets trauma to 1, it falls to 0 over `time`; the view
    /// moves by trauma² × smooth noise, up to maxOffset m sideways and up and maxRoll° of roll. Only the view moves.
    /// </summary>
    public sealed class CameraShake {
        private readonly float _time;
        private readonly float _maxOffset;
        private readonly float _maxRoll;
        private readonly float _frequency;
        private float _clock;

        public CameraShake(float time, float maxOffset, float maxRoll, float frequency) {
            _time = Mathf.Max(0.0001f, time);
            _maxOffset = maxOffset;
            _maxRoll = maxRoll;
            _frequency = frequency;
        }

        public float Trauma { get; private set; }
        public Vector3 Offset { get; private set; }
        public float Roll { get; private set; }

        public void Kick() => Trauma = 1f;

        public void Tick(float dt) {
            Trauma = Mathf.Max(0f, Trauma - dt / _time);
            _clock += dt * _frequency;
            float amount = Trauma * Trauma;   // small traumas barely move, a fresh crash punches
            Offset = new Vector3(Noise(0f), Noise(10f), 0f) * (_maxOffset * amount);
            Roll = Noise(20f) * _maxRoll * amount;
        }

        private float Noise(float seed) => Mathf.Clamp(Mathf.PerlinNoise(seed, _clock) * 2f - 1f, -1f, 1f);
    }
}
