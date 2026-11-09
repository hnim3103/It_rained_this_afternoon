namespace ItRained.UI {
    /// <summary>
    /// Which level 1 hint to show (phase 2 plan, task 8): throttle, change lane, then when rain comes pull over, hold
    /// the raincoat key, and back to speed. A done step never comes back; an action done early skips its step; rain
    /// cuts the first lessons short; riding off the curb without the coat asks to pull over again.
    /// </summary>
    public sealed class HintSequencer {
        private readonly float _throttleDoneSpeed;
        private readonly int _outwardDoneLane;

        public HintSequencer(float throttleDoneSpeed, int outwardDoneLane) {
            _throttleDoneSpeed = throttleDoneSpeed;
            _outwardDoneLane = outwardDoneLane;
        }

        public HintStep Current { get; private set; } = HintStep.Throttle;

        /// <param name="stoppedAtCurb">stopped close enough to the curb to change the raincoat</param>
        /// <param name="rainComing">a warning of real rain, or rain</param>
        public void Tick(float speed, int lane, bool stoppedAtCurb, bool rainComing, bool coatWorn) {
            HintStep before;
            do {   // steps already done fall through in one tick
                before = Current;
                Current = Next(speed, lane, stoppedAtCurb, rainComing, coatWorn);
            } while (Current != before);
        }

        private HintStep Next(float speed, int lane, bool stoppedAtCurb, bool rainComing, bool coatWorn) {
            if (Current < HintStep.BackToSpeed && coatWorn) {
                return HintStep.BackToSpeed;
            }
            if (Current < HintStep.PullOver && rainComing) {
                return HintStep.PullOver;
            }
            switch (Current) {
                case HintStep.Throttle: return speed > _throttleDoneSpeed ? HintStep.ChangeLane : Current;
                case HintStep.ChangeLane: return lane >= _outwardDoneLane ? HintStep.WaitForRain : Current;
                case HintStep.PullOver: return stoppedAtCurb ? HintStep.HoldRaincoat : Current;
                case HintStep.HoldRaincoat: return stoppedAtCurb ? Current : HintStep.PullOver;
                case HintStep.BackToSpeed: return lane >= _outwardDoneLane ? HintStep.Done : Current;
                default: return Current;
            }
        }
    }
}
