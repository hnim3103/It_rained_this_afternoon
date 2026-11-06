using System.Linq;
using ItRained.Traffic;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class LevelAssetTests {
        [Test]
        public void ThereAreSevenLevels_NumberedOneToSeven() {
            Assert.That(TestAssets.Levels().Select(level => level.Number), Is.EqualTo(new[] { 1, 2, 3, 4, 5, 6, 7 }));
        }

        [Test]
        public void WarningTimes_StayBetween2And5Seconds() {          // GDD §5.2
            Assert.That(TestAssets.Levels().Select(level => level.Weather.WarningTime), Is.All.InRange(2f, 5f));
        }

        [Test]
        public void FalseAlarms_StayBetween10And35Percent() {         // GDD §5.2
            Assert.That(TestAssets.Levels().Select(level => level.Weather.FalseAlarmChance), Is.All.InRange(0.1f, 0.35f));
        }

        [Test]
        public void Limits_StayWithin1To100() {
            foreach (var level in TestAssets.Levels()) {
                Assert.That(level.WetLimit, Is.InRange(1f, 100f));
                Assert.That(level.EmbarrassmentLimit, Is.InRange(1f, 100f));
            }
        }

        [Test]
        public void RainSpells_CanBeShortOrLong() {       // Saigon showers: some stop before a coat is on, some last
            foreach (var level in TestAssets.Levels()) {
                Assert.That(level.Weather.RainTime.Min, Is.LessThanOrEqualTo(8f), $"level {level.Number} short");
                Assert.That(level.Weather.RainTime.Max, Is.GreaterThanOrEqualTo(20f), $"level {level.Number} long");
            }
        }

        [Test]
        public void RushHour_SendsMoreTrafficFromBehind() {           // development plan §4.4: level 4 0.45, the rest 0.25
            foreach (var level in TestAssets.Levels()) {
                Assert.That(level.Traffic.BehindShare, Is.EqualTo(level.Number == 4 ? 0.45f : 0.25f), $"level {level.Number}");
            }
        }

        [Test]
        public void OnlyLevel2_UsesAFixedSeed() {                     // development plan §0: level 1 random too
            var levels = TestAssets.Levels();
            Assert.That(levels[0].Weather.FixedSeed, Is.False);
            Assert.That(levels[1].Weather.FixedSeed, Is.True);
        }

        [Test]
        public void EveryLevel_HasATitleAnIntroADistanceAndATime() {
            foreach (var level in TestAssets.Levels()) {
                Assert.That(level.Title, Is.Not.Empty);
                Assert.That(level.Intro, Is.Not.Empty);
                Assert.That(level.Distance, Is.GreaterThan(0f));
                Assert.That(level.TimeLimit, Is.GreaterThan(0f));
            }
        }

        [Test]
        public void VehicleTypes_MatchTheGdd() {                      // GDD §5.4: 2 / 4.5 / 10 m; widths in lanes
            var expected = new (string name, VehicleKind kind, float length, float width)[] {
                ("Motorbike", VehicleKind.Motorbike, 2f, 0.3f),
                ("Car", VehicleKind.Car, 4.5f, 0.6f),
                ("Bus", VehicleKind.Bus, 10f, 0.8f),
            };
            foreach (var (name, kind, length, width) in expected) {
                var type = UnityEditor.AssetDatabase.LoadAssetAtPath<VehicleType>($"Assets/Data/Traffic/{name}.asset");
                Assert.That(type, Is.Not.Null, name);
                Assert.That(type.Kind, Is.EqualTo(kind), name);
                Assert.That(type.Length, Is.EqualTo(length), name);
                Assert.That(type.Width, Is.EqualTo(width), name);
                Assert.That(type.Prefab, Is.Not.Null, name);
            }
        }

        [TestCase("Motorbike")]
        [TestCase("Car")]
        [TestCase("Bus")]
        public void EveryVehicleLook_StandsOnTheRoad(string name) {   // the pack's model pivots changed once and sank the cars
            var prefab = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.GameObject>($"Assets/Prefabs/Traffic/{name}.prefab");
            foreach (UnityEngine.Transform look in prefab.transform.Find("Looks")) {
                var instance = UnityEngine.Object.Instantiate(look.gameObject);
                instance.SetActive(true);
                instance.transform.localScale = look.lossyScale;
                var renderers = instance.GetComponentsInChildren<UnityEngine.Renderer>();
                UnityEngine.Bounds bounds = renderers[0].bounds;
                foreach (var renderer in renderers) {
                    bounds.Encapsulate(renderer.bounds);
                }
                UnityEngine.Object.DestroyImmediate(instance);
                Assert.That(bounds.min.y, Is.InRange(-0.05f, 0.1f), $"{name}/{look.name} bottom");
            }
        }

        [Test]
        public void GameTuning_Exists() {
            Assert.That(TestAssets.Tuning(), Is.Not.Null);
        }
    }
}
