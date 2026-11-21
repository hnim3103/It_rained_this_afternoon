using System.Collections.Generic;
using System.Linq;
using ItRained.Core;
using UnityEngine;

namespace ItRained.Environment {
    /// <summary>
    /// Shows the street: pooled copies of the level's segment prefabs, placed where SegmentRecycler says, in
    /// SegmentSequence's order.
    /// </summary>
    public sealed class StreetTreadmill : MonoBehaviour {
        [SerializeField, Tooltip("SegmentA–D: the street of a level whose story names none")] private Transform[] _segmentPrefabs;
        [SerializeField, Tooltip("SegmentEnd; leaves a gap on the curb side for the destination set")] private Transform _endSegmentPrefab;

        private readonly List<Transform> _shown = new List<Transform>();
        private Transform[][] _copies;
        private IReadOnlyList<Transform> _pooled;   // the prefabs _copies were made from
        private int[] _used;
        private SegmentRecycler _recycler;
        private SegmentSequence _sequence;
        private float _length;
        private Transform _endCopy;
        private float _endStart;

        internal IReadOnlyList<Transform> Shown => _shown;   // tests

        /// <param name="segments">the level's own street (LevelStory.StreetSegments); none = the scene's segments</param>
        public void Begin(RoadTuning road, int seed, float endZ, IReadOnlyList<Transform> segments = null) {
            if (segments == null || segments.Count == 0) {
                segments = _segmentPrefabs;
            }
            int copiesPerKind = CopiesPerKind(segments.Count, road.SegmentCount);
            if (_pooled == null || !_pooled.SequenceEqual(segments) || _copies[0].Length != copiesPerKind) {
                if (_copies != null) {   // the last level's street
                    foreach (Transform copy in _copies.SelectMany(kind => kind)) {
                        copy.gameObject.SetActive(false);   // Destroy waits for the end of the frame
                        Destroy(copy.gameObject);
                    }
                }
                _pooled = segments.ToArray();
                _copies = new Transform[segments.Count][];
                _used = new int[segments.Count];
                for (int kind = 0; kind < segments.Count; kind++) {
                    _copies[kind] = new Transform[copiesPerKind];
                    for (int c = 0; c < copiesPerKind; c++) {
                        _copies[kind][c] = Instantiate(segments[kind], transform);
                    }
                }
            }
            if (_endCopy == null) {
                _endCopy = Instantiate(_endSegmentPrefab, transform);
            }
            _endStart = Mathf.Floor(endZ / road.SegmentLength) * road.SegmentLength;
            _length = road.SegmentLength;
            _recycler = new SegmentRecycler(road.SegmentCount, road.SegmentLength);
            _sequence = new SegmentSequence(_copies.Length, seed);
            Place();
        }

        /// <summary>
        /// Copies of each kind the street can show at once. SegmentSequence shows every kind once per block of
        /// `kinds` pieces, so `shown` pieces in a row hold a kind once per block they touch.
        /// </summary>
        internal static int CopiesPerKind(int kinds, int shown) => (kinds - 1 + shown + kinds - 1) / kinds;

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
