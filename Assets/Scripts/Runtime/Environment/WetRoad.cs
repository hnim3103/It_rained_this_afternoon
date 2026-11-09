using System.Collections.Generic;
using UnityEngine;

namespace ItRained.Environment {
    /// <summary>
    /// Makes the street's Road meshes look wet: on first use they get runtime copies of their materials (shared between
    /// segments, so batching holds and the assets on disk never change), whose smoothness and colour follow the wetness.
    /// </summary>
    public sealed class WetRoad : MonoBehaviour {
        private static readonly int Smoothness = Shader.PropertyToID("_Smoothness");
        private static readonly int BaseColor = Shader.PropertyToID("_BaseColor");
        private const string RoadPart = "Road";   // StreetSegmentBuilder's road mesh

        private readonly Dictionary<Material, Material> _copies = new Dictionary<Material, Material>();
        private readonly List<(Material Copy, float Smoothness, Color Color)> _dry = new List<(Material, float, Color)>();
        private float _shown = -1f;
        private bool _takenOver;

        internal IReadOnlyCollection<Material> Materials => _copies.Values;   // tests

        /// <param name="wetness">0 dry, 1 soaked</param>
        /// <param name="wetSmoothness">smoothness when soaked</param>
        /// <param name="wetDarken">× the colour when soaked</param>
        public void Apply(float wetness, float wetSmoothness, float wetDarken) {
            if (!_takenOver) {
                _takenOver = true;   // the treadmill makes all its segments in its first Begin, before this runs
                TakeOver();
            }
            if (Mathf.Approximately(wetness, _shown)) {
                return;
            }
            _shown = wetness;
            foreach ((Material copy, float smoothness, Color color) in _dry) {
                copy.SetFloat(Smoothness, Mathf.Lerp(smoothness, Mathf.Max(smoothness, wetSmoothness), wetness));
                Color wet = color * Mathf.Lerp(1f, wetDarken, wetness);
                wet.a = color.a;
                copy.SetColor(BaseColor, wet);
            }
        }

        /// <summary>Gives every Road mesh under the street the shared copies.</summary>
        private void TakeOver() {
            foreach (MeshRenderer road in GetComponentsInChildren<MeshRenderer>(true)) {
                if (road.name != RoadPart) {
                    continue;
                }
                Material[] materials = road.sharedMaterials;
                bool changed = false;
                for (int i = 0; i < materials.Length; i++) {
                    Material original = materials[i];
                    if (original == null || _copies.ContainsValue(original) || !original.HasProperty(Smoothness)) {
                        continue;
                    }
                    if (!_copies.TryGetValue(original, out Material copy)) {
                        copy = new Material(original) { name = original.name + " (wet)" };
                        _copies.Add(original, copy);
                        _dry.Add((copy, original.GetFloat(Smoothness), original.GetColor(BaseColor)));
                    }
                    materials[i] = copy;
                    changed = true;
                }
                if (changed) {
                    road.sharedMaterials = materials;
                }
            }
        }

        private void OnDestroy() {
            foreach (Material copy in _copies.Values) {
                Destroy(copy);
            }
        }
    }
}
