using System.Linq;
using ItRained.Environment;
using NUnit.Framework;
using UnityEngine.TestTools.Constraints;
using Is = UnityEngine.TestTools.Constraints.Is;   // Unity's Is: NUnit's plus Is.Not.AllocatingGCMemory()

namespace ItRained.Tests {
    public sealed class SegmentRecyclerTests {
        private const float Length = 50f;

        [Test]
        public void StartsOneSegmentBehindTheStart_SoTheMirrorsSeeAStreet() {
            Assert.That(new SegmentRecycler(4, Length).Positions, Is.EqualTo(new[] { -50f, 0f, 50f, 100f }));
        }

        [Test]
        public void ASegmentFarBehind_MovesToTheFront() {
            var recycler = new SegmentRecycler(4, Length);
            Assert.That(recycler.Update(51f), Is.True);
            Assert.That(recycler.Positions, Has.Member(150f));
            Assert.That(recycler.Positions, Has.No.Member(-50f));
        }

        [Test]
        public void NothingMovesWhileTheSegmentIsStillClose() {
            var recycler = new SegmentRecycler(4, Length);
            Assert.That(recycler.Update(49f), Is.False);
            Assert.That(recycler.Positions, Is.EqualTo(new[] { -50f, 0f, 50f, 100f }));
        }

        [Test]
        public void ALargeJump_RecyclesSeveralSegments() {
            var recycler = new SegmentRecycler(4, Length);
            Assert.That(recycler.Update(260f), Is.True);
            Assert.That(recycler.Positions.All(start => start + Length > 260f - Length), Is.True);
        }

        [Test]
        public void Segments_StayEndToEndWithoutGapsOrOverlaps() {
            var recycler = new SegmentRecycler(4, Length);
            recycler.Update(260f);
            float[] sorted = recycler.Positions.OrderBy(start => start).ToArray();
            for (int i = 1; i < sorted.Length; i++) {
                Assert.That(sorted[i] - sorted[i - 1], Is.EqualTo(Length).Within(1e-4f), $"between {sorted[i - 1]} and {sorted[i]}");
            }
        }

        [Test]
        public void Update_AtTheSameSpot_IsStable() {
            var recycler = new SegmentRecycler(4, Length);
            recycler.Update(101f);
            Assert.That(recycler.Update(101f), Is.False);
        }
    
        [Test]
        public void EveryFrame_AllocatesNothing() {   // it runs each frame of the ride (Gate 2: no garbage per frame)
            var recycler = new SegmentRecycler(5, Length);
            float z = 0f;
            TestDelegate frame = () => recycler.Update(z += 0.3f);
            frame();   // the lambda's first run compiles it
            Assert.That(frame, Is.Not.AllocatingGCMemory());
        }
    }
}
