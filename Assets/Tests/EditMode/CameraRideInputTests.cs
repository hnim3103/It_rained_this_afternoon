using ItRained.Player;
using NUnit.Framework;

namespace ItRained.Tests {
    public sealed class CameraRideInputTests {
        [Test]
        public void Merge_PressesWhatEitherSourcePresses() {
            RideCommands merged = CameraRideInput.Merge(new RideCommands { Throttle = true }, new RideCommands { HoldRaincoat = true, Brake = true });
            Assert.That(merged.Throttle && merged.HoldRaincoat && merged.Brake, Is.True);
            Assert.That(CameraRideInput.Merge(default, default).Throttle, Is.False);
        }

        [Test]
        public void Merge_TakesTheStrongerSteer() {
            Assert.That(CameraRideInput.Merge(new RideCommands { Steer = 1f }, new RideCommands { Steer = -0.4f }).Steer, Is.EqualTo(1f));
            Assert.That(CameraRideInput.Merge(new RideCommands { Steer = 0f }, new RideCommands { Steer = -0.4f }).Steer, Is.EqualTo(-0.4f));
        }
    }
}
