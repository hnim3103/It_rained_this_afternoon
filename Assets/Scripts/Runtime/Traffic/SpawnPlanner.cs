using System;
using System.Collections.Generic;
using ItRained.Core;
using ItRained.Player;
using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>Seeded: when, where, what and how fast the next vehicle appears.</summary>
    public sealed class SpawnPlanner {
        private readonly float _density;
        private readonly TrafficSettings _settings;
        private readonly TrafficTuning _tuning;
        private readonly Func<int, float> _laneMax;
        private readonly System.Random _random;
        private readonly List<int> _clearLanes = new List<int>(BikeTuning.LaneCount);

        public SpawnPlanner(float density, TrafficSettings settings, TrafficTuning tuning, Func<int, float> laneMax, int seed) {
            _density = density;
            _settings = settings;
            _tuning = tuning;
            _laneMax = laneMax;
            _random = new System.Random(seed);
        }

        // Every call draws the same five numbers in the same order, so a seed replays exactly.
        public SpawnOrder Next(float playerZ, IReadOnlyList<LaneBody> occupied) {
            float delay = (float)(-Math.Log(1.0 - _random.NextDouble()) / _density); // exponential gaps: a Poisson stream
            bool fromBehind = _random.NextDouble() < _settings.BehindShare;
            VehicleKind kind = PickKind((float)_random.NextDouble());
            double laneRoll = _random.NextDouble();
            float speedRoll = (float)_random.NextDouble();

            float z = fromBehind ? playerZ - _tuning.BehindDistance : playerZ + _tuning.AheadDistance;
            _clearLanes.Clear();
            for (int lane = 0; lane < BikeTuning.LaneCount; lane++) {
                if (IsClear(lane, z, occupied)) {
                    _clearLanes.Add(lane);
                }
            }

            int chosen = _clearLanes.Count == 0 ? -1 : _clearLanes[(int)(laneRoll * _clearLanes.Count)];
            FloatRange range = fromBehind ? _tuning.BehindSpeed : _tuning.AheadSpeed;
            float speed = chosen < 0 ? 0f : Mathf.Lerp(range.Min, range.Max, speedRoll) * _laneMax(chosen);
            return new SpawnOrder { Delay = delay, FromBehind = fromBehind, Lane = chosen, Z = z, Speed = speed, Kind = kind };
        }

        private VehicleKind PickKind(float roll) {
            float total = 0f;
            for (var kind = VehicleKind.Motorbike; kind <= VehicleKind.Bus; kind++) {
                total += _settings.MixWeight(kind);
            }
            roll *= total;
            for (var kind = VehicleKind.Motorbike; kind <= VehicleKind.Bus; kind++) {
                roll -= _settings.MixWeight(kind);
                if (roll < 0f) {
                    return kind;
                }
            }
            return VehicleKind.Bus;
        }

        private bool IsClear(int lane, float z, IReadOnlyList<LaneBody> occupied) {
            for (int i = 0; i < occupied.Count; i++) {
                LaneBody body = occupied[i];
                bool sameLane = Mathf.RoundToInt(body.LanePosition) == lane;
                if (sameLane && body.Z - body.Length - _tuning.SafetyGap < z && z < body.Z + _tuning.SafetyGap) {
                    return false;
                }
            }
            return true;
        }
    }
}