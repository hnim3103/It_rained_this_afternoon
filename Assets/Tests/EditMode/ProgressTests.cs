using System.Collections.Generic;
using ItRained.Core;
using NUnit.Framework;

namespace ItRained.Tests {
    /// <summary>Saved progress: stars per level, which levels are open, the chosen bike and the settings.</summary>
    public sealed class ProgressTests {
        /// <summary>An in-memory stand-in for PlayerPrefs.</summary>
        private sealed class MemoryStore : IProgressStore {
            public readonly Dictionary<string, object> Values = new Dictionary<string, object>();
            public int Saves;
            public int GetInt(string key, int fallback) => Values.TryGetValue(key, out object v) ? (int)v : fallback;
            public void SetInt(string key, int value) => Values[key] = value;
            public float GetFloat(string key, float fallback) => Values.TryGetValue(key, out object v) ? (float)v : fallback;
            public void SetFloat(string key, float value) => Values[key] = value;
            public string GetString(string key, string fallback) => Values.TryGetValue(key, out object v) ? (string)v : fallback;
            public void SetString(string key, string value) => Values[key] = value;
            public void Save() => Saves++;
        }

        private MemoryStore _store;
        private Progress _progress;

        [SetUp]
        public void SetUp() {
            _store = new MemoryStore();
            _progress = new Progress(_store);
        }

        [Test]
        public void ANewPlayer_HasOnlyLevel1Open_AndNoStars() {
            Assert.That(_progress.IsOpen(1), Is.True);
            for (int level = 2; level <= 7; level++) {
                Assert.That(_progress.IsOpen(level), Is.False, $"level {level}");
            }
            Assert.That(_progress.Stars(1), Is.EqualTo(0));
        }

        [Test]
        public void WinningALevel_OpensTheNextOne() {
            _progress.Record(1, 2);
            Assert.That(_progress.IsOpen(2), Is.True);
            Assert.That(_progress.IsOpen(3), Is.False);
        }

        [Test]
        public void ARunWithNoStars_OpensNothing() {   // a loss records 0 stars
            _progress.Record(1, 0);
            Assert.That(_progress.IsOpen(2), Is.False);
        }

        [Test]
        public void Stars_KeepTheBestRun() {
            _progress.Record(1, 3);
            _progress.Record(1, 1);
            Assert.That(_progress.Stars(1), Is.EqualTo(3));
        }

        [Test]
        public void Stars_StayWithin0To3() {
            _progress.Record(1, 9);
            Assert.That(_progress.Stars(1), Is.EqualTo(3));
        }

        [Test]
        public void Recording_SavesAtOnce_AndAnotherSessionSeesIt() {   // a closed browser tab must not lose a win
            _progress.Record(3, 2);
            Assert.That(_store.Saves, Is.GreaterThan(0));
            var later = new Progress(_store);
            Assert.That(later.Stars(3), Is.EqualTo(2));
        }

        [Test]
        public void TheBikeColour_DefaultsToTheBikesOwn_AndIsRemembered() {
            Assert.That(_progress.BikeColour, Is.EqualTo(-1));
            _progress.BikeColour = 8;
            Assert.That(new Progress(_store).BikeColour, Is.EqualTo(8));
        }

        [Test]
        public void TheBike_DefaultsToTheDream_AndIsRemembered() {
            Assert.That(_progress.Bike, Is.EqualTo("Dream"));
            _progress.Bike = "Cub";
            Assert.That(new Progress(_store).Bike, Is.EqualTo("Cub"));
        }

        [Test]
        public void Volume_DefaultsToFull_AndStaysWithin0To1() {
            Assert.That(_progress.Volume, Is.EqualTo(1f));
            _progress.Volume = 1.7f;
            Assert.That(_progress.Volume, Is.EqualTo(1f));
            _progress.Volume = -1f;
            Assert.That(_progress.Volume, Is.EqualTo(0f));
        }

        [Test]
        public void Muting_SilencesTheGame_AndUnmutingBringsTheVolumeBack() {
            _progress.Volume = 0.6f;
            Assert.That(_progress.Loudness, Is.EqualTo(0.6f));
            _progress.Muted = true;
            Assert.That(new Progress(_store).Loudness, Is.EqualTo(0f), "remembered for the next visit");
            _progress.Muted = false;
            Assert.That(_progress.Loudness, Is.EqualTo(0.6f));
        }

        [Test]
        public void LowQuality_DefaultsToOff_AndIsRemembered() {
            Assert.That(_progress.LowQuality, Is.False);
            _progress.LowQuality = true;
            Assert.That(new Progress(_store).LowQuality, Is.True);
        }

        [Test]
        public void Quality_IsNotAChoiceUntilThePlayerPicksOne() {   // so each platform keeps its default quality level
            Assert.That(_progress.HasQualityChoice, Is.False);
            _progress.LowQuality = false;
            Assert.That(_progress.HasQualityChoice, Is.True);
        }

        [Test]
        public void CameraSetting_DefaultsOff_AndRoundTrips() {
            Assert.That(_progress.UseCamera, Is.False);
            _progress.UseCamera = true;
            Assert.That(new Progress(_store).UseCamera, Is.True);
        }

        [Test]
        public void TheInputChoice_IsAskedOnce_ThenRemembered() {   // the first Play asks; later ones go straight on
            Assert.That(_progress.HasInputChoice, Is.False);
            _progress.UseCamera = false;
            var later = new Progress(_store);
            Assert.That(later.HasInputChoice, Is.True);
            Assert.That(later.UseCamera, Is.False);
        }

        [Test]
        public void TheGuides_AreShownUntilDone_AndRemembered() {
            Assert.That(_progress.CameraGuideDone || _progress.KeyboardCardSeen, Is.False);
            _progress.CameraGuideDone = true;
            _progress.KeyboardCardSeen = true;
            var later = new Progress(_store);
            Assert.That(later.CameraGuideDone && later.KeyboardCardSeen, Is.True);
        }

        [Test]
        public void TheSave_CarriesItsVersion() {
            _progress.Record(1, 1);
            Assert.That(_store.GetInt("progress.version", 0), Is.EqualTo(Progress.Version));
        }

        [Test]
        public void ASaveFromANewerBuild_IsIgnored_NotMisread() {   // a downgrade must not crash or unlock levels
            _store.SetInt("progress.version", Progress.Version + 1);
            _store.SetInt("level.4.stars", 3);
            var progress = new Progress(_store);
            Assert.That(progress.IsOpen(5), Is.False);
            Assert.That(progress.Stars(4), Is.EqualTo(0));
        }
    }
}
