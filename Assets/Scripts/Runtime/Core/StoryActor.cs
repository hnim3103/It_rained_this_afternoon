using System;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>One character standing at a set, in the set's space.</summary>
    [Serializable]
    public struct StoryActor {
        [SerializeField] private GameObject _prefab;
        [SerializeField, Tooltip("shown over their lines")] private string _name;
        [SerializeField, Tooltip("m from the set's pivot (curb line centre, facade +Z)")] private Vector3 _position;
        [SerializeField, Tooltip("° turn; 0 faces the street")] private float _yaw;
        [SerializeField, Tooltip("arrives on the bike behind Minh (Lan, level 7), then takes their place")] private bool _ridesWithMinh;

        public StoryActor(GameObject prefab, string name, Vector3 position, float yaw, bool ridesWithMinh = false) {
            _prefab = prefab;
            _name = name;
            _position = position;
            _yaw = yaw;
            _ridesWithMinh = ridesWithMinh;
        }

        public GameObject Prefab => _prefab;
        public string Name => _name;
        public Vector3 Position => _position;
        public float Yaw => _yaw;
        public bool RidesWithMinh => _ridesWithMinh;
    }
}
