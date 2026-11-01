using ItRained.Player;

namespace ItRained.Core {
    /// <summary>Lane space ↔ world X: lane 0 (curb) at +LaneWidth, lane 2 (outer) at −LaneWidth.</summary>
    public static class LaneLayout {
        public static float X(float lanePosition, BikeTuning bike) => bike.LaneWidth * (1f - lanePosition);
        
    }
}