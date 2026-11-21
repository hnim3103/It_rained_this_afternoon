using System.Collections.Generic;
using System.Linq;
using ItRained.Player;
using ItRained.Traffic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class TrafficFlowTests {
        private const float Frame = 0.02f;

        private TrafficTuning _tuning;
        private VehicleType[] _types;
        private BikeTuning _bike;

        [SetUp]
        public void SetUp() {
            _tuning = ScriptableObject.CreateInstance<TrafficTuning>();
            _types = new[] {
                Type(VehicleKind.Motorbike, 2f, 0.3f),
                Type(VehicleKind.Car, 4.5f, 0.6f),
                Type(VehicleKind.Bus, 10f, 0.8f),
            };
            _bike = new BikeTuning();
            CutIns(0f, 2f);   // off unless a test turns them on
        }

        [TearDown]
        public void TearDown() {
            Object.DestroyImmediate(_tuning);
            foreach (VehicleType type in _types) {
                Object.DestroyImmediate(type);
            }
        }

        private static VehicleType Type(VehicleKind kind, float length, float width) {
            var type = ScriptableObject.CreateInstance<VehicleType>();
            var so = new SerializedObject(type);
            so.FindProperty("_kind").enumValueIndex = (int)kind;
            so.FindProperty("_length").floatValue = length;
            so.FindProperty("_width").floatValue = width;
            so.ApplyModifiedPropertiesWithoutUndo();
            return type;
        }

        private void AlwaysCutIn(float interval) => CutIns(1f, interval);

        private void CutIns(float chance, float interval) {
            var so = new SerializedObject(_tuning);
            so.FindProperty("_cutInChance").floatValue = chance;
            so.FindProperty("_cutInInterval._min").floatValue = interval;
            so.FindProperty("_cutInInterval._max").floatValue = interval;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        // density 0: nothing spawns by itself, so each test places its own vehicles.
        private TrafficFlow Flow(float density = 0f, int seed = 1) =>
            new TrafficFlow(density, new TrafficSettings(), _tuning, _types, _bike, seed);

        private void AlwaysPullOver() {
            var so = new SerializedObject(_tuning);
            so.FindProperty("_curbChance").floatValue = 1f;
            so.ApplyModifiedPropertiesWithoutUndo();
        }

        private static void Run(TrafficFlow flow, BikeMotion player, float seconds, System.Action eachFrame = null, bool raining = false) {
            for (float t = 0f; t < seconds; t += Frame) {
                flow.Tick(Frame, player, raining);
                eachFrame?.Invoke();
            }
        }

        [Test]
        public void NewTuning_DefaultsMatchThePlan() {
            Assert.That(_tuning.DespawnMargin, Is.EqualTo(10f));
            Assert.That(_tuning.LaneChangeRate, Is.EqualTo(1f));
        }

        [Test]
        public void Add_PutsAVehicleOfThatTypeOnTheRoad() {
            TrafficFlow flow = Flow();
            var spawned = new List<Vehicle>();
            flow.Spawned += spawned.Add;
            Vehicle car = flow.Add(VehicleKind.Car, 1, 50f, 5f);
            Assert.That(flow.Vehicles, Is.EqualTo(new[] { car }));
            Assert.That(spawned, Is.EqualTo(new[] { car }));
            Assert.That(car.Body.Length, Is.EqualTo(4.5f));
            Assert.That(car.Body.Width, Is.EqualTo(0.6f));
            Assert.That(car.Body.LanePosition, Is.EqualTo(1f));
            Assert.That(car.Body.Z, Is.EqualTo(50f));
        }

        [Test]
        public void AVehicleWithAClearRoad_DrivesAtItsSpeed() {
            TrafficFlow flow = Flow();
            Vehicle car = flow.Add(VehicleKind.Car, 1, 50f, 5f);
            Run(flow, new BikeMotion(_bike, 0f), 1f);
            Assert.That(car.Z, Is.EqualTo(55f).Within(0.15f));
            Assert.That(car.Speed, Is.EqualTo(5f));
        }

        [Test]
        public void AVehicleBehindAStoppedPlayer_StopsWithoutHittingIt() {
            TrafficFlow flow = Flow();
            var player = new BikeMotion(_bike, 1f);
            Vehicle car = flow.Add(VehicleKind.Car, 1, -30f, 15f);
            Run(flow, player, 10f, () =>
                Assert.That(TrafficCollision.Overlaps(car.Body, flow.PlayerBody(player)), Is.False, $"car at {car.Z}"));
            Assert.That(car.Speed, Is.EqualTo(0f).Within(0.01f));   // eases toward the stop gap, never exactly 0
        }

        [Test]
        public void AVehicle_FollowsASlowerOneWithoutHittingIt() {
            TrafficFlow flow = Flow();
            Vehicle car = flow.Add(VehicleKind.Car, 2, 0f, 15f);
            Vehicle bus = flow.Add(VehicleKind.Bus, 2, 30f, 4f);
            Run(flow, new BikeMotion(_bike, 0f), 10f, () =>
                Assert.That(TrafficCollision.Overlaps(car.Body, bus.Body), Is.False));
            Assert.That(car.Speed, Is.EqualTo(bus.Speed).Within(0.5f));
        }

        [Test]
        public void Hits_OnlyAVehicleThePlayerOverlaps() {
            TrafficFlow flow = Flow();
            var player = new BikeMotion(_bike, 1f);
            flow.Add(VehicleKind.Car, 2, 1f, 0f);   // alongside, one lane out
            Assert.That(flow.Hits(player), Is.False);
            flow.Add(VehicleKind.Car, 1, 2f, 0f);   // its rear 2.5 m behind its front: over the bike
            Assert.That(flow.Hits(player), Is.True);
        }

        [Test]
        public void StillTouchingTheSameVehicle_IsNotANewHit() {   // one bump is one crash
            TrafficFlow flow = Flow();
            var player = new BikeMotion(_bike, 1f);
            flow.Add(VehicleKind.Car, 1, 2f, 0f);
            Assert.That(flow.Hits(player), Is.True);
            Assert.That(flow.Hits(player), Is.False, "the same car, still touching");
        }

        [Test]
        public void TouchingAnotherVehicle_OrTheSameOneAgainAfterLeavingIt_IsANewHit() {
            TrafficFlow flow = Flow();
            var player = new BikeMotion(_bike, 1f);
            Vehicle car = flow.Add(VehicleKind.Car, 1, 2f, 0f);
            Assert.That(flow.Hits(player), Is.True);
            car.Z = 40f;                                         // apart
            Assert.That(flow.Hits(player), Is.False);
            car.Z = 2f;                                          // back on the bike
            Assert.That(flow.Hits(player), Is.True, "the same car, a new bump");
            flow.Add(VehicleKind.Car, 1, 3f, 0f);
            Assert.That(flow.Hits(player), Is.True, "a second car");
        }

        [Test]
        public void ACarStoppedOverTheBike_DoesNotTrapIt() {   // the bug: crash, the car stops on the bike, crash again forever
            TrafficFlow flow = Flow();
            var player = new BikeMotion(_bike, 0f);
            flow.Add(VehicleKind.Car, 0, 0.5f, 12f);            // rammed from behind: its front over the bike, just short of its nose
            for (float t = 0f; t < 6f; t += Frame) {
                flow.Tick(Frame, player, false);
                if (flow.Hits(player)) {
                    player.Crash();
                }
                player.Tick(Frame, true, false, 0f);
            }
            Assert.That(player.Distance, Is.GreaterThan(15f), "rode away once control came back");
        }

        [Test]
        public void VehiclesOutsideTheWindow_AreRemoved() {   // window: 40 m behind to 120 m ahead, plus a 10 m margin
            TrafficFlow flow = Flow();
            var removed = new List<Vehicle>();
            flow.Removed += removed.Add;
            Vehicle farBehind = flow.Add(VehicleKind.Car, 0, -55f, 0f);
            Vehicle farAhead = flow.Add(VehicleKind.Car, 2, 140f, 0f);
            Vehicle near = flow.Add(VehicleKind.Car, 1, -45f, 0f);
            flow.Tick(Frame, new BikeMotion(_bike, 0f), false);
            Assert.That(removed, Is.EquivalentTo(new[] { farBehind, farAhead }));
            Assert.That(flow.Vehicles, Is.EqualTo(new[] { near }));
        }

        [Test]
        public void AVehicleClosingInOnThePlayer_HonksOnce() {   // 4 s cooldown
            TrafficFlow flow = Flow();
            var honks = new List<Vehicle>();
            flow.Honked += honks.Add;
            Vehicle car = flow.Add(VehicleKind.Car, 1, -20f, 12f);
            Run(flow, new BikeMotion(_bike, 1f), 3f);
            Assert.That(honks, Is.EqualTo(new[] { car }));
        }

        [Test]
        public void AVehicleInAnotherLane_DoesNotHonk() {
            TrafficFlow flow = Flow();
            int honks = 0;
            flow.Honked += _ => honks++;
            flow.Add(VehicleKind.Car, 2, -20f, 12f);
            Run(flow, new BikeMotion(_bike, 0f), 3f);
            Assert.That(honks, Is.EqualTo(0));
        }

        [Test]
        public void CutIn_MovesIntoAClearNeighbouringLane() {
            AlwaysCutIn(0.5f);
            TrafficFlow flow = Flow();
            Vehicle car = flow.Add(VehicleKind.Car, 1, 60f, 8f);
            Run(flow, new BikeMotion(_bike, 0f), 1.6f);   // 0.5 s wait, then 1 s at 1 lane/s; the next check is at 2 s
            Assert.That(car.LanePosition, Is.EqualTo(0f).Or.EqualTo(2f));
        }

        [Test]
        public void ALaneChange_EasesInAndOut_AndStillTakesASecondPerLane() {   // 2026-11-06: no more sliding at a constant rate
            AlwaysCutIn(0.5f);
            TrafficFlow flow = Flow();
            Vehicle car = flow.Add(VehicleKind.Car, 1, 60f, 8f);
            var steps = new List<float>();
            float last = car.LanePosition;
            Run(flow, new BikeMotion(_bike, 0f), 1.6f, () => {
                if (car.LanePosition != last) {
                    steps.Add(Mathf.Abs(car.LanePosition - last));
                }
                last = car.LanePosition;
            });
            Assert.That(car.LanePosition, Is.EqualTo(0f).Or.EqualTo(2f), "done within the second");
            Assert.That(steps.First(), Is.LessThan(steps.Max() / 3f), "starts gently");
            Assert.That(steps.Last(), Is.LessThan(steps.Max() / 3f), "settles gently");
        }

        [Test]
        public void WhileChangingLane_AVehicleTurnsTowardItsNewLane_ThenStraightens() {
            AlwaysCutIn(0.5f);
            TrafficFlow flow = Flow();
            Vehicle car = flow.Add(VehicleKind.Car, 1, 60f, 8f);
            float most = 0f;
            Run(flow, new BikeMotion(_bike, 0f), 1.6f, () => {
                if (car.IsChangingLane) {
                    Assert.That(Mathf.Sign(car.Heading), Is.EqualTo(Mathf.Sign(car.TargetLane - car.LanePosition)).Or.EqualTo(0f),
                        "heading + is toward the higher lane, as for the player");
                    most = Mathf.Max(most, Mathf.Abs(car.Heading));
                }
            });
            Assert.That(most, Is.InRange(4f, 15f), "a visible turn, not a spin");
            Run(flow, new BikeMotion(_bike, 0f), 0.1f);
            Assert.That(car.Heading, Is.Zero, "straight again in its new lane");
        }

        [Test]
        public void NewTuning_LeansMotorbikesIntoTheirLaneChanges() {
            Assert.That(_tuning.BikeLean, Is.EqualTo(1.5f));
            Assert.That(_tuning.TurnShare, Is.EqualTo(0.35f));
        }

        [Test]
        public void CutIn_NeverIntoATakenLane() {
            AlwaysCutIn(0.5f);
            TrafficFlow flow = Flow();
            Vehicle car = flow.Add(VehicleKind.Car, 0, 60f, 8f);
            flow.Add(VehicleKind.Bus, 1, 63f, 8f);   // alongside in the only neighbouring lane
            flow.Add(VehicleKind.Bus, 2, 63f, 8f);   // and lane 2 taken too, so the lane-1 bus cannot leave
            Run(flow, new BikeMotion(_bike, 2f), 5f, () => Assert.That(car.LanePosition, Is.EqualTo(0f)));
        }

        [Test]
        public void CutIn_NeverIntoThePlayer() {
            AlwaysCutIn(0.5f);
            TrafficFlow flow = Flow();
            var player = new BikeMotion(_bike, 1f);   // stopped at z 0, in lane 1
            Vehicle car = flow.Add(VehicleKind.Motorbike, 0, 1f, 0f);   // its only neighbouring lane is the player's
            Run(flow, player, 3f, () => Assert.That(car.LanePosition, Is.EqualTo(0f)));
        }

        [Test]
        public void Spawning_KeepsTrafficComing() {   // 1.4/s for 30 s; some orders find every lane blocked
            TrafficFlow flow = Flow(density: 1.4f);
            int spawned = 0;
            flow.Spawned += _ => spawned++;
            Run(flow, new BikeMotion(_bike, 0f), 30f);
            Assert.That(spawned, Is.InRange(21, 50));
            Assert.That(flow.Vehicles, Is.Not.Empty);
        }

        [Test]
        public void SameSeed_SameTraffic() {
            List<float> Positions(int seed) {
                AlwaysCutIn(1f);
                TrafficFlow flow = Flow(density: 1.4f, seed: seed);
                Run(flow, new BikeMotion(_bike, 0f), 20f);
                return flow.Vehicles.Select(vehicle => vehicle.Z + 1000f * vehicle.LanePosition).ToList();
            }
            Assert.That(Positions(3), Is.EqualTo(Positions(3)));
        }

        [Test]
        public void EveryVehicle_GetsALookFromTheSeed() {   // which bike or car model, which poncho colour
            List<int> Looks(int seed) {
                TrafficFlow flow = Flow(seed: seed);
                return Enumerable.Range(0, 12).Select(i => flow.Add(VehicleKind.Motorbike, i % 3, i * 10f, 5f).Look).ToList();
            }
            Assert.That(Looks(4), Is.EqualTo(Looks(4)), "same seed, same looks");
            Assert.That(Looks(4).Distinct().Count(), Is.GreaterThan(3), "the looks vary");
            Assert.That(Looks(4), Is.All.GreaterThanOrEqualTo(0));
        }

        [Test]
        public void NewTuning_CurbRiderDefaultsMatchThePlan() {   // development plan §3.1
            Assert.That(_tuning.CurbDistance, Is.EqualTo(80f));
            Assert.That(_tuning.CurbChance, Is.EqualTo(0.3f));
            Assert.That(_tuning.CurbStopTime.Min, Is.EqualTo(5f));
            Assert.That(_tuning.CurbStopTime.Max, Is.EqualTo(8f));
            Assert.That(_tuning.CurbBraking, Is.EqualTo(3f));
            Assert.That(_tuning.CurbOffset, Is.EqualTo(0.2f));
        }

        [Test]
        public void CurbRider_PullsOverOnlyWhenRainStarts() {
            AlwaysPullOver();
            TrafficFlow flow = Flow();
            var player = new BikeMotion(_bike, 2f);
            Vehicle rider = flow.Add(VehicleKind.Motorbike, 0, 30f, 5f);
            Run(flow, player, 2f);
            Assert.That(rider.PulledOver, Is.False, "dry");
            Assert.That(rider.Speed, Is.EqualTo(5f));
            Run(flow, player, Frame, raining: true);   // the rain starts
            Vehicle late = flow.Add(VehicleKind.Motorbike, 0, 70f, 5f);
            Run(flow, player, 3f, raining: true);
            Assert.That(rider.Speed, Is.Zero, "stopped at the curb");
            Assert.That(rider.LanePosition, Is.EqualTo(-_tuning.CurbOffset).Within(1e-4f), "at the curb edge of lane 0");
            Assert.That(late.PulledOver, Is.False, "came along in the rain: already in a poncho");
            Assert.That(late.Coated, Is.True);
            Assert.That(late.Speed, Is.EqualTo(5f));
        }

        [Test]
        public void CurbRider_OnlyLaneZeroMotorbikesWithinTheDistanceAhead() {
            AlwaysPullOver();
            TrafficFlow flow = Flow();
            var player = new BikeMotion(_bike, 2f);
            Vehicle near = flow.Add(VehicleKind.Motorbike, 0, 30f, 5f);
            Vehicle otherLane = flow.Add(VehicleKind.Motorbike, 1, 30f, 5f);
            Vehicle tooFar = flow.Add(VehicleKind.Motorbike, 0, 100f, 5f);
            Vehicle behind = flow.Add(VehicleKind.Motorbike, 0, -10f, 5f);
            Vehicle car = flow.Add(VehicleKind.Car, 0, 50f, 5f);
            Vehicle bus = flow.Add(VehicleKind.Bus, 0, 70f, 5f);
            Run(flow, player, Frame);
            Run(flow, player, Frame, raining: true);
            Assert.That(near.PulledOver, Is.True);
            Assert.That(new[] { otherLane, tooFar, behind, car, bus }.Select(vehicle => vehicle.PulledOver), Is.All.False);
        }

        [Test]
        public void CurbRider_ChanceIsRespected_AndTheSameSeedPicksTheSameRiders() {
            List<bool> PulledOver(int seed) {
                TrafficFlow flow = Flow(seed: seed);
                var player = new BikeMotion(_bike, 2f);
                List<Vehicle> riders = Enumerable.Range(0, 40).Select(i => flow.Add(VehicleKind.Motorbike, 0, 2f + i * 1.9f, 5f)).ToList();
                Run(flow, player, Frame);
                Run(flow, player, Frame, raining: true);
                return riders.Select(rider => rider.PulledOver).ToList();
            }
            List<bool> all = Enumerable.Range(0, 50).SelectMany(seed => PulledOver(seed)).ToList();   // 2000 riders
            Assert.That(all.Count(pulled => pulled) / (float)all.Count, Is.InRange(0.25f, 0.35f), "chance 0.3");
            Assert.That(PulledOver(7), Is.EqualTo(PulledOver(7)), "same seed, same riders");
        }

        [Test]
        public void CurbRider_StopsBetween5And8Seconds_ThenPutsItsPonchoOnAndRejoins() {
            AlwaysPullOver();
            TrafficFlow flow = Flow();
            var player = new BikeMotion(_bike, 2f);
            Vehicle rider = flow.Add(VehicleKind.Motorbike, 0, 30f, 5f);
            var coated = new List<Vehicle>();
            float stopped = 0f;
            flow.CoatOn += vehicle => {
                coated.Add(vehicle);
                Assert.That(vehicle.Speed, Is.Zero, "the poncho goes on at the end of the stop");
            };
            Run(flow, player, Frame);
            Run(flow, player, 15f, () => {
                if (rider.Speed == 0f) {
                    stopped += Frame;
                }
                Assert.That(rider.Coated, Is.EqualTo(coated.Count == 1), "bare until the stop ends");
            }, raining: true);
            Assert.That(stopped, Is.InRange(5f - Frame, 8f + 3f * Frame));
            Assert.That(coated, Is.EqualTo(new[] { rider }));
            Assert.That(rider.PulledOver, Is.False, "back on the road");
            Assert.That(rider.LanePosition, Is.Zero);
            Assert.That(rider.Speed, Is.EqualTo(5f));
        }

        [Test]
        public void CurbRider_IsAnObstacle_AVehicleBehindStopsWithoutHittingIt() {
            AlwaysPullOver();
            TrafficFlow flow = Flow();
            var player = new BikeMotion(_bike, 2f);
            Vehicle rider = flow.Add(VehicleKind.Motorbike, 0, 30f, 5f);
            Vehicle car = flow.Add(VehicleKind.Car, 0, 10f, 5f);
            Run(flow, player, Frame);
            Run(flow, player, 5f, () =>
                Assert.That(TrafficCollision.Overlaps(car.Body, rider.Body), Is.False, $"car at {car.Z}, rider at {rider.Z}"),
                raining: true);
            Assert.That(rider.Speed, Is.Zero);
            Assert.That(car.Speed, Is.LessThan(1f), "creeps up behind it: car following eases toward the follow gap");
            Assert.That(TrafficCollision.InLine(rider.Body, flow.PlayerBody(new BikeMotion(_bike, 0f))), Is.True,
                "a player riding lane 0 hits it");
        }
    }
}
