using UnityEngine;

namespace ItRained.Player {
    /// <summary>
    /// Both fists held still for a while (1.5 s) record where the player holds the handlebar: the grip height and the hand
    /// size. A palm moving more than a share of a hand size, an open hand or a lost hand starts the hold again.
    /// </summary>
    public sealed class HandCalibration {
        private readonly HandControlTuning _tuning;
        private bool _holding;
        private float _held;   // s
        private Vector2 _leftAnchor;
        private Vector2 _rightAnchor;

        public HandCalibration(HandControlTuning tuning) {
            _tuning = tuning;
        }

        public bool IsDone { get; private set; }
        public float Progress => IsDone ? 1f : Mathf.Clamp01(_held / _tuning.CalibrationTime);   // for the fill bar
        public float GripHeight { get; private set; }   // image widths, the palms' mean height
        public float HandSize { get; private set; }     // image widths
        public float TurnBaseline { get; private set; } // ln of right-over-left hand size held straight: an off-centre camera's bias

        public void Tick(float dt, HandFrame frame, bool isNew) {
            if (IsDone) {
                return;
            }
            if (isNew) {
                if (!frame.HasBoth || frame.Left.Openness(_tuning) > _tuning.FistBelow || frame.Right.Openness(_tuning) > _tuning.FistBelow) {
                    _holding = false;
                    _held = 0f;
                    return;
                }
                Vector2 left = frame.Left.PalmCentre;
                Vector2 right = frame.Right.PalmCentre;
                float size = (frame.Left.Size + frame.Right.Size) / 2f;
                GripHeight = (left.y + right.y) / 2f;
                HandSize = size;
                TurnBaseline = HandlebarGestures.Turn(frame);
                float still = _tuning.StillWithin * size;
                if (!_holding || Vector2.Distance(left, _leftAnchor) > still || Vector2.Distance(right, _rightAnchor) > still) {
                    _holding = true;
                    _held = 0f;
                    _leftAnchor = left;
                    _rightAnchor = right;
                    return;
                }
            }
            if (_holding) {
                _held += dt;
                IsDone = _held >= _tuning.CalibrationTime;
            }
        }
    }
}
