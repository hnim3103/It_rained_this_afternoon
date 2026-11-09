using System;

namespace ItRained.UI {
    /// <summary>
    /// Frame times over a window (Gate 2): average and 1 % low FPS. Frames go into 0.5 ms buckets, so measuring
    /// allocates nothing (Array.Sort allocates on Unity's Mono); the 1 % low rounds the slow frames up, never flattering.
    /// </summary>
    public sealed class FrameStats {
        private const float BucketTime = 0.0005f;
        private const int Buckets = 400;   // up to 200 ms; slower frames count in the last bucket

        private readonly float _window;
        private readonly int[] _buckets = new int[Buckets];
        private int _count;

        public FrameStats(float window) => _window = window;

        public float Seconds { get; private set; }
        public bool IsDone => Seconds >= _window - 1e-4f;   // float sums land a hair short
        public float AverageFps => Seconds > 0f ? _count / Seconds : 0f;

        public void Add(float frameTime) {
            if (IsDone) {
                return;
            }
            _buckets[Math.Min(Buckets - 1, (int)(frameTime / BucketTime))]++;
            _count++;
            Seconds += frameTime;
        }

        /// <summary>FPS of the slowest 1 % of frames: the bucket where they start, counted from the slow end.</summary>
        public float OnePercentLowFps() {
            if (_count == 0) {
                return 0f;
            }
            int slowest = Math.Max(1, _count - (int)(_count * 0.99f));
            for (int bucket = Buckets - 1, seen = 0; bucket >= 0; bucket--) {
                seen += _buckets[bucket];
                if (seen >= slowest) {
                    return 1f / ((bucket + 1) * BucketTime);
                }
            }
            return 0f;
        }
    }
}
