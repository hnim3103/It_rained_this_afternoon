using System;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>A movement repeated over a pose: its joints swing from the pose to these angles and back, once per period.</summary>
    [Serializable]
    public sealed class PoseLoop {
        [SerializeField] private JointAngle[] _angles = new JointAngle[0];
        [SerializeField, Min(0.05f), Tooltip("s for one swing there and back")] private float _period = 1f;

        public PoseLoop(JointAngle[] angles, float period) {
            _angles = angles;
            _period = period;
        }

        public JointAngle[] Angles => _angles;
        public float Period => _period;

        /// <summary>0 at rest, 1 at the far end, eased: half a period out, half back.</summary>
        public float Swing(float time) => 0.5f - 0.5f * Mathf.Cos(time / _period * 2f * Mathf.PI);
    }
}
