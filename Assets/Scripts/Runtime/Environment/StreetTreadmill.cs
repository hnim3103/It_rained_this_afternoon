using ItRained.Core;
using UnityEngine;

namespace ItRained.Environment {
    /// <summary>Spawns the segment prefabs once and moves them where SegmentRecycler says.</summary>
    public sealed class StreetTreadmill : MonoBehaviour {
        [SerializeField] private Transform _segmentPrefab;

        private Transform[] _segments;
        private SegmentRecycler _recycler;

        public void Begin(RoadTuning road) {
            if (_segments == null) {
                _segments = new Transform[road.SegmentCount];
                for (int i = 0; i < _segments.Length; i++) {
                    _segments[i] = Instantiate(_segmentPrefab, transform);
                }
            }
            _recycler = new SegmentRecycler(road.SegmentCount, road.SegmentLength);
            Place();
        }

        public void Follow(float playerZ) {
            if (_recycler.Update(playerZ)) {
                Place();
            }
        }

        private void Place() {
            for (int i = 0; i < _segments.Length; i++) {
                _segments[i].localPosition = new Vector3(0f, 0f, _recycler.Positions[i]);
            }
        }
    }
}