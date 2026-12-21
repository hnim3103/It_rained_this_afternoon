using UnityEngine;

namespace ItRained.Weather {
    /// <summary>
    /// A lightning strike: the light multiplied by boost, held for `time` seconds (a flash is a flash), then a tail with
    /// the follow-through of real lightning (Disney's timing and slow-out): a second, weaker strike early in the tail,
    /// then the glow easing back to 1.
    /// </summary>
    public sealed class LightningFlash {
        private const float AfterStrikeFrom = 0.2f;   // share of the tail where the second strike flickers
        private const float AfterStrikeTo = 0.35f;
        private const float GlowShare = 0.4f;         // the tail's glow starts at this share of the boost

        private readonly float _boost;
        private readonly float _time;
        private readonly float _tail;
        private readonly float _afterStrike;
        private float _left;

        /// <param name="tail">s of after-flicker and fade after the held strike; 0 = a plain pulse</param>
        /// <param name="afterStrike">share of the boost the second strike reaches</param>
        public LightningFlash(float boost, float time, float tail = 0f, float afterStrike = 0f) {
            _boost = boost;
            _time = time;
            _tail = Mathf.Max(0f, tail);
            _afterStrike = afterStrike;
        }

        /// <summary>× the sun and ambient light.</summary>
        public float Light {
            get {
                if (_left <= 0f) {
                    return 1f;
                }
                float t = _time + _tail - _left;
                if (t < _time || _tail <= 0f) {
                    return _boost;
                }
                float u = (t - _time) / _tail;
                float share = u >= AfterStrikeFrom && u < AfterStrikeTo ? _afterStrike : GlowShare * (1f - u) * (1f - u);
                return 1f + (_boost - 1f) * share;
            }
        }

        public void Strike() => _left = _time + _tail;

        public void Tick(float dt) => _left = Mathf.Max(0f, _left - dt);
    }
}
