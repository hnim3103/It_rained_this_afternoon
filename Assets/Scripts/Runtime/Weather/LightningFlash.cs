using UnityEngine;

namespace ItRained.Weather {
    /// <summary>A lightning strike: the light multiplied by boost for `time` seconds, then back to 1.</summary>
    public sealed class LightningFlash {
        private readonly float _boost;
        private readonly float _time;
        private float _left;

        public LightningFlash(float boost, float time) {
            _boost = boost;
            _time = time;
        }

        /// <summary>× the sun and ambient light.</summary>
        public float Light => _left > 0f ? _boost : 1f;

        public void Strike() => _left = _time;

        public void Tick(float dt) => _left = Mathf.Max(0f, _left - dt);
    }
}
