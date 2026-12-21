using System;
using ItRained.Player;
using ItRained.Weather;
using UnityEngine;

namespace ItRained.Tests.Balance {
    /// <summary>The scripted riders the balance tests compare.</summary>
    public static class RiderPolicies {
        // The Fun Race's bike with nobody steering: full throttle wherever it starts (the curb lane, the slowest).
        public static readonly IRiderPolicy ThrottleOnly = new Policy((bike, weather, raincoat) => new RiderInput { Throttle = true });

        // Lane 1 at full throttle, never touches the raincoat.
        public static readonly IRiderPolicy MiddleLaneNoStops = new Policy((bike, weather, raincoat) =>
            new RiderInput { Throttle = true, Steer = SteerToward(bike, 1f) });

        // Lane 2 at full throttle, never touches the raincoat.
        public static readonly IRiderPolicy OuterLaneNoStops = new Policy((bike, weather, raincoat) =>
            new RiderInput { Throttle = true, Steer = SteerToward(bike, 2f) });

        // Rides lane 2; coats up for thundering warnings and Rain or worse, rides drizzle uncoated (the spec's rider).
        public static readonly IRiderPolicy Careful = CoatingFrom(WeatherLevel.Rain);

        // Same, but also coats up for drizzle and every warning; separates the drizzle finding from the rest.
        public static readonly IRiderPolicy CarefulInDrizzle = CoatingFrom(WeatherLevel.Drizzle);

        private static IRiderPolicy CoatingFrom(WeatherLevel minLevel) => new Policy((bike, weather, raincoat) => {
            // Thunder only comes with a Rain or Downpour warning; a silent warning means drizzle (or a false alarm).
            bool wantCoat = (weather.Phase == WeatherPhase.Warning && (weather.Thunder || minLevel == WeatherLevel.Drizzle))
                || (weather.Phase == WeatherPhase.Raining && weather.Level >= minLevel);
            if (raincoat.IsChanging) {
                // Keeps holding while the change is still wanted; lets go when a false alarm clears mid-change.
                return new RiderInput { HoldRaincoat = wantCoat != raincoat.IsWorn };
            }

            if (wantCoat != raincoat.IsWorn) {
                bool nearCurb = raincoat.IsNearCurb(bike);
                return new RiderInput {
                    Throttle = !nearCurb,
                    Brake = nearCurb,
                    Steer = nearCurb ? 0f : SteerToward(bike, -1f),   // past the edge; the edge easing glides it onto the curb
                    HoldRaincoat = raincoat.CanChange(bike),
                };
            }

            return new RiderInput { Throttle = true, Steer = SteerToward(bike, 2f) };
        });

        // The spec's clamp(3 × error) overshoots with heading-based steering, so this picks a heading toward the target
        // lane, eases it off near the lane, and turns toward that heading.
        private static float SteerToward(BikeMotion bike, float targetLane) {
            float wantedHeading = Mathf.Clamp((targetLane - bike.LanePosition) * 40f, -20f, 20f);
            return Mathf.Clamp((wantedHeading - bike.Heading) / 10f, -1f, 1f);
        }

        private sealed class Policy : IRiderPolicy {
            private readonly Func<BikeMotion, WeatherMachine, RaincoatChange, RiderInput> _decide;
            private bool _heldLastFrame;

            public Policy(Func<BikeMotion, WeatherMachine, RaincoatChange, RiderInput> decide) {
                _decide = decide;
            }

            public RiderInput Decide(BikeMotion bike, WeatherMachine weather, RaincoatChange raincoat) {
                RiderInput input = _decide(bike, weather, raincoat);
                // A finished change needs E released before the next one starts (RaincoatChange), as a player would.
                if (input.HoldRaincoat && !raincoat.IsChanging && _heldLastFrame) {
                    input.HoldRaincoat = false;
                }
                _heldLastFrame = input.HoldRaincoat;
                return input;
            }
        }
    }
}
