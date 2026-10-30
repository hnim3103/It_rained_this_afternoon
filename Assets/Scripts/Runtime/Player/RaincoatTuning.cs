using System;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>Raincoat change times (GDD §5.3).</summary>
    [Serializable]
    public sealed class RaincoatTuning {
        [SerializeField, Min(0.1f), Tooltip("s of holding E")] private float _putOnTime = 4f;
        [SerializeField, Min(0.1f), Tooltip("s of holding E")] private float _takeOffTime = 2f;

        public float PutOnTime => _putOnTime;
        public float TakeOffTime => _takeOffTime;
    }
}
