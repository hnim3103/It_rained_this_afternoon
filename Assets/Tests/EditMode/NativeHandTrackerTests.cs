using System.Collections;
using System.IO;
using ItRained.Player;
using NUnit.Framework;
using Unity.InferenceEngine;
using UnityEditor;
using UnityEngine;
using UnityEngine.TestTools;

namespace ItRained.Tests {
    /// <summary>The real models on a still picture of a hand (Images/hand.png): what the Windows player sees.</summary>
    public sealed class NativeHandTrackerTests {
        private const string Models = "Assets/Data/HandTracking/";
        private string _folder;
        private NativeHandTracker _tracker;

        [SetUp]
        public void SetUp() {
            if (!SystemInfo.supportsComputeShaders) {
                Assert.Ignore("no GPU compute here (-nographics)");
            }
            var detector = AssetDatabase.LoadAssetAtPath<ModelAsset>(Models + "hand_detector.onnx");
            var landmarker = AssetDatabase.LoadAssetAtPath<ModelAsset>(Models + "hand_landmarks_detector.onnx");
            if (detector == null || landmarker == null) {
                Assert.Ignore("models missing: run RawAssets/HandTracking/fetch_hand_tracker.py");
            }
            _folder = Path.Combine(Path.GetTempPath(), "NativeHandTrackerTests");
            Directory.CreateDirectory(_folder);
            ModelWriter.Save(Path.Combine(_folder, NativeHandTracker.DetectorFile), detector);
            ModelWriter.Save(Path.Combine(_folder, NativeHandTracker.LandmarkerFile), landmarker);
            _tracker = new NativeHandTracker(_folder);
            _tracker.LoadModels();
        }

        [TearDown]
        public void TearDown() {
            _tracker?.Dispose();
            if (_folder != null) {
                Directory.Delete(_folder, true);
            }
        }

        [UnityTest]
        public IEnumerator FindsTheHandAndItsFingersPointUp() {
            Texture2D picture = Picture(out Color32[] pixels);
            Awaitable<int> tracking = _tracker.Track(pixels, picture.width, picture.height);
            Awaitable<int>.Awaiter awaiter = tracking.GetAwaiter();
            while (!awaiter.IsCompleted) {
                yield return null;
            }
            Assert.That(awaiter.GetResult(), Is.EqualTo(1));
            var frame = new HandFrame();
            Assert.That(_tracker.Read(frame), Is.True);
            HandPose hand = frame.Left;
            Assert.That(hand.IsPresent && !frame.Right.IsPresent, Is.True);
            Assert.That(hand.Points[12].y, Is.GreaterThan(hand.Points[0].y + 0.3f), "middle fingertip above the wrist");
            // the wrist sits at about 45 % across the picture from its left, so about 55 % mirrored
            Assert.That(hand.Points[0].x, Is.EqualTo(0.55f).Within(0.12f));
            Object.DestroyImmediate(picture);
        }

        [UnityTest]
        public IEnumerator FindsTwoHandsSideBySide() {
            Texture2D picture = Picture(out Color32[] one);
            int w = picture.width, h = picture.height;
            var both = new Color32[2 * w * h];   // the hand, then its mirror image on the right
            for (int y = 0; y < h; y++) {
                for (int x = 0; x < w; x++) {
                    both[y * 2 * w + x] = one[y * w + x];
                    both[y * 2 * w + 2 * w - 1 - x] = one[y * w + x];
                }
            }
            Awaitable<int> tracking = _tracker.Track(both, 2 * w, h);
            Awaitable<int>.Awaiter awaiter = tracking.GetAwaiter();
            while (!awaiter.IsCompleted) {
                yield return null;
            }
            Assert.That(awaiter.GetResult(), Is.EqualTo(2));
            var frame = new HandFrame();
            _tracker.Read(frame);
            Assert.That(frame.HasBoth, Is.True);
            Assert.That(frame.Left.Points[0].x, Is.LessThan(frame.Right.Points[0].x));
            Object.DestroyImmediate(picture);
        }

        private static Texture2D Picture(out Color32[] pixels) {
            var picture = new Texture2D(2, 2);
            picture.LoadImage(File.ReadAllBytes("Assets/Tests/EditMode/Images/hand.png"));
            pixels = picture.GetPixels32();
            return picture;
        }
    }
}
