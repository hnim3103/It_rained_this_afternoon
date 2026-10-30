using ItRained.Player;
using ItRained.Weather;

namespace ItRained.Tests.Balance {
    /// <summary>A scripted rider: looks at the bike, the sky and the raincoat, and picks this frame's controls.</summary>
    public interface IRiderPolicy {
        RiderInput Decide(BikeMotion bike, WeatherMachine weather, RaincoatChange raincoat);
    }
}
