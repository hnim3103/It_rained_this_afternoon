using UnityEngine;

namespace ItRained.Environment {
    /// <summary>
    /// Which street segment each piece of road shows: a seeded shuffle of all kinds per block of `kinds` pieces, and
    /// never the same kind twice in a row. Pure in the piece number, so asking in any order gives the same street.
    /// </summary>
    public sealed class SegmentSequence {
        private readonly int _kinds;
        private readonly int _seed;
        private readonly int[] _order;
        private readonly int[] _previous;

        public SegmentSequence(int kinds, int seed) {
            Debug.Assert(kinds >= 3, "the junction fix swaps the first two, so the last kind must stay put");
            _kinds = kinds;
            _seed = seed;
            _order = new int[kinds];
            _previous = new int[kinds];
        }

        public int At(int piece) {
            int block = Mathf.FloorToInt((float)piece / _kinds);
            Shuffle(block, _order);
            if (block > 0) {
                Shuffle(block - 1, _previous); // its last kind never moves, so its own fix does not matter
                if (_order[0] == _previous[_kinds - 1]) {
                    (_order[0], _order[1]) = (_order[1], _order[0]);
                }
            }
            return _order[piece - block * _kinds];
        }

        private void Shuffle(int block, int[] into) {
            var random = new System.Random(unchecked(_seed * 73856093 ^ block * 19349663));
            for (int i = 0; i < _kinds; i++) {
                into[i] = i;
            }
            for (int i = _kinds - 1; i > 0; i--) { // Fisher-Yates
                int j = random.Next(i + 1);
                (into[i], into[j]) = (into[j], into[i]);
            }
        }
    }
}