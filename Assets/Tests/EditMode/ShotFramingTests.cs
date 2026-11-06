using ItRained.Cameras;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>The filming rules the arrival scenes follow: thirds, look room and the 180° line.</summary>
    public sealed class ShotFramingTests {
        private const float Fov = 60f;
        private const float Aspect = 16f / 9f;

        private static float ScreenX(Vector3 from, Quaternion look, Vector3 subject) {
            var go = new GameObject("Cam");
            var cam = go.AddComponent<Camera>();
            cam.fieldOfView = Fov;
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

        [Test]
        public void SideOfLine_TellsWhichSideOfTheActionLineAPointIsOn() {
            var a = Vector3.zero;
            var b = new Vector3(0f, 0f, 3f);
            Assert.That(ShotFraming.SideOfLine(a, b, new Vector3(2f, 1f, 1f)), Is.EqualTo(1));
            Assert.That(ShotFraming.SideOfLine(a, b, new Vector3(-2f, 1f, 1f)), Is.EqualTo(-1));
        }
    }
}
