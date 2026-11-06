using System;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>Street layout numbers; the lanes themselves come from BikeTuning.</summary>
    [Serializable]
    public sealed class RoadTuning {
        [SerializeField, Tooltip("m; world X of the curb edge, right of lane 0")] private float _curbX = 4.6f;
        [SerializeField, Min(1), Tooltip("street segments kept alive: one behind the player for the mirrors, the rest ahead")] private int _segmentCount = 5;
        [SerializeField, Min(1f), Tooltip("m")] private float _segmentLength = 50f;
        [SerializeField, Tooltip("m; world X of the house fronts, the back edge of the sidewalk")] private float _facadeX = 8f;

        public float CurbX => _curbX;
        public int SegmentCount => _segmentCount;
        public float SegmentLength => _segmentLength;
        public float FacadeX => _facadeX;
    }
}