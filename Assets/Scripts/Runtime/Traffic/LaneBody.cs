namespace ItRained.Traffic {
    /// <summary>A vehicle's footprint in lane space: Z is its front, widths are in lanes.</summary>
    public readonly struct LaneBody {
        public LaneBody(float lanePosition, float z, float length, float width) {
            LanePosition = lanePosition;
            Z = z;
            Length = length;
            Width = width;
        }
        
        public float LanePosition { get; }
        public float Z { get; }
        public float Length { get; }
        public float Width { get; }
    }
}