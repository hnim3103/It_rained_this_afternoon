using ItRained.Player;

namespace ItRained.UI {
    /// <summary>
    /// The camera setup screen's rules (camera-control plan §12): the first time, why the camera and the privacy line,
    /// then the browser's prompt, the tracker loading, calibration, and a practice of each gesture, ticked off when
    /// performed (grip, tilt both ways, open palms, raised hands, hands away, fists held). Later Plays only ask, load and
    /// calibrate; the Fun Race only asks and loads (its gestures need no grip height). Any tracker error stops it as a Problem, which the screen explains, offering the keyboard.
    /// </summary>
    public sealed class CameraSetup {
        private readonly HandControlTuning _tuning;
        private readonly bool _practise;
        private readonly bool _calibrate;
        private HandlebarGestures _gestures;
        private float _held;   // s the current gesture has been held
        private bool _steeredToCurb;
        private bool _steeredOut;

        /// <param name="explain">start on Why, waiting for Accept (the first time)</param>
        /// <param name="practise">practise each gesture after the calibration (the first time)</param>
        /// <param name="calibrate">false for the Fun Race: done as soon as the tracker runs</param>
        public CameraSetup(HandControlTuning tuning, bool explain, bool practise, bool calibrate = true) {
            _tuning = tuning;
            _practise = practise && calibrate;
            _calibrate = calibrate;
            Calibration = new HandCalibration(tuning);
            Step = explain ? CameraSetupStep.Why : CameraSetupStep.Asking;
        }

        public CameraSetupStep Step { get; private set; }
        public TrackerState Problem { get; private set; }
        public HandCalibration Calibration { get; }
        public float Progress { get; private set; }   // the loading share, then the calibration's

        /// <summary>The player agreed to turn the camera on: the tracker has been started.</summary>
        public void Accept() {
            if (Step == CameraSetupStep.Why) {
                Step = CameraSetupStep.Asking;
            }
        }

        public void Tick(float dt, TrackerState state, float loadProgress, HandFrame frame, bool isNew) {
            if (Step == CameraSetupStep.Why || Step == CameraSetupStep.Done || Step == CameraSetupStep.Problem) {
                return;
            }
            if (state >= TrackerState.Denied && state <= TrackerState.Unsupported) {
                Problem = state;
                Step = CameraSetupStep.Problem;
                return;
            }
            switch (Step) {
                case CameraSetupStep.Asking:
                case CameraSetupStep.Loading:
                    Step = state == TrackerState.Running ? _calibrate ? CameraSetupStep.Calibrating : CameraSetupStep.Done
                        : state == TrackerState.Loading ? CameraSetupStep.Loading : CameraSetupStep.Asking;
                    Progress = Step == CameraSetupStep.Calibrating ? 0f : loadProgress;
                    return;
                case CameraSetupStep.Calibrating:
                    Calibration.Tick(dt, frame, isNew);
                    Progress = Calibration.Progress;
                    if (Calibration.IsDone) {
                        _gestures = new HandlebarGestures(_tuning, Calibration.GripHeight, turnBaseline: Calibration.TurnBaseline);
                        Step = _practise ? CameraSetupStep.Go : CameraSetupStep.Done;
                    }
                    return;
                default:
                    _gestures.Tick(dt, frame, isNew);
                    if (Practised(dt)) {
                        _held = 0f;
                        Step++;
                    }
                    return;
            }
        }

        private bool Practised(float dt) {
            RideCommands commands = _gestures.Commands;
            switch (Step) {
                case CameraSetupStep.Go: return Held(dt, commands.Throttle);
                case CameraSetupStep.Steer:
                    bool toCurb = !_steeredToCurb && commands.Steer <= -_tuning.PracticeSteer;
                    bool outward = !_steeredOut && commands.Steer >= _tuning.PracticeSteer;
                    if (Held(dt, toCurb || outward)) {
                        _steeredToCurb |= toCurb;
                        _steeredOut |= outward;
                        _held = 0f;
                    }
                    return _steeredToCurb && _steeredOut;
                case CameraSetupStep.Brake: return Held(dt, commands.Brake);
                case CameraSetupStep.Raincoat: return Held(dt, commands.HoldRaincoat);
                case CameraSetupStep.Pause: return _gestures.IsAway;
                case CameraSetupStep.Resume: return _gestures.GripStarted;
                default: return false;
            }
        }

        private bool Held(float dt, bool doing) {
            _held = doing ? _held + dt : 0f;
            return _held >= _tuning.PracticeHold;
        }
    }
}
