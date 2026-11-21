using System.Collections.Generic;
using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>
    /// Filming rules for the arrival scenes: the subject on a third line, room in front of a gaze, a lens that holds two
    /// people, and every shot on one side of the action line (the 180° rule) so the people never swap sides on screen.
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

        /// <summary>The vertical field of view (degrees) at which a and b, seen from `from`, sit `fill` of the frame's width apart.</summary>
        public static float FovToHold(Vector3 from, Vector3 a, Vector3 b, float aspect, float fill) {
            Vector3 toA = a - from;
            Vector3 toB = b - from;
            toA.y = 0f;   // the width of the frame holds bearings, not heights
            toB.y = 0f;
            float halfBetween = Vector3.Angle(toA, toB) * 0.5f * Mathf.Deg2Rad;
            float halfWidth = Mathf.Tan(halfBetween) / Mathf.Max(fill, 0.01f);   // tan of half the horizontal view
            return 2f * Mathf.Atan(halfWidth / aspect) * Mathf.Rad2Deg;
        }

        /// <summary>A point to aim at so a and b sit the same distance either side of the frame's centre.</summary>
        public static Vector3 Between(Vector3 from, Vector3 a, Vector3 b) {
            Vector3 toA = a - from;
            Vector3 toB = b - from;
            return from + (toA.normalized + toB.normalized).normalized * ((toA.magnitude + toB.magnitude) * 0.5f);
        }

        /// <summary>True when someone stands within `radius` m (seen from above) of the sight line from the camera to its subject.</summary>
        public static bool IsBlocked(Vector3 from, Vector3 subject, IReadOnlyList<Vector3> people, float radius) {
            var line = new Vector2(subject.x - from.x, subject.z - from.z);
            for (int i = 0; i < people.Count; i++) {
                var to = new Vector2(people[i].x - from.x, people[i].z - from.z);
                float along = Mathf.Clamp01(Vector2.Dot(to, line) / Mathf.Max(line.sqrMagnitude, 1e-6f));
                if ((to - line * along).sqrMagnitude < radius * radius) {
                    return true;
                }
            }
            return false;
        }

        /// <summary>+1 or −1: which side of the line a→b (seen from above) a point is on.</summary>
        public static int SideOfLine(Vector3 a, Vector3 b, Vector3 point) {
            Vector3 line = b - a;
            Vector3 to = point - a;
            return line.x * to.z - line.z * to.x < 0f ? 1 : -1;
        }
    }
}
