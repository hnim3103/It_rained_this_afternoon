using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>
    /// White streaks at the edges of the view near the top speed: still world-space particles emitted by hand in a ring
    /// ahead of the eye, stretched by the camera's own speed, so they rush past and point at the vanishing point.
    /// </summary>
    public sealed class SpeedLines : MonoBehaviour {
        [SerializeField] private CameraTuning _tuning;
        [SerializeField] private ParticleSystem _particles;
        [SerializeField, Tooltip("the rider's eye")] private Transform _eye;

        private void Awake() {
            ParticleSystem.MainModule main = _particles.main;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            var renderer = _particles.GetComponent<ParticleSystemRenderer>();
            renderer.renderMode = ParticleSystemRenderMode.Stretch;
            renderer.cameraVelocityScale = _tuning.SpeedLineStretch;
            renderer.velocityScale = 0f;
            renderer.lengthScale = 1f;
        }

        /// <param name="dt">0 while paused or filming the arrival: no new lines</param>
        public void Apply(float dt, float speed, float maxSpeed) {
            int count = Mathf.FloorToInt(CameraFeel.SpeedLineRate(speed, maxSpeed, _tuning) * dt + Random.value);   // the fraction by chance
            if (dt <= 0f || count == 0) {
                return;
            }
            var emit = new ParticleSystem.EmitParams {
                velocity = Vector3.zero,
                startLifetime = _tuning.SpeedLineLife,
                startColor = new Color(1f, 1f, 1f, _tuning.SpeedLineAlpha),
                startSize = 0.04f,
            };
            for (int i = 0; i < count; i++) {
                float angle = Random.value * Mathf.PI * 2f;
                float radius = Random.Range(_tuning.SpeedLineRadius.Min, _tuning.SpeedLineRadius.Max);
                var local = new Vector3(Mathf.Cos(angle) * radius, Mathf.Sin(angle) * radius * 0.6f, _tuning.SpeedLineAhead);   // flattened: the screen is wide
                emit.position = _eye.position + Quaternion.Euler(0f, _eye.eulerAngles.y, 0f) * local;
                _particles.Emit(emit, 1);
            }
        }
    }
}
