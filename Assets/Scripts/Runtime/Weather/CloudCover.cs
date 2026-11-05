using UnityEngine;

namespace ItRained.Weather {
    /// <summary>
    /// Which clouds show for a darkness: cloud i has the turn (i + 1) / count; the cover grows from clearCover on a
    /// clear day to 1 + fade at full darkness, and each cloud grows in over `fade` once the cover passes its turn.
    /// Early turns are puffs, the middle banks, the last third storm towers.
    /// </summary>
    public sealed class CloudCover {
        private const float StormTurn = 2f / 3f;

        private readonly int _count;
        private readonly float _clearCover;
        private readonly float _fade;

        public CloudCover(int count, float clearCover, float fade) {
            _count = Mathf.Max(1, count);
            _clearCover = Mathf.Clamp01(clearCover);
            _fade = Mathf.Max(0.0001f, fade);
        }

        public CloudKind Kind(int index) {
            float turn = Turn(index);
            return turn <= _clearCover ? CloudKind.Puff : turn <= StormTurn ? CloudKind.Bank : CloudKind.Storm;
        }

        /// <summary>0 = hidden, 1 = full size.</summary>
        public float Scale(int index, float darkness) {
            // the cover runs one fade past 1 so the last cloud is full grown at full darkness
            float cover = Mathf.Lerp(_clearCover, 1f + _fade, Mathf.Clamp01(darkness));
            float turn = Turn(index);
            return turn <= _clearCover ? 1f : Mathf.Clamp01((cover - turn) / _fade);
        }

        private float Turn(int index) => (index + 1f) / _count;
    }
}
