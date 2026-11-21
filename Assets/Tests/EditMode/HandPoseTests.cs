using ItRained.Player;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class HandPoseTests {
        private HandControlTuning _tuning;

        [SetUp]
        public void SetUp() => _tuning = ScriptableObject.CreateInstance<HandControlTuning>();

        [TearDown]
        public void TearDown() => Object.DestroyImmediate(_tuning);

        [Test]
        public void AFist_HasLowOpenness() {
            var hand = new HandPose();
            TestHands.Hand(hand, new Vector2(0.4f, 0.3f), TestHands.Size, TestHands.Fist);
            Assert.That(hand.Openness(_tuning), Is.LessThanOrEqualTo(_tuning.FistBelow));
        }

        [Test]
        public void AnOpenHand_HasHighOpenness() {
            var hand = new HandPose();
            TestHands.Hand(hand, new Vector2(0.4f, 0.3f), TestHands.Size, TestHands.Open);
            Assert.That(hand.Openness(_tuning), Is.GreaterThanOrEqualTo(_tuning.OpenAbove));
        }

        [Test]
        public void PalmCentre_IsTheMeanOfWristAndKnuckles() {
            var hand = new HandPose();
            TestHands.Hand(hand, new Vector2(0.4f, 0.3f), TestHands.Size, TestHands.Fist);
            Vector2 mean = (hand.Points[0] + hand.Points[5] + hand.Points[9] + hand.Points[13] + hand.Points[17]) / 5f;
            Assert.That(Vector2.Distance(hand.PalmCentre, mean), Is.LessThan(1e-6f));
            Assert.That(hand.Size, Is.EqualTo(TestHands.Size).Within(1e-6f), "wrist to middle knuckle");
        }

        [Test]
        public void AFrame_ReadsTheTrackersLayout() {   // [0] state, [1] result number, then present + 21 × (x, y) per hand
            var buffer = new float[HandFrame.Floats];
            Assert.That(buffer.Length, Is.EqualTo(88));
            buffer[2 + 43] = 1f;            // the right slot is present
            buffer[2 + 43 + 1 + 2 * 9] = 0.7f;   // its point 9, x
            buffer[2 + 43 + 2 + 2 * 9] = 0.4f;   // and y
            var frame = new HandFrame();
            frame.Fill(buffer);
            Assert.That(frame.Left.IsPresent, Is.False);
            Assert.That(frame.Right.IsPresent, Is.True);
            Assert.That(frame.Right.Points[9], Is.EqualTo(new Vector2(0.7f, 0.4f)));
        }
    }
}
