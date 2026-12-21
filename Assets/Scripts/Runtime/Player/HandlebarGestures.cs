using UnityEngine;

namespace ItRained.Player {
    /// <summary>
    /// The two hands on an invisible handlebar as ride commands (Docs/plans/2026-11-12-camera-control.md §1): both fists
    /// throttle, the tilt of the fist-to-fist line steers, and so does turning the bar like a real one (one hand pushed
    /// toward the camera looks bigger; whichever steers more wins), both palms open brake, both hands raised above the grip hold
    /// the raincoat. One hand in view presses nothing; a hand lost briefly keeps the last commands; no hand for a while
    /// is "away" (the ride pauses); fists held for a while are a "grip" (start or resume). In the Fun Race's hands-up mode
    /// any two hands in view are the grip and they never count as raised, so a child only shows both hands and tilts them.
    /// </summary>
    public sealed class HandlebarGestures {
        private readonly HandControlTuning _tuning;
        private readonly float _gripHeight;
        private readonly bool _handsUp;
        private readonly float _turnBaseline;
        private float _turn;                                 // ln of right-over-left hand size, less the baseline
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

        /// <param name="gripHeight">from HandCalibration, in image widths; unused in hands-up mode</param>
        /// <param name="handsUp">the Fun Race: both hands in view are the grip, armed from the start, never raised</param>
        /// <param name="turnBaseline">from HandCalibration: the hands' size ratio held straight; 0 without a calibration</param>
        public HandlebarGestures(HandControlTuning tuning, float gripHeight, bool handsUp = false, float turnBaseline = 0f) {
            _tuning = tuning;
            _gripHeight = gripHeight;
            _handsUp = handsUp;
            _turnBaseline = turnBaseline;
            _armed = handsUp;   // no calibration came before: the first child's hands start the race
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
                if (!_handsUp && (!frame.HasBoth || _openLeft > _tuning.FistBelow || _openRight > _tuning.FistBelow)) {
                    _armed = true;
                }
            }

            bool hasGrip = _sinceBoth <= _tuning.KeepLost;
            bool raised = !_handsUp && hasGrip && _palmHeight - _gripHeight >= _tuning.RaisedBy * _size;
            bool riding = hasGrip && !raised;
            bool fists = riding && _openLeft <= _tuning.FistBelow && _openRight <= _tuning.FistBelow;
            bool open = riding && _openLeft >= _tuning.OpenAbove && _openRight >= _tuning.OpenAbove;
            float target = riding ? Strongest(SteerFromTilt(_tilt), SteerFromTurn(_turn)) : 0f;
            _steer = Mathf.Lerp(_steer, target, 1f - Mathf.Exp(-dt / _tuning.SteerSmoothing));
            Commands = new RideCommands { Throttle = fists, Brake = open, Steer = _steer, HoldRaincoat = raised };

            bool wasHeld = IsGripHeld;
            _gripTime = (_handsUp ? riding : fists) ? _gripTime + dt : 0f;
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
            _turn = Turn(frame) - _turnBaseline;
        }

        /// <summary>ln of the right hand's size over the left's: positive when the right grip is pushed toward the camera.</summary>
        public static float Turn(HandFrame frame) =>
            Mathf.Log(Mathf.Max(frame.Right.Size, 1e-5f) / Mathf.Max(frame.Left.Size, 1e-5f));

        private static float Strongest(float a, float b) => Mathf.Abs(b) > Mathf.Abs(a) ? b : a;

        // Turning the bar left pushes the right grip forward (bigger): +1 outward, as RideCommands.Steer.
        private float SteerFromTurn(float turn) => !_tuning.TurnSteering ? 0f
            : Mathf.Sign(turn) * Mathf.Clamp01((Mathf.Abs(turn) - _tuning.TurnDeadZone) / Mathf.Max(_tuning.FullTurn - _tuning.TurnDeadZone, 1e-3f));

        // RideCommands.Steer: +1 outward (left fist lower), −1 toward the curb (right fist lower).
        private float SteerFromTilt(float tilt) =>
            Mathf.Sign(tilt) * Mathf.Clamp01((Mathf.Abs(tilt) - _tuning.DeadZone) / Mathf.Max(_tuning.FullSteer - _tuning.DeadZone, 1e-3f));
    }
}
