using UnityEngine.UIElements;

namespace ItRained.Core {
    /// <summary>Intro → countdown → playing ⇄ paused → result; Tick returns how much game time this frame runs.</summary>
    public sealed class SessionFlow {
        private readonly SessionTuning _session;
        
        public SessionFlow(SessionTuning session) {
            _session = session;
        }

        public SessionState State { get; private set; } = SessionState.Intro;
        public float CountdownLeft { get; private set; }
        
        public void Start() {
         if (State == SessionState.Intro) {
                BeginCountdown();
            }   
        }

        public void Restart() => BeginCountdown();

        public void TogglePause() {
            if (State == SessionState.Playing) {
                State = SessionState.Paused;
            }
            else if (State == SessionState.Paused) {
                State = SessionState.Playing;
            }
        }

        public void Arrive() {
            if (State == SessionState.Playing) {
                State = SessionState.Arriving;
            }
        }

        public void Finish() {
            if (State == SessionState.Playing || State == SessionState.Arriving) {
                State = SessionState.Result;
            }
        }

        public float Tick(float dt) {
            if (State == SessionState.Countdown) {
                CountdownLeft -= dt;
                if (CountdownLeft > 0f) {
                    return 0f;
                }
                State = SessionState.Playing;
                float overflow = -CountdownLeft; // only the time after the countdown ends is played
                CountdownLeft = 0f;
                return overflow;
            }
            return State == SessionState.Playing || State == SessionState.Arriving ? dt : 0f;
        }

        private void BeginCountdown() {
            State = SessionState.Countdown;
            CountdownLeft = _session.CountdownTime;
        }
    }
}