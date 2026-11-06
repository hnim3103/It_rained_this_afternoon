using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>
    /// Filming rules for the arrival scenes: the subject on a third line, room in front of a gaze, and every shot on one
    /// side of the action line (the 180° rule) so the people never swap sides on screen.
    /// </summary>
    public static class ShotFraming {
        /// <summary>A rotation from `from` putting `subject` on the left third (side −1), the right third (+1) or the centre (0).</summary>
        public static Quaternion Thirds(Vector3 from, Vector3 subject, float verticalFov, float aspect, int side) {
            Quaternion look = Quaternion.LookRotation(subject - from);
            float halfWidth = Mathf.Tan(verticalFov * 0.5f * Mathf.Deg2Rad) * aspect;   // tan of half the horizontal view
            float offset = Mathf.Atan(halfWidth / 3f) * Mathf.Rad2Deg;                  // a third line is 1/3 of the way to the edge
            // Turn the camera away from the side the subject should sit on, about the camera's own up.
            return look * Quaternion.Euler(0f, -side * offset, 0f);
        }

        /// <summary>The third to place someone on so their gaze looks into the frame: −1 left when they look right.</summary>
        public static int LookRoomSide(Quaternion camera, Vector3 gaze) {
            float across = Vector3.Dot(camera * Vector3.right, gaze.normalized);
            return across > 0.2f ? -1 : across < -0.2f ? 1 : 0;
        }

        /// <summary>+1 or −1: which side of the line a→b (seen from above) a point is on.</summary>
        public static int SideOfLine(Vector3 a, Vector3 b, Vector3 point) {
            Vector3 line = b - a;
            Vector3 to = point - a;
            return line.x * to.z - line.z * to.x < 0f ? 1 : -1;
        }
    }
}
