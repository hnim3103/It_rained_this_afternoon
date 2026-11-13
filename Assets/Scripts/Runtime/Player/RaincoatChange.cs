using System;

namespace ItRained.Player {
    /// <summary>Hold E at the curb, stopped, to put the raincoat on or take it off; letting go resets the progress.</summary>
    public sealed class RaincoatChange {
        private readonly RaincoatTuning _tuning;
        private bool _mustRelease; // after a change finishes, E must be released before the next one starts

        public RaincoatChange(RaincoatTuning tuning, bool startWorn = false) {
            _tuning = tuning;
            IsWorn = startWorn;
        }

        public event Action<bool> Completed; // IsWorn after the change 

        public bool IsWorn { get; private set; }
        public bool IsChanging { get; private set; } // also what locks the bike
        public float Progress { get; private set; } // 0-1 of the current change
        // Share of the rain blocked: worn (also while taking it off) 1, rising with the progress while putting it on.
        public float Cover => IsWorn ? 1f : IsChanging ? Progress : 0f;

        public bool IsNearCurb(BikeMotion bike) => bike.DistanceToCurb <= _tuning.CurbReach;
        public bool CanChange(BikeMotion bike) => bike.IsStopped && IsNearCurb(bike);


        public void Tick(float dt, bool holding, bool canChange) {
            if (!holding) {
                Stop();
                _mustRelease = false;
                return;
            }

            if (!canChange) {
                Stop();
                return;
            }

            if (!IsChanging) {
                if (_mustRelease) {
                    return;
                }
                IsChanging = true;
            }

            Progress += dt / (IsWorn ? _tuning.TakeOffTime : _tuning.PutOnTime);
            if (Progress >= 1f) {
                IsWorn = !IsWorn;
                Stop();
                _mustRelease = true;
                Completed?.Invoke(IsWorn);
            }
        }

        /// <summary>Cuts a change short, keeping what is worn: letting go, moving off, or the run ending mid-change.</summary>
        public void Stop() {
            IsChanging = false;
            Progress = 0f;
        }
    }
}