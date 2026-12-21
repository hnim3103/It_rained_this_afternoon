using UnityEngine;

namespace ItRained.Player {
    /// <summary>
    /// Camera mode's rider: the hands on the invisible handlebar merged with the keyboard, so E or Space still work when a
    /// gesture misfires. Whatever the tracker does, the keyboard's commands still come through.
    /// </summary>
    public sealed class CameraRideInput : RideInputSource {
        private readonly HandFrame _frame = new HandFrame();
        private IHandTracker _tracker;
        private RideInputSource _keyboard;
        private HandlebarGestures _gestures;

        public bool GripStarted => _gestures.GripStarted;   // start the level, resume a pause the hands caused
        public bool WentAway => _gestures.WentAway;         // pause the ride

        /// <param name="handsUp">the Fun Race: two hands in view start, tilting them steers (HandlebarGestures)</param>
        /// <param name="turnBaseline">HandCalibration.TurnBaseline; 0 without a calibration</param>
        public void Begin(IHandTracker tracker, HandControlTuning tuning, float gripHeight, RideInputSource keyboard, bool handsUp = false,
            float turnBaseline = 0f) {
            _tracker = tracker;
            _keyboard = keyboard;
            _gestures = new HandlebarGestures(tuning, gripHeight, handsUp, turnBaseline);
        }

        // Real time: the hands are read while the ride is paused, to resume it.
        public override RideCommands Read() {
            bool isNew = _tracker.State == TrackerState.Running && _tracker.Read(_frame);
            _gestures.Tick(Time.unscaledDeltaTime, _frame, isNew);
            return Merge(_keyboard.Read(), _gestures.Commands);
        }

        /// <summary>A button is pressed when either source presses it; the steer with the larger magnitude wins.</summary>
        public static RideCommands Merge(RideCommands a, RideCommands b) => new RideCommands {
            Throttle = a.Throttle || b.Throttle,
            Brake = a.Brake || b.Brake,
            Steer = Mathf.Abs(b.Steer) > Mathf.Abs(a.Steer) ? b.Steer : a.Steer,
            HoldRaincoat = a.HoldRaincoat || b.HoldRaincoat,
        };
    }
}
