using ItRained.Player;
using NUnit.Framework;
using UnityEngine;

namespace ItRained.Tests {
    public sealed class RaincoatChangeTests {
        private const float Dt = 0.02f;

        private static void Hold(RaincoatChange raincoat, float seconds, bool holding = true, bool canChange = true) {
            int steps = Mathf.RoundToInt(seconds / Dt);
            for (int i = 0; i < steps; i++) {
                raincoat.Tick(Dt, holding, canChange);
            }
        }

        [Test]
        public void PuttingOn_Takes4SecondsOfHolding() {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 3.9f);
            Assert.That(raincoat.IsWorn, Is.False);
            Assert.That(raincoat.Progress, Is.EqualTo(0.975f).Within(0.01f));
            Hold(raincoat, 0.12f);
            Assert.That(raincoat.IsWorn, Is.True);
        }

        [Test]
        public void TakingOff_Takes2SecondsOfHolding() {
            var raincoat = new RaincoatChange(new RaincoatTuning(), startWorn: true);
            Hold(raincoat, 1.9f);
            Assert.That(raincoat.IsWorn, Is.True);
            Hold(raincoat, 0.12f);
            Assert.That(raincoat.IsWorn, Is.False);
        }

        [Test]
        public void Releasing_ResetsTheProgress() {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 3f);
            Hold(raincoat, Dt, holding: false);
            Assert.That(raincoat.Progress, Is.EqualTo(0f));
            Assert.That(raincoat.IsChanging, Is.False);
            Hold(raincoat, 3f);
            Assert.That(raincoat.IsWorn, Is.False);
        }

        [Test]
        public void Holding_DoesNothingUnlessTheBikeCanChange() {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 5f, canChange: false);
            Assert.That(raincoat.IsChanging, Is.False);
            Assert.That(raincoat.IsWorn, Is.False);
        }

        [Test]
        public void HoldingBeforeTheBikeStops_StartsAsSoonAsItStops() {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 1f, canChange: false);
            Hold(raincoat, 4.02f);
            Assert.That(raincoat.IsWorn, Is.True);
        }

        [Test]
        public void HoldingThroughCompletion_DoesNotStartTheOppositeChange() {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 4.02f);
            Hold(raincoat, 3f);
            Assert.That(raincoat.IsWorn, Is.True);
            Assert.That(raincoat.IsChanging, Is.False);
            Hold(raincoat, Dt, holding: false);
            Hold(raincoat, 2.02f);
            Assert.That(raincoat.IsWorn, Is.False);
        }

        [Test]
        public void Completed_ReportsTheNewState() {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            bool? reported = null;
            raincoat.Completed += worn => reported = worn;
            Hold(raincoat, 4.02f);
            Assert.That(reported, Is.True);
        }

        [Test]
        public void CanChange_OnlyAtTheCurb_WhenStopped() {
            var tuning = new BikeTuning();
            Assert.That(RaincoatChange.CanChange(new BikeMotion(tuning, 0f)), Is.True);
            Assert.That(RaincoatChange.CanChange(new BikeMotion(tuning, 0.4f)), Is.True);    // centre still in the curb lane
            Assert.That(RaincoatChange.CanChange(new BikeMotion(tuning, 0.6f)), Is.False);   // centre over the line, in lane 1
            Assert.That(RaincoatChange.CanChange(new BikeMotion(tuning, 1f)), Is.False);
            var moving = new BikeMotion(tuning, 0f);
            moving.Tick(1f, true, false, 0f);               // 3 m/s
            Assert.That(RaincoatChange.CanChange(moving), Is.False);
        }

        [Test]
        public void TickZero_ChangesNothing() {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 1f);
            float progress = raincoat.Progress;
            raincoat.Tick(0f, true, true);
            Assert.That(raincoat.Progress, Is.EqualTo(progress));
        }
    }
}
