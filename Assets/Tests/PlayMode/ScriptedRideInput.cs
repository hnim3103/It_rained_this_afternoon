using ItRained.Player;

namespace ItRained.Tests {
    /// <summary>Test stand-in for the keyboard: returns whatever commands the test sets.</summary>
    public sealed class ScriptedRideInput : RideInputSource {
        public RideCommands Commands;

        public override RideCommands Read() => Commands;
    }
}
