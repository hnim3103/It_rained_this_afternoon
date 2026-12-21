using ItRained.Player;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>
    /// Hand poses built in the test: each hand's knuckles one hand size above its wrist, fingertips along the same line at
    /// ratio × the knuckle distance (1 = curled, 1.9 = straight with the default tuning). A copy lives in the PlayMode tests.
    /// </summary>
    public static class TestHands {
        public const float Fist = 1f;
        public const float Open = 1.9f;
        public const float Size = 0.1f;   // image widths
        private const float Height = 0.3f;   // the wrists of level fists

        private static readonly int[] Knuckles = { 5, 9, 13, 17 };
        private static readonly int[] Tips = { 8, 12, 16, 20 };
        private static readonly float[] Spread = { -0.2f, 0f, 0.2f, 0.4f };   // knuckle x offsets in hand sizes; 9 straight above

        /// <summary>The palms' height of level fists at this size: the grip a calibration records.</summary>
        public static float GripHeight(float size = Size) => Height * size / Size + 0.8f * size;

        public static void Hand(HandPose hand, Vector2 wrist, float size, float ratio) {
            hand.IsPresent = true;
            for (int i = 0; i < HandPose.PointCount; i++) {
                hand.Points[i] = wrist;
            }
            for (int k = 0; k < Knuckles.Length; k++) {
                Vector2 knuckle = wrist + new Vector2(Spread[k] * size, size);
                hand.Points[Knuckles[k]] = knuckle;
                hand.Points[Tips[k]] = wrist + (knuckle - wrist) * ratio;
            }
        }

        /// <summary>Two hands on the handlebar. Positive tilt: left fist lower. Lift in hand sizes above the grip. Turn:
        /// ln of the right hand's size over the left's (positive: the bar turned left, the right grip toward the camera).
        /// Everything scales with the size, as when the player sits nearer or further.</summary>
        public static HandFrame Both(HandFrame frame, float leftRatio = Fist, float rightRatio = Fist, float tilt = 0f,
            float lift = 0f, float size = Size, float turn = 0f) {
            float scale = size / Size;
            var centre = new Vector2(0.5f, Height * scale + lift * size);
            float radians = tilt * Mathf.Deg2Rad;   // left fist lower = the right end up
            Vector2 half = new Vector2(Mathf.Cos(radians), Mathf.Sin(radians)) * 2f * size;
            Hand(frame.Left, centre - half, size * Mathf.Exp(-turn / 2f), leftRatio);
            Hand(frame.Right, centre + half, size * Mathf.Exp(turn / 2f), rightRatio);
            return frame;
        }

        public static HandFrame One(HandFrame frame, float ratio = Fist) {
            Hand(frame.Left, new Vector2(0.3f, Height), Size, ratio);
            frame.Right.IsPresent = false;
            return frame;
        }

        public static HandFrame None(HandFrame frame) {
            frame.Left.IsPresent = false;
            frame.Right.IsPresent = false;
            return frame;
        }
    }
}
