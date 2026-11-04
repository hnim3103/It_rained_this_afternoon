using ItRained.Traffic;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class CarFollowingTests {
        private const float Desired = 10f;
        private const float Leader = 4f;
        private const float FollowGap = 6f;
        private const float StopGap = 2f;

        private static float Speed(float gap) => CarFollowing.Speed(Desired, gap, Leader, FollowGap, StopGap);

        [Test]
        public void FarBehind_KeepsTheDesiredSpeed() {
            Assert.That(Speed(2f * FollowGap), Is.EqualTo(Desired));
            Assert.That(Speed(100f), Is.EqualTo(Desired));
        }

        [Test]
        public void AtTheSafeGap_MatchesTheLeader() {
            Assert.That(Speed(FollowGap), Is.EqualTo(Leader).Within(1e-5f));
        }

        [Test]
        public void BetweenTheSafeGapAndTwiceIt_EasesUpToTheDesiredSpeed() {
            Assert.That(Speed(1.5f * FollowGap), Is.EqualTo((Leader + Desired) / 2f).Within(1e-4f));
        }

        [Test]
        public void TooClose_Stops() {
            Assert.That(Speed(StopGap), Is.EqualTo(0f));
            Assert.That(Speed(1f), Is.EqualTo(0f));
            Assert.That(Speed(-3f), Is.EqualTo(0f), "already overlapping");
        }

        [Test]
        public void BetweenStopAndSafeGap_SlowsBelowTheLeader() {
            float speed = Speed((StopGap + FollowGap) / 2f);
            Assert.That(speed, Is.GreaterThan(0f).And.LessThan(Leader));
        }

        [Test]
        public void NeverFasterThanDesired_BehindAFasterLeader() {
            Assert.That(CarFollowing.Speed(Desired, FollowGap, 20f, FollowGap, StopGap), Is.EqualTo(Desired));
        }
    }
}
