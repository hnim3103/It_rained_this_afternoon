using UnityEngine;

namespace ItRained.Core {
    /// <summary>Every pose the arrival scenes use, by name (Data/Story/PoseLibrary.asset, seeded by StorySeeder).</summary>
    [CreateAssetMenu(menuName = "It Rained/Pose Library", fileName = "PoseLibrary")]
    public sealed class PoseLibrary : ScriptableObject {
        public const string Seated = "Seated";   // Minh on the bike
        public const string Walking = "Walking"; // Minh walking into the office

        [SerializeField] private CharacterPose[] _poses = new CharacterPose[0];

        /// <summary>The pose with this name; null for an unknown or empty name (the rest pose).</summary>
        public CharacterPose Find(string name) {
            if (string.IsNullOrEmpty(name)) {
                return null;
            }
            foreach (CharacterPose pose in _poses) {
                if (pose.Name == name) {
                    return pose;
                }
            }
            return null;
        }

        internal void Configure(CharacterPose[] poses) => _poses = poses;
    }
}
