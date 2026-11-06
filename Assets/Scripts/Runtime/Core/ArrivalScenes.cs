using ItRained.Weather;

namespace ItRained.Core {
    /// <summary>Picks the arrival reaction: a raincoat on a dry day beats being wet, which beats arriving fine.</summary>
    public static class ArrivalReactions {
        public static ArrivalReaction Pick(bool coatWorn, WeatherLevel weather, float wetness, float wetLimit, float wetShare) {
            if (coatWorn && weather == WeatherLevel.Clear) {
                return ArrivalReaction.Coated;
            }
            return wetness >= wetLimit * wetShare ? ArrivalReaction.Wet : ArrivalReaction.Perfect;
        }
    }
}
