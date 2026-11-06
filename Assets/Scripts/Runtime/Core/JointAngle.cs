using System;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>One joint's local rotation in a pose, by the part's name in the character prefab ("Head", "ForearmR"…).</summary>
    [Serializable]
    public struct JointAngle {
        [SerializeField] private string _joint;
        [SerializeField, Tooltip("° local Euler angles; X − swings a limb forward")] private Vector3 _euler;

        public JointAngle(string joint, Vector3 euler) {
            _joint = joint;
            _euler = euler;
        }

        public string Joint => _joint;
        public Vector3 Euler => _euler;
    }
}
