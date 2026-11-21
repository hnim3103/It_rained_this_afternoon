using System.Collections.Generic;
using ItRained.Core;
using ItRained.Weather;
using UnityEngine;

namespace ItRained.Environment {
    /// <summary>
    /// Shows the SidewalkCrowd: pooled rain-only people at the Shelter spots StreetSegmentBuilder bakes into each
    /// segment. A segment's crowd is set when it comes into view far ahead, so nobody pops in or out on screen.
    /// </summary>
    public sealed class SidewalkLife : MonoBehaviour {
        private const string ShelterChild = "Shelter";
        private const float FaceTheRoad = -90f;   // the figures face +Z; the road lies toward −X

        [SerializeField] private StreetTreadmill _street;
        [SerializeField, Tooltip("the rain-only people (RawAssets/People/build_people.py)")] private Mesh[] _figures;
        [SerializeField, Tooltip("Palette.mat, so NightLights swaps it with the street's")] private Material _material;

        private Transform[] _people;
        private MeshFilter[] _meshes;
        private SidewalkCrowd _crowd;
        private float[] _starts;
        private WeatherLevel[] _weather;
        private int[] _spots;
        private Transform[] _shelters;

        internal int Created => _people.Length;   // tests
        internal SidewalkCrowd Crowd => _crowd;
        internal IReadOnlyList<Transform> People => _people;

        /// <summary>Call after the street's Begin; the first call makes every figure.</summary>
        public void Begin(StreetLifeTuning tuning, RoadTuning road, int seed) {
            if (_people == null) {
                int layer = LayerMask.NameToLayer("Decoration");
                _people = new Transform[tuning.MaxFigures];
                _meshes = new MeshFilter[tuning.MaxFigures];
                for (int i = 0; i < _people.Length; i++) {
                    var person = new GameObject("Sheltering") { layer = layer };
                    person.transform.SetParent(transform, false);
                    _meshes[i] = person.AddComponent<MeshFilter>();
                    person.AddComponent<MeshRenderer>().sharedMaterial = _material;
                    person.SetActive(false);
                    _people[i] = person.transform;
                }
            }
            _crowd = new SidewalkCrowd(tuning, seed, _figures.Length, road.SegmentLength);
            int slots = _street.Shown.Count;
            if (_starts == null || _starts.Length != slots) {
                _starts = new float[slots];
                _weather = new WeatherLevel[slots];
                _spots = new int[slots];
                _shelters = new Transform[slots];
            }
            for (int i = 0; i < slots; i++) {
                _starts[i] = float.NaN;   // every segment counts as new: the first Apply places them all
            }
        }

        /// <summary>After the street's Follow: a segment that moved takes the weather of now.</summary>
        public void Apply(WeatherLevel weather) {
            IReadOnlyList<Transform> shown = _street.Shown;
            bool moved = false;
            for (int i = 0; i < _starts.Length; i++) {
                float z = shown[i].localPosition.z;
                if (z == _starts[i]) {
                    continue;
                }
                _starts[i] = z;
                _weather[i] = weather;
                moved = true;
            }
            if (!moved) {
                return;
            }
            for (int i = 0; i < _starts.Length; i++) {   // all of them: the treadmill may swap copies of a kind between places
                _shelters[i] = shown[i].Find(ShelterChild);   // missing on a segment built before the shelters
                _spots[i] = _shelters[i] != null ? _shelters[i].childCount : 0;
            }
            _crowd.Fill(_starts, _weather, _spots);
            for (int i = 0; i < _people.Length; i++) {
                bool standing = i < _crowd.Count;
                if (standing) {
                    SidewalkCrowd.Figure figure = _crowd.Figures[i];
                    _people[i].SetPositionAndRotation(_shelters[figure.Slot].GetChild(figure.Spot).position,
                        Quaternion.Euler(0f, FaceTheRoad + figure.Yaw, 0f));
                    _meshes[i].sharedMesh = _figures[figure.Kind];
                }
                if (_people[i].gameObject.activeSelf != standing) {
                    _people[i].gameObject.SetActive(standing);
                }
            }
        }
    }
}
