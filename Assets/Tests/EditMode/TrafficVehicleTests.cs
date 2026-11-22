using System.Linq;
using ItRained.Traffic;
using NUnit.Framework;
using UnityEditor;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>The traffic prefabs: one look shown per vehicle, and riders dressed for the weather they appear in.</summary>
    public sealed class TrafficVehicleTests {
        private GameObject _instance;

        [TearDown]
        public void TearDown() {
            if (_instance != null) {
                Object.DestroyImmediate(_instance);
            }
        }

        private TrafficVehicle Spawn(string kind) {
            var prefab = AssetDatabase.LoadAssetAtPath<TrafficVehicle>($"Assets/Prefabs/Traffic/{kind}.prefab");
            Assert.That(prefab, Is.Not.Null, kind);
            TrafficVehicle vehicle = Object.Instantiate(prefab);
            _instance = vehicle.gameObject;
            return vehicle;
        }

        private static int ShownLooks(TrafficVehicle vehicle) => vehicle.Looks.Count(look => look.activeSelf);

        [TestCase("Motorbike", 15f)]   // leans into the change
        [TestCase("Car", 0f)]          // cars only turn
        public void Place_TurnsTheModelToItsHeading(string kind, float roll) {
            TrafficVehicle shown = Spawn(kind);
            var tuning = ScriptableObject.CreateInstance<TrafficTuning>();
            var type = AssetDatabase.LoadAssetAtPath<VehicleType>($"Assets/Data/Traffic/{kind}.asset");
            var vehicle = new Vehicle(type, 1, 20f, 8f, 1f, 0) { Heading = 10f };
            shown.Place(vehicle, new ItRained.Player.BikeTuning(), tuning);
            Vector3 angles = shown.transform.eulerAngles;
            Assert.That(Mathf.DeltaAngle(0f, angles.y), Is.EqualTo(-10f).Within(0.01f), "heading + is toward −X, as for the player");
            Assert.That(Mathf.DeltaAngle(0f, angles.z), Is.EqualTo(roll).Within(0.01f));
            Object.DestroyImmediate(tuning);
        }

        [TestCase("Motorbike", 4)]   // Dream, Wave, Vision, Cub
        [TestCase("Car", 4)]         // the rainbow and the pink taxi, the blue and the white car
        [TestCase("Bus", 1)]
        public void EachKind_HasItsLooks_AndShowsExactlyOne(string kind, int looks) {
            TrafficVehicle vehicle = Spawn(kind);
            Assert.That(vehicle.Looks, Has.Length.EqualTo(looks));
            for (int look = 0; look < 12; look++) {
                vehicle.Dress(look, raining: false);
                Assert.That(ShownLooks(vehicle), Is.EqualTo(1), $"look {look}");
            }
        }

        [Test]
        public void DifferentLooks_ShowDifferentBikes() {
            TrafficVehicle vehicle = Spawn("Motorbike");
            var shown = Enumerable.Range(0, 8).Select(look => {
                vehicle.Dress(look, raining: false);
                return vehicle.Looks.First(model => model.activeSelf).name;
            }).Distinct();
            Assert.That(shown.Count(), Is.EqualTo(4));
        }

        [Test]
        public void InDryWeather_TheRiderWearsNoPoncho() {
            TrafficVehicle vehicle = Spawn("Motorbike");
            vehicle.Dress(5, raining: false);
            Assert.That(vehicle.PlainRider.activeSelf, Is.True);
            Assert.That(vehicle.Ponchos.Count(poncho => poncho.activeSelf), Is.EqualTo(0));
        }

        [Test]
        public void InTheRain_TheRiderWearsOnePoncho_InBothColours() {
            TrafficVehicle vehicle = Spawn("Motorbike");
            var colours = Enumerable.Range(0, 16).Select(look => {
                vehicle.Dress(look, raining: true);
                Assert.That(vehicle.PlainRider.activeSelf, Is.False, $"look {look}");
                Assert.That(vehicle.Ponchos.Count(poncho => poncho.activeSelf), Is.EqualTo(1), $"look {look}");
                return vehicle.Ponchos.First(poncho => poncho.activeSelf).name;
            }).Distinct();
            Assert.That(colours.Count(), Is.EqualTo(2), "blue and yellow ponchos both turn up");
        }

        [Test]
        public void TheUniformShare_OverEveryLook_IsTheTunedShare() {   // looks are 0..65535 (TrafficFlow)
            var tuning = ScriptableObject.CreateInstance<TrafficTuning>();
            float share = tuning.UniformShare;
            Object.DestroyImmediate(tuning);
            Assert.That(share, Is.EqualTo(0.25f), "a quarter of the riders by default");
            Assert.That(Enumerable.Range(0, 1 << 16).Count(look => TrafficVehicle.WearsUniform(look, share)) / 65536f,
                Is.EqualTo(share).Within(0.01f));
            Assert.That(Enumerable.Range(0, 1 << 16).Any(look => TrafficVehicle.WearsUniform(look, 0f)), Is.False);
            Assert.That(Enumerable.Range(0, 1 << 16).All(look => TrafficVehicle.WearsUniform(look, 1f)), Is.True);
        }

        [Test]
        public void TheUniform_FallsOnEveryBikeAndBothPonchoColours() {   // apart from the bits that pick them
            var uniformed = Enumerable.Range(0, 1 << 16).Where(look => TrafficVehicle.WearsUniform(look, 0.25f)).ToList();
            Assert.That(uniformed.Select(look => look % 8).Distinct().Count(), Is.EqualTo(8));
        }

        [Test]
        public void InTheRain_AUniformedRider_WearsOnlyTheGreenRaincoat() {
            TrafficVehicle vehicle = Spawn("Motorbike");
            Assert.That(vehicle.Uniform, Is.Not.Null, "run It Rained/Scene/Wire Street Life");
            vehicle.Dress(3, raining: true, uniformShare: 1f);
            Assert.That(vehicle.Uniform.activeSelf, Is.True);
            Assert.That(vehicle.PlainRider.activeSelf, Is.False);
            Assert.That(vehicle.Ponchos.Count(poncho => poncho.activeSelf), Is.EqualTo(0));
            vehicle.Dress(3, raining: false, uniformShare: 1f);
            Assert.That(vehicle.Uniform.activeSelf, Is.False, "dry: in its own clothes");
            Assert.That(vehicle.PlainRider.activeSelf, Is.True);
        }

        [Test]
        public void CarsAndBuses_HaveNoRider() {
            Assert.That(Spawn("Car").PlainRider, Is.Null);
        }
    }
}
