using System;
using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>Per-level traffic mix; the density itself is LevelConfig.TrafficDensity.</summary>
    [Serializable]
    public sealed class TrafficSettings{
        [SerializeField, Range(0f, 1f), Tooltip("share of spawns that come from behind, faster than the player")] private float _behindShare = 0.25f;
        [SerializeField, Tooltip("spawn weights: motorbike, car, bus")] private float[] _mix = { 6f, 3f, 1f };

        public TrafficSettings() { }

        public TrafficSettings(float behindShare) {
            _behindShare = behindShare;
        }

        public float BehindShare => _behindShare;

        public float MixWeight(VehicleKind kind) => _mix[(int)kind];
    }
}