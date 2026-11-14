using UnityEngine;

namespace ItRained.Player {
    /// <summary>
    /// One hand's 21 MediaPipe points (mirrored, y up, in image widths) and what the game reads from them. Allocated once
    /// and refilled every result. Every measure is in hand sizes or angles, so sitting nearer or further changes nothing.
    /// </summary>
    public sealed class HandPose {
        public const int PointCount = 21;
        private const int Wrist = 0;
        private const int MiddleKnuckle = 9;

        private static readonly int[] PalmPoints = { 0, 5, 9, 13, 17 };
        private static readonly int[] Tips = { 8, 12, 16, 20 };
        private static readonly int[] Knuckles = { 5, 9, 13, 17 };

        public bool IsPresent { get; set; }
        public Vector2[] Points { get; } = new Vector2[PointCount];

        /// <summary>The mean of the wrist and the four knuckles.</summary>
        public Vector2 PalmCentre {
            get {
                Vector2 sum = Vector2.zero;
                foreach (int point in PalmPoints) {
                    sum += Points[point];
                }
                return sum / PalmPoints.Length;
            }
        }

        /// <summary>Wrist to middle knuckle, in image widths.</summary>
        public float Size => Vector2.Distance(Points[Wrist], Points[MiddleKnuckle]);

        /// <summary>0 for curled fingers, 1 for straight ones: the four fingers' mean wrist-to-tip over wrist-to-knuckle.</summary>
        public float Openness(HandControlTuning tuning) {
            Vector2 wrist = Points[Wrist];
            float ratio = 0f;
            for (int i = 0; i < Tips.Length; i++) {
                ratio += Vector2.Distance(wrist, Points[Tips[i]]) / Mathf.Max(Vector2.Distance(wrist, Points[Knuckles[i]]), 1e-5f);
            }
            return Mathf.Clamp01((ratio / Tips.Length - tuning.CurledRatio) / Mathf.Max(tuning.StraightRatio - tuning.CurledRatio, 1e-5f));
        }

        public void CopyFrom(HandPose other) {
            IsPresent = other.IsPresent;
            System.Array.Copy(other.Points, Points, PointCount);
        }
    }
}
