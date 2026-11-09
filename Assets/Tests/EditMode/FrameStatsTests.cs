using ItRained.UI;
using NUnit.Framework;
using UnityEngine.TestTools.Constraints;
using Is = UnityEngine.TestTools.Constraints.Is;   // Unity's Is: NUnit's plus Is.Not.AllocatingGCMemory()

namespace ItRained.Tests {
    /// <summary>The Gate 2 frame counter (phase 2 plan, task 10): average and 1 % low FPS over a 60 s window.</summary>
    public sealed class FrameStatsTests {
        private static FrameStats Stats(float window = 60f) => new FrameStats(window);

        private static void Add(FrameStats stats, int frames, float fps) {
            for (int i = 0; i < frames; i++) {
                stats.Add(1f / fps);
            }
        }

        [Test]
        public void Empty_ReportsZero() {
            FrameStats stats = Stats();
            Assert.That(stats.AverageFps, Is.EqualTo(0f));
            Assert.That(stats.OnePercentLowFps(), Is.EqualTo(0f));
        }

        [Test]
        public void Average_IsFramesOverSeconds() {
            FrameStats stats = Stats();
            Add(stats, 60, fps: 60f);
            Add(stats, 30, fps: 30f);
            Assert.That(stats.AverageFps, Is.EqualTo(45f).Within(0.01f), "90 frames in 2 s");
        }

        [Test]
        public void OnePercentLow_IsTheSlowestFrames() {
            FrameStats stats = Stats();
            Add(stats, 99, fps: 60f);
            Add(stats, 1, fps: 20f);   // one hitch in a hundred frames
            Assert.That(stats.OnePercentLowFps(), Is.EqualTo(20f).Within(0.5f), "0.5 ms buckets, rounded toward slow");
            Assert.That(stats.OnePercentLowFps(), Is.LessThanOrEqualTo(20f), "never flatters the gate");
        }

        [Test]
        public void TheWindow_EndsTheMeasurement() {
            FrameStats stats = Stats(window: 1f);
            Add(stats, 60, fps: 60f);
            Assert.That(stats.IsDone, Is.True);
            Add(stats, 60, fps: 10f);   // after the window: ignored
            Assert.That(stats.AverageFps, Is.EqualTo(60f).Within(0.01f));
            Assert.That(stats.Seconds, Is.EqualTo(1f).Within(0.001f));
        }

        [Test]
        public void Measuring_AllocatesNothing() {
            FrameStats stats = Stats();
            Add(stats, 100, fps: 60f);
            TestDelegate frame = () => {
                stats.Add(1f / 60f);
                stats.OnePercentLowFps();
            };
            frame();   // first runs (the lambda's compile, the sort's comparer) allocate once; a frame after that must not
            Assert.That(frame, Is.Not.AllocatingGCMemory());
        }
    }
}
