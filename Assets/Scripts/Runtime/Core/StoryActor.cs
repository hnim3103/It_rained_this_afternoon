using UnityEngine;
using System;

namespace ItRained.Core {
    [Serializable]
    public struct StoryActor {
    [SerializeField] private GameObject _prefab;
    [SerializeField, Tooltip("m from the set's pivot (curb line centre, facade +Z)")] private Vector3 _position;
    [SerializeField, Tooltip("° turn; 180 faces the street")] private float _yaw;

    public StoryActor(GameObject prefab, Vector3 position, float yaw) { _prefab = prefab; _position = position; _yaw = yaw; }

    public GameObject Prefab => _prefab;
    public Vector3 Position => _position;
    public float Yaw => _yaw;
    }
}


