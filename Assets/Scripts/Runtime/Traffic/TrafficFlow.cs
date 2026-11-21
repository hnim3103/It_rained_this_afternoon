using System;
using System.Collections.Generic;
using ItRained.Player;
using UnityEngine;

namespace ItRained.Traffic {
    /// <summary>Spawns, drives, cuts in and removes vehicles around the player; plain C#, ticked by TrafficSpawner.</summary>
    public sealed class TrafficFlow {
        private const float MinTurnSpeed = 3f;   // m/s: a crawling vehicle changing lane turns as if at this speed, never sideways

        private readonly TrafficTuning _tuning;
        private readonly float _laneWidth;
        private readonly VehicleType[] _types; // indexed by VehicleKind
        private readonly SpawnPlanner _planner;
        private readonly System.Random _random;
        private readonly System.Random _looks;
        private readonly List<Vehicle> _vehicles = new List<Vehicle>();
        private readonly List<LaneBody> _bodies = new List<LaneBody>();
        private readonly HashSet<Vehicle> _touching = new HashSet<Vehicle>();   // overlapping the player at the last Hits
        private float _spawnWait;
        private bool _raining;

        public TrafficFlow(float density, TrafficSettings settings, TrafficTuning tuning, VehicleType[] types, BikeTuning bike, int seed) {
            for (int i = 0; i < types.Length; i++) {
                Debug.Assert(types[i].Kind == (VehicleKind)i, "vehicle types must be in VehicleKind order");
            }
            _tuning = tuning;
            _types = types;
            _laneWidth = bike.LaneWidth;
            _planner = new SpawnPlanner(density, settings, tuning, bike.LaneMaxSpeed, seed);
            _random = new System.Random(seed + 1); // cut-ins draw apart from spawns
            _looks = new System.Random(seed + 2); // look draws apart too, so they never shift the traffic
            _spawnWait = 1f / density; // the first vehicle after one mean gap; density 0 = never
        }

        public event Action<Vehicle> Spawned;
        public event Action<Vehicle> Removed;
        public event Action<Vehicle> Honked;
        public event Action<Vehicle> CoatOn;   // a curb rider has put its poncho on

        public IReadOnlyList<Vehicle> Vehicles => _vehicles;

        public LaneBody PlayerBody(BikeMotion player) =>
            new LaneBody(player.LanePosition, player.Distance + _tuning.PlayerLength / 2f, _tuning.PlayerLength, _tuning.PlayerWidth);

        public Vehicle Add(VehicleKind kind, int lane, float z, float speed) {
            var vehicle = new Vehicle(_types[(int)kind], lane, z, speed, _tuning.CutInInterval.Roll(_random), _looks.Next(0, 1 << 16));
            vehicle.Coated = _raining;
            _vehicles.Add(vehicle);
            Spawned?.Invoke(vehicle);
            return vehicle;
        }

        /// <summary>
        /// True when the player starts touching a vehicle. Staying in touch is not a new hit: a car stopped over the bike
        /// would otherwise crash it again each time its immunity ends, and the bike could never ride out.
        /// </summary>
        public bool Hits(BikeMotion player) {
            LaneBody body = PlayerBody(player);
            bool hit = false;
            for (int i = 0; i < _vehicles.Count; i++) {
                if (TrafficCollision.Overlaps(_vehicles[i].Body, body)) {
                    hit |= _touching.Add(_vehicles[i]);
                }
                else {
                    _touching.Remove(_vehicles[i]);
                }
            }
            return hit;
        }

        public void Tick(float dt, BikeMotion player, bool raining) {
            bool rainStarts = raining && !_raining;
            _raining = raining;   // before spawning: a rider coming along in the rain already wears a poncho
            Spawn(dt, player);
            if (rainStarts) {
                PullOver(player.Distance);
            }
            LaneBody playerBody = PlayerBody(player);

            // Speeds first, from where everyone is now, so the list order never matters.
            for (int i = 0; i < _vehicles.Count; i++) {
                Vehicle vehicle = _vehicles[i];
                vehicle.Speed = Mathf.Min(FollowSpeed(vehicle, playerBody, player.Speed), vehicle.SpeedCap);
            }
            for (int i = 0; i < _vehicles.Count; i++) {
                Vehicle vehicle = _vehicles[i];
                vehicle.Z += vehicle.Speed * dt;
                if (vehicle.PulledOver) {
                    Curb(vehicle, dt);
                }
                else {
                    ChangeLane(vehicle, dt, playerBody);
                }
                Horn(vehicle, dt, playerBody, player.Speed);
            }
            RemoveFarOnes(player.Distance);
        }

