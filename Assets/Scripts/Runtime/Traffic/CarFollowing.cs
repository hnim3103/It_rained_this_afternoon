using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>How fast a vehicle drives behind a leader in its lane.</summary>
    public static class CarFollowing {
        public static float Speed(float desired, float gap, float leaderSpeed, float followGap, float stopGap) {
            if (gap >= 2f * followGap) {
                  return desired;  
            }
            if (gap <= stopGap) {
                return 0f;
            }
            float target = gap >= followGap
                ? Mathf.Lerp(leaderSpeed, desired, (gap - followGap) / followGap) // easing back up to its own speed
                : leaderSpeed * (gap - stopGap) / (followGap - stopGap); // too close: drop below the leader
            return Mathf.Min(desired, target);
        }
    }
}
