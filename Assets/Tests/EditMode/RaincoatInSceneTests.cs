using System.Collections.Generic;
using System.Linq;
using ItRained.Core;
using ItRained.Player;
using ItRained.Weather;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    /// <summary>The raincoat, the bike lock and both stats wired the way GameManager ticks them each frame.</summary>
    public sealed class RaincoatInSceneTests {
        private const float Dt = 0.02f;

        private GameTuning _tuning;
        private LevelConfig _level;
        private GameObject _host;
        private BikeController _bike;
        private RaincoatController _raincoat;
        private PlayerStatus _status;
        private readonly List<bool> _coatChanges = new List<bool>();

        [SetUp]
        public void SetUp() {
            _tuning = ScriptableObject.CreateInstance<GameTuning>();   // code defaults: 4 s on, 2 s off
            _level = TestAssets.Levels()[0];
            _host = new GameObject("Player");
            _bike = _host.AddComponent<BikeController>();
            _raincoat = _host.AddComponent<RaincoatController>();
            _status = _host.AddComponent<PlayerStatus>();

            _bike.Begin(_tuning);
            _raincoat.Begin(_tuning);
            _status.Begin(_tuning, _level);
            _coatChanges.Clear();
            _raincoat.CoatChanged += _coatChanges.Add;
            PullOverToTheCurb();   // the bike starts mid-lane, which is not close enough
        }

        private void PullOverToTheCurb() {
            for (int i = 0; i < 500 && !_raincoat.Change.CanChange(_bike.Motion); i++) {
                bool nearCurb = _raincoat.Change.IsNearCurb(_bike.Motion);
                Ride(Dt, new RideCommands { Throttle = !nearCurb, Brake = nearCurb, Steer = nearCurb ? 0f : -1f });
            }
            Assume.That(_raincoat.Change.CanChange(_bike.Motion), Is.True, "setup: stopped at the curb");
        }

        [TearDown]
        public void TearDown() {
            Object.DestroyImmediate(_host);
            Object.DestroyImmediate(_tuning);
        }

        // GameManager's frame order: raincoat (locks the bike) → bike → status.
        private void Ride(float seconds, RideCommands commands, WeatherLevel weather = WeatherLevel.Clear) {
            int frames = Mathf.RoundToInt(seconds / Dt);
            for (int i = 0; i < frames; i++) {
                _raincoat.Tick(Dt, commands.HoldRaincoat, _bike.Motion);
                _bike.Tick(Dt, commands);
                _status.Tick(Dt, weather, _bike.Motion.Speed, _raincoat.Change.Cover);
            }
        }

        private static RideCommands HoldE => new RideCommands { HoldRaincoat = true };

        [Test]
        public void Begin_UsesTheLevelLimits() {
            Assert.That(_status.Meter.WetLimit, Is.EqualTo(_level.WetLimit));
            Assert.That(_status.Meter.EmbarrassmentLimit, Is.EqualTo(_level.EmbarrassmentLimit));
            Assert.That(_raincoat.Change.IsWorn, Is.False);
        }

        [Test]
        public void StoppedAtTheCurb_HoldingEFor4Seconds_PutsTheCoatOn() {
            Ride(3.9f, HoldE);
            Assert.That(_raincoat.Change.IsWorn, Is.False);
            Assert.That(_raincoat.Change.Progress, Is.EqualTo(3.9f / 4f).Within(0.01f));

            Ride(0.2f, HoldE);
            Assert.That(_raincoat.Change.IsWorn, Is.True);
            Assert.That(_coatChanges, Is.EqualTo(new[] { true }), "CoatChanged fires once, with the coat on");
        }

        [Test]
        public void TakingTheCoatOff_Takes2Seconds() {
            Ride(4.1f, HoldE);
            Ride(Dt, new RideCommands());   // E must be released between changes
            Ride(1.9f, HoldE);
            Assert.That(_raincoat.Change.IsWorn, Is.True);
            Ride(0.2f, HoldE);
            Assert.That(_raincoat.Change.IsWorn, Is.False);
            Assert.That(_coatChanges, Is.EqualTo(new[] { true, false }));
        }

        [Test]
        public void ReleasingE_ResetsTheProgress() {
            Ride(2f, HoldE);
            Ride(Dt, new RideCommands());
            Assert.That(_raincoat.Change.IsChanging, Is.False);
            Assert.That(_raincoat.Change.Progress, Is.EqualTo(0f));
        }

        [Test]
        public void Moving_HoldingEDoesNothing() {
            Ride(2f, new RideCommands { Throttle = true });
            Ride(0.5f, new RideCommands { Throttle = true, HoldRaincoat = true });
            Assert.That(_raincoat.Change.IsChanging, Is.False);
            Assert.That(_bike.Motion.Speed, Is.GreaterThan(1f));
        }

        [Test]
        public void StoppedAwayFromTheCurb_HoldingEDoesNothing() {
            Ride(3f, new RideCommands { Throttle = true, Steer = 1f });   // drift out of the curb lane
            Ride(3f, new RideCommands { Brake = true });
            Assume.That(_bike.Motion.Lane, Is.GreaterThan(0), "setup: the bike left the curb lane");
            Assume.That(_bike.Motion.IsStopped, Is.True, "setup: the bike stopped");

            Ride(1f, HoldE);
            Assert.That(_raincoat.Change.IsChanging, Is.False);
        }

        [Test]
        public void StoppedInTheMiddleOfTheCurbLane_HoldingEDoesNothing() {
            _bike.Begin(_tuning);   // back to the start: stopped, in the curb lane's centre, 1.26 m from the curb
            Ride(1f, HoldE);
            Assert.That(_raincoat.Change.IsChanging, Is.False);
        }

        [Test]
        public void TheBikeIsLockedWhileTheCoatChanges() {
            Ride(2f, new RideCommands { Throttle = true, HoldRaincoat = true });
            Assert.That(_raincoat.Change.IsChanging, Is.True);
            Assert.That(_bike.Motion.IsLocked, Is.True);
            Assert.That(_bike.Motion.Speed, Is.EqualTo(0f));
        }

        [Test]
        public void TheBikeIsFreeAgainOnceTheChangeEnds() {
            Ride(4.1f, HoldE);
            Ride(1f, new RideCommands { Throttle = true });
            Assert.That(_bike.Motion.IsLocked, Is.False);
            Assert.That(_bike.Motion.Speed, Is.GreaterThan(1f));
        }

        [Test]
        public void ThePutOnLetsHalfTheRainThrough_TheTakeOffNone() {   // development plan §8 question 1
            float before = _status.Meter.Wetness;
            Ride(4.1f, HoldE, WeatherLevel.Rain);
            float duringPutOn = _status.Meter.Wetness - before;
            Assert.That(duringPutOn, Is.InRange(7f, 9f), "the cover rises with the progress: half of 4 s at 4/s");

            Ride(Dt, new RideCommands(), WeatherLevel.Rain);
            before = _status.Meter.Wetness;
            Ride(2.04f, HoldE, WeatherLevel.Rain);   // just past the 2 s, so almost no uncovered frames
            Assume.That(_raincoat.Change.IsWorn, Is.False, "setup: the coat came off");
            float duringTakeOff = _status.Meter.Wetness - before;
            Assert.That(duringTakeOff, Is.LessThan(1f), "fully covered until the 2 s finish");
        }

        [Test]
        public void TheCoatInClearWeather_RaisesEmbarrassment() {
            Ride(4.1f, HoldE);
            float before = _status.Meter.Embarrassment;
            Ride(1f, new RideCommands());
            Assert.That(_status.Meter.Embarrassment - before, Is.EqualTo(3f).Within(0.1f));   // 3/s in clear weather
            Assert.That(_coatChanges.Last(), Is.True);
        }
    }
}