        private void Spawn(float dt, BikeMotion player) {
            _spawnWait -= dt;
            while (_spawnWait <= 0f) {
                SpawnOrder order = _planner.Next(player.Distance, Bodies(player));
                _spawnWait += order.Delay;
                if (order.Lane >= 0) {
                    Add(order.Kind, order.Lane, order.Z, order.Speed);
                } 
            }
        }

        private IReadOnlyList<LaneBody> Bodies(BikeMotion player) {
            _bodies.Clear();
            _bodies.Add(PlayerBody(player));
            for (int i = 0; i < _vehicles.Count; i++) {
                _bodies.Add(_vehicles[i].Body);
            }
            return _bodies;
        }

        // Follows the nearest body ahead in line with it, the player included.
        private float FollowSpeed(Vehicle vehicle, LaneBody playerBody, float playerSpeed) {
            LaneBody body = vehicle.Body;
            float gap = float.PositiveInfinity;
            float leaderSpeed = 0f;
            Consider(body, playerBody, playerSpeed, ref gap, ref leaderSpeed);
            for (int i = 0; i < _vehicles.Count; i++) {
                if (_vehicles[i] != vehicle) {
                    Consider(body, _vehicles[i].Body, _vehicles[i].Speed, ref gap, ref leaderSpeed);
                }
            }
            return CarFollowing.Speed(vehicle.DesiredSpeed, gap, leaderSpeed, _tuning.FollowGap, _tuning.StopGap);
        }

        private static void Consider(LaneBody self, LaneBody other, float otherSpeed, ref float gap, ref float leaderSpeed) {
            if (other.Z <= self.Z || !TrafficCollision.InLine(self, other)) {
                return;
            }
            float otherGap = other.Z - other.Length - self.Z;
            if (otherGap < gap) {
                gap = otherGap;
                leaderSpeed = otherSpeed;
            }
        }

        // GDD §8: each bare lane-0 rider ahead pulls over with the tuning's chance, from the seeded random.
        private void PullOver(float playerZ) {
            for (int i = 0; i < _vehicles.Count; i++) {
                Vehicle vehicle = _vehicles[i];
                float ahead = vehicle.Z - playerZ;
                if (vehicle.Kind == VehicleKind.Motorbike && !vehicle.Coated && vehicle.TargetLane == 0 && !vehicle.IsChangingLane
                    && ahead > 0f && ahead <= _tuning.CurbDistance && _random.NextDouble() < _tuning.CurbChance) {
                    vehicle.CurbStop = _tuning.CurbStopTime.Roll(_random);
                    vehicle.SpeedCap = vehicle.Speed;
                }
            }
        }

        // Brakes to a stop at the curb edge of lane 0, stands there, puts the poncho on, then pulls away and back to the lane centre.
        private void Curb(Vehicle vehicle, float dt) {
            float speedStep = _tuning.CurbBraking * dt;
            float laneStep = _tuning.LaneChangeRate * dt;
            if (vehicle.Rejoining) {
                vehicle.SpeedCap += speedStep;
                vehicle.LanePosition = Mathf.MoveTowards(vehicle.LanePosition, 0f, laneStep);
                if (vehicle.SpeedCap >= vehicle.DesiredSpeed && vehicle.LanePosition == 0f) {
                    vehicle.SpeedCap = float.PositiveInfinity;
                    vehicle.Rejoining = false;
                }
                return;
            }
            vehicle.SpeedCap = Mathf.Max(0f, vehicle.SpeedCap - speedStep);
            vehicle.LanePosition = Mathf.MoveTowards(vehicle.LanePosition, -_tuning.CurbOffset, laneStep);
            if (vehicle.SpeedCap > 0f) {
                return;
            }
            vehicle.CurbStop -= dt;
            if (vehicle.CurbStop <= 0f) {
                vehicle.Rejoining = true;
                vehicle.Coated = true;
                CoatOn?.Invoke(vehicle);
            }
        }

