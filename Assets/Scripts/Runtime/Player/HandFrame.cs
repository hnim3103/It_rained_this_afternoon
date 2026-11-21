namespace ItRained.Player {
    /// <summary>
    /// The two hands of one tracker result, slot 0 the hand further left on screen (MediaPipe's left/right labels flip with
    /// mirroring, so they are not used). Read from the 88-float buffer hand-tracker.js writes:
    /// [0] tracker state, [1] result number, then two slots of 43 floats: present (0 or 1) and 21 points as x, y.
    /// </summary>
    public sealed class HandFrame {
        public const int Floats = 2 + 2 * SlotSize;
        private const int SlotSize = 1 + 2 * HandPose.PointCount;

        public HandPose Left { get; } = new HandPose();
        public HandPose Right { get; } = new HandPose();
        public bool HasBoth => Left.IsPresent && Right.IsPresent;
        public bool HasAny => Left.IsPresent || Right.IsPresent;

        public void Fill(float[] buffer) {
            Fill(Left, buffer, 2);
            Fill(Right, buffer, 2 + SlotSize);
        }

        public void CopyFrom(HandFrame other) {
            Left.CopyFrom(other.Left);
            Right.CopyFrom(other.Right);
        }

        private static void Fill(HandPose hand, float[] buffer, int at) {
            hand.IsPresent = buffer[at] > 0.5f;
            for (int i = 0; i < HandPose.PointCount; i++) {
                hand.Points[i].x = buffer[at + 1 + 2 * i];
                hand.Points[i].y = buffer[at + 2 + 2 * i];
            }
        }
    }
}
