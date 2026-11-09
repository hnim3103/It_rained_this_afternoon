using System;
using System.Collections.Generic;
using System.Linq;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>
    /// A named pose for the 11-part story characters: joint angles, loops over them (a tapping foot, a cigarette to the
    /// mouth), and an optional prop held at a joint. Joints it does not name stay at rest.
    /// </summary>
    [Serializable]
    public sealed class CharacterPose {
        [SerializeField] private string _name = "";
        [SerializeField] private JointAngle[] _angles = new JointAngle[0];
        [SerializeField] private PoseLoop[] _loops = new PoseLoop[0];
        [SerializeField, Tooltip("held in the hand, or none")] private GameObject _prop;
        [SerializeField] private string _propJoint = "";
        [SerializeField, Tooltip("in the joint's space")] private Vector3 _propPosition;
        [SerializeField] private Vector3 _propEuler;

        public CharacterPose(string name, JointAngle[] angles, PoseLoop[] loops,
            GameObject prop = null, string propJoint = "", Vector3 propPosition = default, Vector3 propEuler = default) {
            _name = name;
            _angles = angles;
            _loops = loops;
            _prop = prop;
            _propJoint = propJoint;
            _propPosition = propPosition;
            _propEuler = propEuler;
        }

        public string Name => _name;
        public GameObject Prop => _prop;
        public string PropJoint => _propJoint;
        public Vector3 PropPosition => _propPosition;
        public Vector3 PropEuler => _propEuler;

        public IEnumerable<string> Joints =>
            _angles.Select(a => a.Joint).Concat(_loops.SelectMany(l => l.Angles).Select(a => a.Joint)).Distinct();

        /// <summary>The joint's Euler angles at a time; amount 0..1 blends from rest (Minh getting off the bike).</summary>
        public Vector3 Angle(string joint, float time, float amount) {
            Vector3 angle = Vector3.zero;
            foreach (JointAngle set in _angles) {
                if (set.Joint == joint) {
                    angle = set.Euler;
                }
            }
            foreach (PoseLoop loop in _loops) {
                foreach (JointAngle swing in loop.Angles) {
                    if (swing.Joint == joint) {
                        angle = Vector3.Lerp(angle, swing.Euler, loop.Swing(time));
                    }
                }
            }
            return angle * amount;
        }
    }
}
