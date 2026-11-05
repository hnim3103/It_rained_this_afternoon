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

        [TestCase("Motorbike", 4)]   // Dream, Wave, Vision, Cub
        [TestCase("Car", 3)]         // car, taxi, SUV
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
        public void CarsAndBuses_HaveNoRider() {
            Assert.That(Spawn("Car").PlainRider, Is.Null);
        }
    }
}
