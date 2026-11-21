using UnityEngine;

namespace ItRained.Player {
    /// <summary>
    /// The two hands on an invisible handlebar as ride commands (Docs/plans/2026-11-12-camera-control.md §1): both fists
    /// throttle, the tilt of the fist-to-fist line steers, both palms open brake, both hands raised above the grip hold
    /// the raincoat. One hand in view presses nothing; a hand lost briefly keeps the last commands; no hand for a while
    /// is "away" (the ride pauses); fists held for a while are a "grip" (start or resume).
    /// </summary>
    public sealed class HandlebarGestures {
        private readonly HandControlTuning _tuning;
        private readonly float _gripHeight;
        private float _sinceBoth = float.PositiveInfinity;   // s since a result with both hands
        private float _sinceAny;                             // s since a result with any hand
        private float _tilt;                                 // degrees, right fist lower is negative
        private float _palmHeight;
        private float _size;
        private float _openLeft;
        private float _openRight;
        private float _steer;
        private float _gripTime;
        private bool _armed;     // a grip only counts after the hands have let go, so fists carried over from the menu start nothing
        private bool _wasAway;

        /// <param name="gripHeight">from HandCalibration, in image widths</param>
        public HandlebarGestures(HandControlTuning tuning, float gripHeight) {
            _tuning = tuning;
            _gripHeight = gripHeight;
        }

        public RideCommands Commands { get; private set; }
        public bool IsAway => _sinceAny >= _tuning.AwayAfter;
        public bool IsGripHeld => _gripTime >= _tuning.GripHold;
        public bool GripStarted { get; private set; }   // the tick the grip became held, after a let-go
        public bool WentAway { get; private set; }      // the tick the hands became away

        /// <param name="isNew">a new tracker result is in the frame; otherwise the frame is the last one</param>
        public void Tick(float dt, HandFrame frame, bool isNew) {
            _sinceBoth += dt;
            _sinceAny += dt;
            if (isNew) {
                if (frame.HasAny) {
                    _sinceAny = 0f;
                }
                if (frame.HasBoth) {
                    _sinceBoth = 0f;
                    Measure(frame);
                }
                if (!frame.HasBoth || _openLeft > _tuning.FistBelow || _openRight > _tuning.FistBelow) {
                    _armed = true;
                }
            }

            bool hasGrip = _sinceBoth <= _tuning.KeepLost;
            bool raised = hasGrip && _palmHeight - _gripHeight >= _tuning.RaisedBy * _size;
            bool riding = hasGrip && !raised;
            bool fists = riding && _openLeft <= _tuning.FistBelow && _openRight <= _tuning.FistBelow;
            bool open = riding && _openLeft >= _tuning.OpenAbove && _openRight >= _tuning.OpenAbove;
            float target = riding ? SteerFromTilt(_tilt) : 0f;
            _steer = Mathf.Lerp(_steer, target, 1f - Mathf.Exp(-dt / _tuning.SteerSmoothing));
            Commands = new RideCommands { Throttle = fists, Brake = open, Steer = _steer, HoldRaincoat = raised };

            bool wasHeld = IsGripHeld;
            _gripTime = fists ? _gripTime + dt : 0f;
            GripStarted = _armed && IsGripHeld && !wasHeld;
            if (GripStarted) {
                _armed = false;
            }
            bool away = IsAway;
            WentAway = away && !_wasAway;
            _wasAway = away;
            if (away) {
                _armed = true;
            }
        }

        private void Measure(HandFrame frame) {
            Vector2 left = frame.Left.PalmCentre;
            Vector2 right = frame.Right.PalmCentre;
            Vector2 across = right - left;
            _tilt = Mathf.Atan2(across.y, across.x) * Mathf.Rad2Deg;
            _palmHeight = (left.y + right.y) / 2f;
            _size = (frame.Left.Size + frame.Right.Size) / 2f;
            _openLeft = frame.Left.Openness(_tuning);
            _openRight = frame.Right.Openness(_tuning);
        }

        // RideCommands.Steer: +1 outward (left fist lower), −1 toward the curb (right fist lower).
        private float SteerFromTilt(float tilt) =>
            Mathf.Sign(tilt) * Mathf.Clamp01((Mathf.Abs(tilt) - _tuning.DeadZone) / Mathf.Max(_tuning.FullSteer - _tuning.DeadZone, 1e-3f));
    }
}
