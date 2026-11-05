using UnityEngine;

namespace ItRained.UI {
    /// <summary>Behind the title menu: the camera glides slowly down the street and loops before it runs out of road.</summary>
    public sealed class MenuBackdrop : MonoBehaviour {
        [SerializeField, Min(0f), Tooltip("m/s")] private float _speed = 2f;
        [SerializeField, Min(1f), Tooltip("m travelled before looping back")] private float _loop = 100f;

        private Vector3 _start;

        private void Awake() => _start = transform.position;

        private void Update() {
            float z = Mathf.Repeat(Time.time * _speed, _loop);
            transform.position = _start + Vector3.forward * z;
        }
    }
}
