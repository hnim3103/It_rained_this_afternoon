using System.Collections.Generic;
using ItRained.Player;
using NUnit.Framework;
using Unity.Mathematics;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class BlazeHandsTests {
        private const int Slot = 1 + 2 * HandPose.PointCount;

        [Test]
        public void AnchorsCoverTheTwoGridsInOrder() {
            float2[] anchors = BlazeHands.Anchors();
            Assert.That(anchors.Length, Is.EqualTo(BlazeHands.AnchorCount));
            Assert.That(anchors[0], Is.EqualTo(new float2(1f / 48f, 1f / 48f)));
            Assert.That(anchors[2], Is.EqualTo(new float2(3f / 48f, 1f / 48f)));        // two anchors per cell
            Assert.That(anchors[1152], Is.EqualTo(new float2(1f / 24f, 1f / 24f)));     // the 12×12 grid starts
            Assert.That(anchors[2015], Is.EqualTo(new float2(23f / 24f, 23f / 24f)));
        }

        [Test]
        public void TheDetectorSeesTheImageLetterboxed() {
            float3x3 toImage = BlazeHands.DetectorToImage(640, 480);
            float2 centre = math.mul(toImage, new float3(96f, 96f, 1f)).xy;
            float2 topLeft = math.mul(toImage, new float3(0f, 0f, 1f)).xy;
            Assert.That(centre.x, Is.EqualTo(320f).Within(1e-3f));
            Assert.That(centre.y, Is.EqualTo(240f).Within(1e-3f));
            Assert.That(topLeft.y, Is.EqualTo(560f).Within(1e-3f));   // above the picture: black band
        }

        [Test]
        public void SamplingIsBlackOutsideThePicture() {
            var pixels = new Color32[8 * 4];
            for (int i = 0; i < pixels.Length; i++) {
                pixels[i] = new Color32(255, 0, 0, 255);
            }
            var input = new float[BlazeHands.DetectorSize * BlazeHands.DetectorSize * 3];
            BlazeHands.Sample(pixels, 8, 4, BlazeHands.DetectorToImage(8, 4), BlazeHands.DetectorSize, input);
            int middle = 3 * (96 * BlazeHands.DetectorSize + 96);
            Assert.That(input[middle], Is.EqualTo(1f).Within(1e-4f));
            Assert.That(input[middle + 1], Is.EqualTo(0f));
            Assert.That(input[0], Is.EqualTo(0f));   // top row: the letterbox
        }

        [Test]
        public void GamePointsAreMirroredAndInImageWidths() {
            var landmarks = new float[BlazeHands.LandmarkFloats];
            landmarks[3] = 640f;   // point 1 at the top-right corner
            landmarks[4] = 480f;
            var points = new float[2 * HandPose.PointCount];
            BlazeHands.ToGamePoints(landmarks, float3x3.identity, 640, points);
            Assert.That(points[0], Is.EqualTo(1f));   // the image's left is the screen's right
            Assert.That(points[1], Is.EqualTo(0f));
            Assert.That(points[2], Is.EqualTo(0f));
            Assert.That(points[3], Is.EqualTo(0.75f));
        }

        [Test]
        public void KeepsTheTwoBestPalmsThatDoNotOverlap() {
            float2[] anchors = BlazeHands.Anchors();
            var boxes = new float[BlazeHands.AnchorCount * BlazeHands.BoxFloats];
            var scores = new float[BlazeHands.AnchorCount];
            for (int i = 0; i < scores.Length; i++) {
                scores[i] = -10f;
                boxes[i * BlazeHands.BoxFloats + 2] = boxes[i * BlazeHands.BoxFloats + 3] = 20f;
            }
            scores[0] = 5f;      // best
            scores[1] = 4f;      // the same place: the same hand
            scores[2015] = 3f;   // far away: the other hand
            scores[1000] = -1f;  // below 0.5 once squashed
            List<BlazeHands.Palm> palms = BlazeHands.FindPalms(boxes, scores, anchors, new List<BlazeHands.Palm>());
            Assert.That(palms.Count, Is.EqualTo(2));
            Assert.That(palms[0].Score, Is.GreaterThan(palms[1].Score));
            Assert.That(palms[1].Centre.x, Is.GreaterThan(100f));
        }

        [Test]
        public void TheHandFurtherLeftTakesSlotZero() {
            var right = new float[2 * HandPose.PointCount];
            var left = new float[2 * HandPose.PointCount];
            for (int i = 0; i < HandPose.PointCount; i++) {
                right[2 * i] = 0.8f;
                left[2 * i] = 0.2f;
            }
            var buffer = new float[HandFrame.Floats];
            BlazeHands.Fill(buffer, new[] { right, left }, 2);
            Assert.That(buffer[1], Is.EqualTo(1f));
            Assert.That(buffer[2], Is.EqualTo(1f));
            Assert.That(buffer[3], Is.EqualTo(0.2f));
            Assert.That(buffer[2 + Slot + 1], Is.EqualTo(0.8f));

            BlazeHands.Fill(buffer, new[] { right, left }, 0);
            Assert.That(buffer[1], Is.EqualTo(2f));
            Assert.That(buffer[2], Is.EqualTo(0f));
            Assert.That(buffer[2 + Slot], Is.EqualTo(0f));
        }
    }
}
