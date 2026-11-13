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
        public void Cover_RisesWhilePuttingOn_StaysFullWhileTakingOff_AndDropsOnLettingGo() {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Assert.That(raincoat.Cover, Is.Zero);
            Hold(raincoat, 2f);
            Assert.That(raincoat.Cover, Is.EqualTo(0.5f).Within(0.01f));
            Hold(raincoat, 0.02f, holding: false);
            Assert.That(raincoat.Cover, Is.Zero, "letting go resets the progress, so the cover too");
            Hold(raincoat, 4.02f);
            Hold(raincoat, 0.02f, holding: false);
            Hold(raincoat, 1f);
            Assert.That(raincoat.IsChanging, Is.True);
            Assert.That(raincoat.Cover, Is.EqualTo(1f), "dry until the coat is fully off");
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
        public void CanChange_OnlyRightAtTheCurb_WhenStopped() {
            var tuning = new BikeTuning();
            var raincoat = new RaincoatChange(new RaincoatTuning());
            float curb = tuning.MinLanePosition;
            float reach = new RaincoatTuning().CurbReach / tuning.LaneWidth;   // in lanes
            Assert.That(raincoat.CanChange(new BikeMotion(tuning, curb)), Is.True, "against the curb");
            Assert.That(raincoat.CanChange(new BikeMotion(tuning, curb + reach - 0.01f)), Is.True, "just inside the reach");
            Assert.That(raincoat.CanChange(new BikeMotion(tuning, curb + reach + 0.01f)), Is.False, "just outside the reach");
            Assert.That(raincoat.CanChange(new BikeMotion(tuning, 0f)), Is.False, "the middle of the curb lane is not the curb");
            Assert.That(raincoat.CanChange(new BikeMotion(tuning, 1f)), Is.False);
            var moving = new BikeMotion(tuning, curb);
            moving.Tick(1f, true, false, 0f);               // 3 m/s
            Assert.That(raincoat.CanChange(moving), Is.False, "moving");
            Assert.That(raincoat.IsNearCurb(moving), Is.True, "near the curb, just not stopped");
        }

        [Test]
        public void TickZero_ChangesNothing() {
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 1f);
            float progress = raincoat.Progress;
            raincoat.Tick(0f, true, true);
            Assert.That(raincoat.Progress, Is.EqualTo(progress));
        }

        [Test]
        public void Stop_CutsAChangeShort_AndKeepsWhatIsWorn() {   // the run ended mid-change: the bar must go
            var raincoat = new RaincoatChange(new RaincoatTuning());
            Hold(raincoat, 0.5f);
            Assume.That(raincoat.IsChanging, Is.True);
            raincoat.Stop();
            Assert.That(raincoat.IsChanging, Is.False);
            Assert.That(raincoat.Progress, Is.Zero);
            Assert.That(raincoat.IsWorn, Is.False, "half a change puts nothing on");
        }
    }
}
