namespace ItRained.Traffic {
    /// <summary>One vehicle on the road; TrafficFlow moves it, TrafficVehicle shows it.</summary>
    public sealed class Vehicle {
        internal Vehicle(VehicleType type, int lane, float z, float speed, float cutInWait, int look) {
            Type = type;
            LanePosition = lane;
            TargetLane = lane;
            Z = z;
            Speed = speed;
            DesiredSpeed = speed;
            CutInWait = cutInWait;
            Look = look;
        }

        public VehicleType Type { get; }
        public VehicleKind Kind => Type.Kind;
        public float LanePosition { get; internal set; }
        public int TargetLane { get; internal set; }
        public float Z { get; internal set; } // front
        public float Speed { get; internal set; }
        public float DesiredSpeed { get; }
        public LaneBody Body => new LaneBody(LanePosition, Z, Type.Length, Type.Width);
        public int Look { get; }
        public bool Coated { get; internal set; }   // wears a poncho: came along in the rain, or put one on at the curb
        public float Heading { get; internal set; }   // ° the vehicle turns while changing lane; + toward the higher lane, as for the player

        internal float CutInWait { get; set; }
        internal float HornWait { get; set; }
        internal bool IsChangingLane => LanePosition != TargetLane;
        internal float ChangeFrom { get; set; }       // the lane position the change started from
        internal float ChangeProgress { get; set; }   // 0..1 through the change
        internal float CurbStop { get; set; }         // s still to stand at the curb; > 0 while pulling over or stopped
        internal bool Rejoining { get; set; }         // pulling away from the curb
        internal float SpeedCap { get; set; } = float.PositiveInfinity;
        internal bool PulledOver => CurbStop > 0f || Rejoining;
    }
}