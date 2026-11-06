using ItRained.Core;
using UnityEngine;

namespace ItRained.Weather {
    /// <summary>
    /// The sky's clouds: a fixed set of slots spread ahead of and beside the player, drifting slowly toward them.
    /// CloudCover decides which slots show for the darkness; WeatherLook gives the colour, so they thicken and
    /// darken as a storm rolls in and thin out as the clouds linger after the rain.
    /// </summary>
    public sealed class CloudLayer : MonoBehaviour {
        private static readonly int BaseColor = Shader.PropertyToID("_BaseColor");

        [SerializeField] private WeatherLook _look;
        [SerializeField] private Material _material;
        [SerializeField, Tooltip("fair-weather puff meshes")] private Mesh[] _puffs;
        [SerializeField, Tooltip("wide flat bank meshes")] private Mesh[] _banks;
        [SerializeField, Tooltip("tall storm cloud meshes")] private Mesh[] _storms;

        private Transform[] _clouds;
        private Vector3[] _homes;       // x and y fixed; z = position along the span before drift
        private float[] _sizes;
        private CloudCover _cover;
        private Material _instance;
        private float _drift;
        private Color _tint = Color.white;

        /// <summary>Tint multiplies the cloud colour for the level's light (TimeOfDay.SkyTint).</summary>
        public void Begin(int seed, Color tint) {
            _tint = tint;
            if (_instance == null) {
                _instance = new Material(_material);   // a copy, so the material asset never changes
            }
            _cover = new CloudCover(_look.CloudCount, _look.ClearCloudCover, _look.CloudFade);
            if (_clouds == null) {
                Build();
            }
            var random = new System.Random(seed);
            for (int i = 0; i < _clouds.Length; i++) {
                float side = random.Next(2) == 0 ? -1f : 1f;
                _homes[i] = new Vector3(side * _look.CloudSideDistance.Roll(random), _look.CloudHeight.Roll(random),
                    (float)random.NextDouble() * _look.CloudSpan);
                _sizes[i] = _look.CloudSize.Roll(random);
                _clouds[i].GetComponent<MeshFilter>().sharedMesh = Pick(_cover.Kind(i), random);
                _clouds[i].localRotation = Quaternion.Euler(0f, (float)random.NextDouble() * 360f, 0f);
            }
            _drift = 0f;
        }

        public void Apply(WeatherMachine machine, float playerZ, float dt) {
            _drift += _look.CloudDrift * dt;
            float span = _look.CloudSpan;
            float behind = span * 0.2f;   // a few clouds stay behind for the mirrors
            float darkness = machine.Darkness;
            _instance.SetColor(BaseColor, _look.Evaluate(darkness, machine.Level).CloudColor * _tint);
            for (int i = 0; i < _clouds.Length; i++) {
                float scale = _cover.Scale(i, darkness);
                bool shown = scale > 0.01f;
                if (_clouds[i].gameObject.activeSelf != shown) {
                    _clouds[i].gameObject.SetActive(shown);
                }
                if (!shown) {
                    continue;
                }
                Vector3 home = _homes[i];
                float z = Mathf.Repeat(home.z - _drift, span) - behind;
                _clouds[i].position = new Vector3(home.x, home.y, playerZ + z);
                _clouds[i].localScale = Vector3.one * (scale * _sizes[i]);
            }
        }

        private void Build() {
            _clouds = new Transform[_look.CloudCount];
            _homes = new Vector3[_clouds.Length];
            _sizes = new float[_clouds.Length];
            for (int i = 0; i < _clouds.Length; i++) {
                var cloud = new GameObject($"Cloud{i:00}", typeof(MeshFilter), typeof(MeshRenderer));
                cloud.transform.SetParent(transform, false);
                var renderer = cloud.GetComponent<MeshRenderer>();
                renderer.sharedMaterial = _instance;
                renderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
                renderer.receiveShadows = false;
                _clouds[i] = cloud.transform;
            }
        }

        private Mesh Pick(CloudKind kind, System.Random random) {
            Mesh[] meshes = kind == CloudKind.Puff ? _puffs : kind == CloudKind.Bank ? _banks : _storms;
            return meshes[random.Next(meshes.Length)];
        }

        private void OnDestroy() {
            if (_instance != null) {
                Destroy(_instance);
            }
        }
    }
}
