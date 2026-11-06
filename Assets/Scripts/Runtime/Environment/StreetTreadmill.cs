using System.Collections.Generic;
using ItRained.Core;
using UnityEngine;

namespace ItRained.Environment {
    /// <summary>Shows the street: pooled copies of the segment prefabs, placed where SegmentRecycler says, in SegmentSequence's order.</summary>
    public sealed class StreetTreadmill : MonoBehaviour {
        // Any four pieces in a row show a segment at most twice (SegmentSequence), so two copies each are enough
        // while RoadTuning keeps four segments alive.
        private const int CopiesPerKind = 2;

        [SerializeField, Tooltip("SegmentA–D")] private Transform[] _segmentPrefabs;
        [SerializeField, Tooltip("SegmentEnd; leaves a gap on the curb side for the destination set")] private Transform _endSegmentPrefab;

        private readonly List<Transform> _shown = new List<Transform>();
        private Transform[][] _copies;
        private int[] _used;
        private SegmentRecycler _recycler;
        private SegmentSequence _sequence;
        private float _length;
        private Transform _endCopy;
        private float _endStart;

        internal IReadOnlyList<Transform> Shown => _shown;   // tests

        public void Begin(RoadTuning road, int seed, float endZ) {
            if (_copies == null) {
                _copies = new Transform[_segmentPrefabs.Length][];
                _used = new int[_segmentPrefabs.Length];
                for (int kind = 0; kind < _segmentPrefabs.Length; kind++) {
                    _copies[kind] = new Transform[CopiesPerKind];
                    for (int c = 0; c < CopiesPerKind; c++) {
                        _copies[kind][c] = Instantiate(_segmentPrefabs[kind], transform);
                    }
                }
            }
            if (_endCopy == null) {
                _endCopy = Instantiate(_endSegmentPrefab, transform);
            }
            _endStart = Mathf.Floor(endZ / road.SegmentLength) * road.SegmentLength;
            _length = road.SegmentLength;
            _recycler = new SegmentRecycler(road.SegmentCount, road.SegmentLength);
            _sequence = new SegmentSequence(_segmentPrefabs.Length, seed);
            Place();
        }

        public void Follow(float playerZ) {
            if (_recycler.Update(playerZ)) {
                Place();
            }
        }

        private void Place() {
            _shown.Clear();
            System.Array.Clear(_used, 0, _used.Length);
            foreach (float z in _recycler.Positions) {
                if (Mathf.Approximately(z, _endStart)) {
                    _endCopy.localPosition = new Vector3(0f, 0f, z);
                    _shown.Add(_endCopy);
                    continue;
                }
                int kind = _sequence.At(Mathf.RoundToInt(z / _length));
                Transform copy = _copies[kind][_used[kind]++];
                copy.localPosition = new Vector3(0f, 0f, z);
                _shown.Add(copy);
            }
            _endCopy.gameObject.SetActive(_shown.Contains(_endCopy));
            foreach (Transform[] kind in _copies) {
                foreach (Transform copy in kind) {
                    bool shown = _shown.Contains(copy);
                    if (copy.gameObject.activeSelf != shown) {
                        copy.gameObject.SetActive(shown);
                    }
                }
            }
        }
    }
}
