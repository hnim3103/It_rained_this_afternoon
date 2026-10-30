using System;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>A min-max range rolled with a seeded System.Random.</summary>
    [Serializable]
    public struct FloatRange {
        [SerializeField] private float _min;
        [SerializeField] private float _max;
        
        public FloatRange(float min, float max) {
            _min = min;
            _max = max;
        }

        public float Min => _min;
        public float Max => _max;

        public float Roll(System.Random random) => _min + (float)random.NextDouble() * (_max - _min);
    }
}