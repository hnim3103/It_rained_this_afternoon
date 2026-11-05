using System.Linq;
using ItRained.Weather;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class CloudCoverTests {
        private const int Count = 20;

        private static CloudCover Cover() => new CloudCover(Count, clearCover: 0.25f, fade: 0.1f);

        private static int Visible(CloudCover cover, float darkness) =>
            Enumerable.Range(0, Count).Count(i => cover.Scale(i, darkness) > 0f);

        [Test]
        public void ClearSky_ShowsOnlyTheFairWeatherClouds() {
            CloudCover cover = Cover();
            Assert.That(Visible(cover, 0f), Is.EqualTo(5));   // 25 % of 20
            for (int i = 0; i < Count; i++) {
                if (cover.Scale(i, 0f) > 0f) {
                    Assert.That(cover.Kind(i), Is.EqualTo(CloudKind.Puff), $"cloud {i}");
                }
            }
        }

        [Test]
        public void FullDarkness_ShowsEveryCloudAtFullSize() {
            CloudCover cover = Cover();
            for (int i = 0; i < Count; i++) {
                Assert.That(cover.Scale(i, 1f), Is.EqualTo(1f), $"cloud {i}");
            }
        }

        [Test]
        public void CloudsOnlyGrow_AsTheStormComes() {
            CloudCover cover = Cover();
            for (int i = 0; i < Count; i++) {
                float last = 0f;
                for (float d = 0f; d <= 1f; d += 0.05f) {
                    float scale = cover.Scale(i, d);
                    Assert.That(scale, Is.GreaterThanOrEqualTo(last), $"cloud {i} at {d}");
                    Assert.That(scale, Is.InRange(0f, 1f));
                    last = scale;
                }
            }
        }

        [Test]
        public void StormClouds_ComeLast() {
            CloudCover cover = Cover();
            Assert.That(Enumerable.Range(0, Count).Count(i => cover.Kind(i) == CloudKind.Storm), Is.GreaterThan(0));
            Assert.That(Visible(cover, 0.5f), Is.LessThan(Count));
            for (int i = 0; i < Count; i++) {
                if (cover.Kind(i) == CloudKind.Storm) {
                    Assert.That(cover.Scale(i, 0.5f), Is.EqualTo(0f), $"storm cloud {i} out at half darkness");
                }
            }
        }

        [Test]
        public void HalfDarkness_ShowsMoreThanClearAndFewerThanFull() {
            CloudCover cover = Cover();
            Assert.That(Visible(cover, 0.5f), Is.GreaterThan(Visible(cover, 0f)).And.LessThan(Count));
        }

        [Test]
        public void TheLookAsset_DefaultsMatchThePlan() {
            var look = ScriptableObject.CreateInstance<WeatherLook>();
            Assert.That(look.CloudCount, Is.EqualTo(36));
            Assert.That(look.ClearCloudCover, Is.EqualTo(0.25f));
            Assert.That(look.CloudFade, Is.EqualTo(0.1f));
            Object.DestroyImmediate(look);
        }

        [Test]
        public void CloudColour_DarkensWithTheStorm() {
            var look = ScriptableObject.CreateInstance<WeatherLook>();
            float clear = look.Evaluate(0f, WeatherLevel.Clear).CloudColor.grayscale;
            float storm = look.Evaluate(1f, WeatherLevel.Downpour).CloudColor.grayscale;
            Assert.That(storm, Is.LessThan(clear * 0.6f));
            Object.DestroyImmediate(look);
        }
    }
}
