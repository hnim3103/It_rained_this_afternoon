namespace ItRained.Tests.Balance {
    /// <summary>One frame of a scripted rider's controls.</summary>
    public struct RiderInput {
        public bool Throttle;
        public bool Brake;
        public float Steer;             // −1 (toward the curb) … +1 (outward)
        public bool HoldRaincoat;
    }
}
