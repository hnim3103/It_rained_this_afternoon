using System;
using System.Collections.Generic;
using System.Linq;
using ItRained.Traffic;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class SpawnPlannerTests {
        private const int Orders = 10000;
        private const float PlayerZ = 500f;
        private static readonly float[] LaneMaxes = { 7f, 11f, 16f };
        private static readonly Func<int, float> LaneMax = lane => LaneMaxes[lane];
        private static readonly LaneBody[] NoTraffic = new LaneBody[0];

        private TrafficTuning _tuning;

        [SetUp]
        public void SetUp() => _tuning = ScriptableObject.CreateInstance<TrafficTuning>();

        [TearDown]
        public void TearDown() => UnityEngine.Object.DestroyImmediate(_tuning);

        private SpawnPlanner Planner(float density = 1.4f, float behindShare = 0.25f, int seed = 1) =>
            new SpawnPlanner(density, new TrafficSettings(behindShare), _tuning, LaneMax, seed);

        private static List<SpawnOrder> Plan(SpawnPlanner planner, IReadOnlyList<LaneBody> occupied = null, int count = Orders) {
            var orders = new List<SpawnOrder>(count);
            for (int i = 0; i < count; i++) {
                orders.Add(planner.Next(PlayerZ, occupied ?? NoTraffic));
            }
            return orders;
        }

        [Test]
        public void TrafficTuning_DefaultsMatchThePlan() {
            Assert.That(_tuning.AheadDistance, Is.EqualTo(120f));
            Assert.That(_tuning.BehindDistance, Is.EqualTo(40f));
            Assert.That(_tuning.SafetyGap, Is.EqualTo(8f));
            Assert.That(_tuning.FollowGap, Is.EqualTo(6f));
            Assert.That(_tuning.StopGap, Is.EqualTo(2f));
            Assert.That(_tuning.HornDistance, Is.EqualTo(8f));
            Assert.That(_tuning.HornClosingSpeed, Is.EqualTo(3f));
            Assert.That(_tuning.HornCooldown, Is.EqualTo(4f));
            Assert.That(_tuning.PoolWarmUp, Is.EqualTo(20));
            Assert.That(_tuning.AheadSpeed.Min, Is.EqualTo(0.3f));
            Assert.That(_tuning.AheadSpeed.Max, Is.EqualTo(0.8f));
            Assert.That(_tuning.BehindSpeed.Min, Is.EqualTo(1.05f));
            Assert.That(_tuning.BehindSpeed.Max, Is.EqualTo(1.25f));
            Assert.That(_tuning.CutInInterval.Min, Is.EqualTo(2f));
            Assert.That(_tuning.CutInInterval.Max, Is.EqualTo(5f));
            Assert.That(_tuning.CutInChance, Is.EqualTo(0.15f));
            Assert.That(_tuning.PlayerLength, Is.EqualTo(2f));
            Assert.That(_tuning.PlayerWidth, Is.EqualTo(0.3f));
        }

        [Test]
        public void TrafficSettings_DefaultsMatchThePlan() {
            var settings = new TrafficSettings();
            Assert.That(settings.BehindShare, Is.EqualTo(0.25f));
            Assert.That(settings.MixWeight(VehicleKind.Motorbike), Is.EqualTo(6f));
            Assert.That(settings.MixWeight(VehicleKind.Car), Is.EqualTo(3f));
            Assert.That(settings.MixWeight(VehicleKind.Bus), Is.EqualTo(1f));
        }

        [Test]
        public void SpawnRate_MatchesTheDensity() {
            float mean = Plan(Planner(density: 1.4f)).Average(order => order.Delay);
            Assert.That(mean, Is.EqualTo(1f / 1.4f).Within(0.05f / 1.4f));
        }

        [Test]
        public void Delays_AreNeverNegative() {
            Assert.That(Plan(Planner()).Select(order => order.Delay), Is.All.GreaterThanOrEqualTo(0f));
        }

        [Test]
        public void AheadSpeeds_StayBetween30And80PercentOfTheLaneMax() {
            foreach (SpawnOrder order in Plan(Planner()).Where(order => !order.FromBehind)) {
                Assert.That(order.Speed / LaneMax(order.Lane), Is.InRange(0.3f, 0.8f));
            }
        }

        [Test]
        public void BehindSpeeds_StayBetween105And125PercentOfTheLaneMax() {
            foreach (SpawnOrder order in Plan(Planner()).Where(order => order.FromBehind)) {
                Assert.That(order.Speed / LaneMax(order.Lane), Is.InRange(1.05f, 1.25f));
            }
        }

        [Test]
        public void BehindShare_FollowsTheSetting() {
            float share = Plan(Planner(behindShare: 0.45f)).Count(order => order.FromBehind) / (float)Orders;
            Assert.That(share, Is.EqualTo(0.45f).Within(0.03f));
        }

        [Test]
        public void Mix_FollowsTheWeights() {   // 6 : 3 : 1
            List<SpawnOrder> orders = Plan(Planner());
            Assert.That(orders.Count(order => order.Kind == VehicleKind.Motorbike) / (float)Orders, Is.EqualTo(0.6f).Within(0.02f));
            Assert.That(orders.Count(order => order.Kind == VehicleKind.Car) / (float)Orders, Is.EqualTo(0.3f).Within(0.02f));
            Assert.That(orders.Count(order => order.Kind == VehicleKind.Bus) / (float)Orders, Is.EqualTo(0.1f).Within(0.02f));
        }

        [Test]
        public void EveryLane_GetsTraffic() {
            List<SpawnOrder> orders = Plan(Planner());
            for (int lane = 0; lane < LaneMaxes.Length; lane++) {
                Assert.That(orders.Count(order => order.Lane == lane), Is.GreaterThan(Orders / 5), $"lane {lane}");
            }
        }

        [Test]
        public void Spawns_AppearAheadOrBehindThePlayer() {
            foreach (SpawnOrder order in Plan(Planner(), count: 500)) {
                float expected = order.FromBehind ? PlayerZ - _tuning.BehindDistance : PlayerZ + _tuning.AheadDistance;
                Assert.That(order.Z, Is.EqualTo(expected));
            }
        }

        [Test]
        public void NeverSpawnsInsideTheSafetyGap() {   // lanes 0 and 1 are taken at both spawn points: only lane 2 is left
            float ahead = PlayerZ + _tuning.AheadDistance;
            float behind = PlayerZ - _tuning.BehindDistance;
            var occupied = new[] {
                new LaneBody(0f, ahead + 3f, 4.5f, 0.6f), new LaneBody(1f, ahead - 5f, 2f, 0.3f),
                new LaneBody(0f, behind + 5f, 2f, 0.3f), new LaneBody(1f, behind - 3f, 10f, 0.8f),
            };
            Assert.That(Plan(Planner(), occupied, 2000).Select(order => order.Lane), Is.All.EqualTo(2));
        }

        [Test]
        public void ATakenSpawnPointFarFromTheGap_DoesNotBlockTheLane() {
            float ahead = PlayerZ + _tuning.AheadDistance;
            var occupied = new[] { new LaneBody(0f, ahead + 30f, 4.5f, 0.6f), new LaneBody(1f, ahead - 30f, 4.5f, 0.6f) };
            List<SpawnOrder> orders = Plan(Planner(), occupied, 2000).Where(order => !order.FromBehind).ToList();
            Assert.That(orders.Count(order => order.Lane == 0), Is.GreaterThan(0));
            Assert.That(orders.Count(order => order.Lane == 1), Is.GreaterThan(0));
        }

        [Test]
        public void EveryLaneBlocked_SpawnsNothing() {
            float ahead = PlayerZ + _tuning.AheadDistance;
            float behind = PlayerZ - _tuning.BehindDistance;
            var occupied = new List<LaneBody>();
            for (int lane = 0; lane < LaneMaxes.Length; lane++) {
                occupied.Add(new LaneBody(lane, ahead, 4.5f, 0.6f));
                occupied.Add(new LaneBody(lane, behind, 4.5f, 0.6f));
            }
            Assert.That(Plan(Planner(), occupied, 500).Select(order => order.Lane), Is.All.EqualTo(-1));
        }

        [Test]
        public void SameSeed_SameTraffic() {
            List<SpawnOrder> a = Plan(Planner(seed: 7), count: 200);
            List<SpawnOrder> b = Plan(Planner(seed: 7), count: 200);
            Assert.That(a, Is.EqualTo(b));
            Assert.That(Plan(Planner(seed: 8), count: 200), Is.Not.EqualTo(a));
        }
    }
}
