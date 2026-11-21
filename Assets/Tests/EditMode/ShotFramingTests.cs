using ItRained.Cameras;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>The filming rules the arrival scenes follow: thirds, look room and the 180° line.</summary>
    public sealed class ShotFramingTests {
        private const float Fov = 60f;
        private const float Aspect = 16f / 9f;

        private static float ScreenX(Vector3 from, Quaternion look, Vector3 subject, float fov = Fov) {
            var go = new GameObject("Cam");
            var cam = go.AddComponent<Camera>();
            cam.fieldOfView = fov;
            cam.aspect = Aspect;
            go.transform.SetPositionAndRotation(from, look);
            float x = cam.WorldToViewportPoint(subject).x;
            Object.DestroyImmediate(go);
            return x;
        }

        [TestCase(-1, 1f / 3f)]
        [TestCase(1, 2f / 3f)]
        [TestCase(0, 0.5f)]
        public void Thirds_PutsTheSubjectOnAThirdLine(int side, float x) {
            var from = new Vector3(1f, 1.6f, -3f);
            var subject = new Vector3(-2f, 1.4f, 4f);
            Quaternion look = ShotFraming.Thirds(from, subject, Fov, Aspect, side);
            Assert.That(ScreenX(from, look, subject), Is.EqualTo(x).Within(0.01f));
        }

        [Test]
        public void LookRoom_LeavesSpaceInFrontOfTheGaze() {   // looking right on screen: placed on the left third
            Quaternion camera = Quaternion.LookRotation(Vector3.forward);
            Assert.That(ShotFraming.LookRoomSide(camera, Vector3.right), Is.EqualTo(-1));
            Assert.That(ShotFraming.LookRoomSide(camera, Vector3.left), Is.EqualTo(1));
            Assert.That(ShotFraming.LookRoomSide(camera, Vector3.back), Is.EqualTo(0), "straight at the camera: centred");
        }

        [TestCase(0.4f)]
        [TestCase(0.6f)]
        public void FovToHold_SpreadsTwoPeopleOverAShareOfTheFramesWidth(float fill) {   // the two-shot's lens: far people get a long one
            var from = new Vector3(2f, 1.6f, 5f);
            var speaker = new Vector3(-1f, 1.2f, -3f);
            var minh = new Vector3(0.5f, 1.2f, 3f);
            float fov = ShotFraming.FovToHold(from, speaker, minh, Aspect, fill);
            Quaternion look = Quaternion.LookRotation(ShotFraming.Between(from, speaker, minh) - from);
            float a = ScreenX(from, look, speaker, fov);
            float b = ScreenX(from, look, minh, fov);
            Assert.That(Mathf.Abs(a - b), Is.EqualTo(fill).Within(0.02f), "the share of the width between them");
            Assert.That((a + b) * 0.5f, Is.EqualTo(0.5f).Within(0.02f), "the pair is centred");
        }

        [Test]
        public void FovToHold_IsALongerLens_TheCloserTogetherTheTwoAreSeen() {
            var from = new Vector3(0f, 1.6f, 5f);
            var minh = new Vector3(1f, 1.2f, 2f);
            float apart = ShotFraming.FovToHold(from, new Vector3(-3f, 1.2f, 0f), minh, Aspect, 0.4f);
            float together = ShotFraming.FovToHold(from, new Vector3(0f, 1.2f, 0f), minh, Aspect, 0.4f);
            Assert.That(together, Is.LessThan(apart));
        }

        [Test]
        public void IsBlocked_WhenSomeoneStandsOnTheSightLine_NotBesideItOrBehindTheCamera() {   // the close-up steps round them
            var from = new Vector3(0f, 1.5f, 0f);
            var subject = new Vector3(0f, 1.5f, 4f);
            Assert.That(ShotFraming.IsBlocked(from, subject, new[] { new Vector3(0.2f, 0f, 2f) }, 0.5f), Is.True, "in the way");
            Assert.That(ShotFraming.IsBlocked(from, subject, new[] { new Vector3(0.8f, 0f, 2f) }, 0.5f), Is.False, "a shoulder at the edge");
            Assert.That(ShotFraming.IsBlocked(from, subject, new[] { new Vector3(0f, 0f, -2f) }, 0.5f), Is.False, "behind the camera");
            Assert.That(ShotFraming.IsBlocked(from, subject, new Vector3[0], 0.5f), Is.False, "nobody there");
        }

        [Test]
        public void SideOfLine_TellsWhichSideOfTheActionLineAPointIsOn() {
            var a = Vector3.zero;
            var b = new Vector3(0f, 0f, 3f);
            Assert.That(ShotFraming.SideOfLine(a, b, new Vector3(2f, 1f, 1f)), Is.EqualTo(1));
            Assert.That(ShotFraming.SideOfLine(a, b, new Vector3(-2f, 1f, 1f)), Is.EqualTo(-1));
        }
    }
}
