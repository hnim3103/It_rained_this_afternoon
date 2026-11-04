namespace ItRained.Traffic {
    /// <summary>The next vehicle to spawn; Lane −1 means every lane was blocked, so nothing spawns.</summary>
    public struct SpawnOrder {
        public float Delay;
        public bool FromBehind;
        public int Lane;
        public float Z;
        public float Speed;
        public VehicleKind Kind;
    }
}