        private void ChangeLane(Vehicle vehicle, float dt, LaneBody playerBody) {
            if (vehicle.IsChangingLane) {
                // Eased (smoothstep) over the same time a constant LaneChangeRate would take; it turns toward where it goes.
                float span = Mathf.Max(Mathf.Abs(vehicle.TargetLane - vehicle.ChangeFrom), 1e-3f);
                vehicle.ChangeProgress = Mathf.MoveTowards(vehicle.ChangeProgress, 1f, _tuning.LaneChangeRate * dt / span);
                float t = vehicle.ChangeProgress;
                float before = vehicle.LanePosition;
                vehicle.LanePosition = t >= 1f ? vehicle.TargetLane : Mathf.Lerp(vehicle.ChangeFrom, vehicle.TargetLane, t * t * (3f - 2f * t));
                vehicle.Heading = dt > 0f
                    ? Mathf.Atan2((vehicle.LanePosition - before) * _laneWidth, Mathf.Max(vehicle.Speed, MinTurnSpeed) * dt) * Mathf.Rad2Deg * _tuning.TurnShare
                    : vehicle.Heading;
                return;
            }
            vehicle.Heading = 0f;
            vehicle.CutInWait -= dt;
            if (vehicle.CutInWait > 0f) {
                return;
            }
            vehicle.CutInWait = _tuning.CutInInterval.Roll(_random);
            if (_random.NextDouble() >= _tuning.CutInChance) {
                return;
            }
            int side = _random.Next(2) == 0 ? -1 : 1; // try one side, then the other
            for (int attempt = 0; attempt < 2; attempt++, side = -side) {
                int lane = vehicle.TargetLane + side;
                if (lane >= 0 && lane < BikeTuning.LaneCount && IsClear(vehicle, lane, playerBody)) {
                    vehicle.TargetLane = lane;
                    vehicle.ChangeFrom = vehicle.LanePosition;
                    vehicle.ChangeProgress = 0f;
                    return;
                }
            }
        }

        // Nothing in the target lane from FollowGap behind its rear to FollowGap ahead of its front.
        private bool IsClear(Vehicle vehicle, int lane, LaneBody playerBody) {
            var moved = new LaneBody(lane, vehicle.Z, vehicle.Type.Length, vehicle.Type.Width);
            if (Blocks(moved, playerBody)) {
                return false;
            }
            for (int i = 0; i < _vehicles.Count; i++) {
                if (_vehicles[i] != vehicle && Blocks(moved, _vehicles[i].Body)) {
                    return false;
                }
            }
            return true;
        }

        private bool Blocks(LaneBody moved, LaneBody other) =>
            TrafficCollision.InLine(moved, other)
            && other.Z > moved.Z - moved.Length - _tuning.FollowGap
            && other.Z - other.Length < moved.Z + _tuning.FollowGap;

        private void Horn(Vehicle vehicle, float dt, LaneBody playerBody, float playerSpeed) {
            vehicle.HornWait = Mathf.Max(0f, vehicle.HornWait - dt);
            LaneBody body = vehicle.Body;
            bool behind = body.Z <= playerBody.Z && TrafficCollision.InLine(body, playerBody);
            float gap = playerBody.Z - playerBody.Length - body.Z;
            if (behind && vehicle.HornWait <= 0f && gap < _tuning.HornDistance
                && vehicle.Speed - playerSpeed > _tuning.HornClosingSpeed) {
                vehicle.HornWait = _tuning.HornCooldown;
                Honked?.Invoke(vehicle);
            }
        }

        private void RemoveFarOnes(float playerZ) {
            float back = playerZ - _tuning.BehindDistance - _tuning.DespawnMargin;
            float front = playerZ + _tuning.AheadDistance + _tuning.DespawnMargin;
            for (int i = _vehicles.Count - 1; i >= 0; i--) {
                Vehicle vehicle = _vehicles[i];
                if (vehicle.Z < back || vehicle.Z - vehicle.Type.Length > front) {
                    _vehicles.RemoveAt(i);
                    _touching.Remove(vehicle);
                    Removed?.Invoke(vehicle);
                }
            }
        }
    }
}