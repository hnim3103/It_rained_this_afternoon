using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>Crashes happen in lane space, not through PhysX (development plan §2.3).</summary>
    public static class TrafficCollision {
        public static bool Overlaps(LaneBody a, LaneBody b) => 
            Mathf.Abs(a.LanePosition - b.LanePosition) < (a.Width + b.Width) / 2f
            && a.Z - a.Length < b.Z
            && b.Z - b.Length < a.Z;
    }
}