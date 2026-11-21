using ItRained.Weather;
using UnityEngine;

namespace ItRained.Environment {
    /// <summary>
    /// Who shelters where along the shown street: each segment takes a share of its shelter spots for the weather it
    /// came into view in, the same spots for the same seed and segment, up to a fixed number of figures.
    /// </summary>
    public sealed class SidewalkCrowd {
        private readonly StreetLifeTuning _tuning;
        private readonly int _seed;
        private readonly int _kinds;
        private readonly float _length;

        public SidewalkCrowd(StreetLifeTuning tuning, int seed, int kinds, float segmentLength) {
            _tuning = tuning;
            _seed = seed;
            _kinds = kinds;
            _length = segmentLength;
            Figures = new Figure[tuning.MaxFigures];
        }

        public Figure[] Figures { get; }   // the first Count are standing
        public int Count { get; private set; }

        /// <summary>
        /// Slots in any order: a segment's start z, the weather it came into view in, its number of shelter spots.
        /// Fills from the rearmost segment forward, so a full crowd only ever leaves the newest segment, far ahead, short.
        /// </summary>
        public void Fill(float[] starts, WeatherLevel[] weather, int[] spots) {
            Count = 0;
            float after = float.NegativeInfinity;
            for (int n = 0; n < starts.Length; n++) {
                int slot = -1;
                for (int i = 0; i < starts.Length; i++) {
                    if (starts[i] > after && (slot < 0 || starts[i] < starts[slot])) {
                        slot = i;
                    }
                }
                if (slot < 0) {
                    return;
                }
                after = starts[slot];
                int segment = Mathf.RoundToInt(starts[slot] / _length);
                float share = _tuning.Share(weather[slot]);
                for (int spot = 0; spot < spots[slot] && Count < Figures.Length; spot++) {
                    if (Roll(segment, spot, 0) >= share) {   // one roll per spot: a drizzle's people stay as the rain grows
                        continue;
                    }
                    Figures[Count++] = new Figure {
                        Slot = slot,
                        Spot = spot,
                        Kind = (int)(Roll(segment, spot, 1) * _kinds),
                        Yaw = (Roll(segment, spot, 2) * 2f - 1f) * _tuning.YawJitter,
                    };
                }
            }
        }

        // A hash rather than System.Random: no allocation, and any spot's roll without drawing the ones before it.
        private float Roll(int segment, int spot, int salt) {
            uint h = (uint)_seed * 0x9E3779B1u ^ (uint)segment * 0x85EBCA77u ^ (uint)spot * 0xC2B2AE3Du ^ (uint)salt * 0x27D4EB2Fu;
            h ^= h >> 15;
            h *= 0x2C1B3C6Du;
            h ^= h >> 12;
            h *= 0x297A2D39u;
            h ^= h >> 15;
            return (h >> 8) / 16777216f;   // 24 bits: [0, 1)
        }

        public struct Figure {
            public int Slot;    // index into Fill's arrays
            public int Spot;    // child of the segment's Shelter
            public int Kind;    // which figure model
            public float Yaw;   // ° away from facing the road
        }
    }
}
