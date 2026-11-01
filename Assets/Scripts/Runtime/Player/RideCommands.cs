namespace ItRained.Player {
    /// <summary>One frame of rider intent, read once per frame by GameManager.</summary>
    public struct RideCommands {
        public bool Throttle;
        public bool Brake;
        public float Steer; // +1 outward (A, ←), −1 toward the curb (D, →), 0 straight; held, not pressed
        public bool HoldRaincoat;
    }
}