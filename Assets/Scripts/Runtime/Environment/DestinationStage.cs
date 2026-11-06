using System.Collections.Generic;
using ItRained.Core;
using UnityEngine;

namespace ItRained.Environment {
    /// <summary>Stands the level's destination set and its people at the curb where the bike parks.</summary>
    public sealed class DestinationStage : MonoBehaviour {
        private const float SetYaw = -90f; // sets face +Z; turned, they face the road (-X) from the curb side

        private readonly List<Transform> _cast = new List<Transform>();

        internal Transform Set { get; private set; } // tests
        internal IReadOnlyList<Transform> Cast => _cast; // tests

        public void Show(LevelStory story, float facadeX, float z) {
            if (Set != null) {
                Destroy(Set.gameObject);
            }
            Set = null;
            _cast.Clear();
            if (story == null || story.Destination == null) {
                return;
            }
            Set = Instantiate(story.Destination, new Vector3(facadeX, 0f, z), Quaternion.Euler(0f, SetYaw, 0f), transform).transform;
            foreach (StoryActor actor in story.Cast) {
                Transform person = Instantiate(actor.Prefab, Set).transform;
                person.localPosition = actor.Position;
                person.localRotation = Quaternion.Euler(0f, actor.Yaw, 0f);
                _cast.Add(person);
            }
        }
    }
}