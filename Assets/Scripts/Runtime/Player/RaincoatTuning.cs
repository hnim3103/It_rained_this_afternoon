using System;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>Raincoat change times (GDD §5.3).</summary>
    [Serializable]
    public sealed class RaincoatTuning {
        [SerializeField, Min(0.1f), Tooltip("s of holding E")] private float _putOnTime = 4f;
        [SerializeField, Min(0.1f), Tooltip("s of holding E")] private float _takeOffTime = 2f;
        [SerializeField, Min(0f), Tooltip("m from the bike's side to the curb where the raincoat can be changed")] private float _curbReach = 0.75f;
        public float CurbReach => _curbReach;

        public float PutOnTime => _putOnTime;
        public float TakeOffTime => _takeOffTime;
    }
}
