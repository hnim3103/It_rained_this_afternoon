using System;
using UnityEngine;

namespace ItRained.Weather {
    /// <summary>Seeded weather cycle: clear → warning (maybe a false alarm) → rain, which changes intensity or stops without warning.</summary>
    public sealed class WeatherMachine {
        private const float MinPhaseTime = 0.01f; // s; keeps a zero-length range from looping forever

        private readonly WeatherSettings _settings;
        private readonly System.Random _random;

        public WeatherMachine(WeatherSettings settings, int seed) {
            _settings = settings;
            _random = new System.Random(seed);
            Phase = WeatherPhase.Clear;
            Level = WeatherLevel.Clear;
            Forecast = WeatherLevel.Clear;
            PhaseTimeLeft = Roll(_settings.ClearTime);
        }

        public event Action<WeatherPhase, WeatherLevel> Changed;

        public WeatherPhase Phase { get; private set; }
        public WeatherLevel Level { get; private set; } // what wets the rider
        public WeatherLevel Forecast { get; private set; } // during a warning; what is coming, Clear for a false alarm
        public bool Thunder { get; private set; }
        public float Darkness { get; private set; } // 0-1, visuals only
        public float PhaseTimeLeft { get; private set; }

        public void Tick(float dt) {
            float left = dt;
            while (left > 0f) {
                float step = Mathf.Min(left, PhaseTimeLeft); // never step past a transition
                UpdateDarkness(step);
                PhaseTimeLeft -= step;
                left -= step;
                if (PhaseTimeLeft <= 0f) {
                    Advance();
                }
            }
        }


        private void UpdateDarkness(float step) {
            switch (Phase) {
                case WeatherPhase.Warning:
                    Darkness = Mathf.MoveTowards(Darkness, 1f, step / _settings.WarningTime);
                    break;
                case WeatherPhase.Raining:
                    Darkness = 1f;
                    break;
                default:
                    float linger = _settings.CloudLingerTime;
                    Darkness = linger > 0f ? Mathf.MoveTowards(Darkness, 0f, step / linger) : 0f;
                    break;
            }
        }

        // Random draws happen only here, always in the same order, so a seed replays exactly.
        private void Advance() {
            switch (Phase) {
                case WeatherPhase.Clear:
                    if (TotalWeight(WeatherLevel.Clear) <= 0f) {
                        PhaseTimeLeft = Roll(_settings.ClearTime); // no rain configured: stay clear, no event
                        return;
                    }

                    WeatherLevel apparent = PickLevel(WeatherLevel.Clear);
                    Thunder = apparent == WeatherLevel.Rain || apparent == WeatherLevel.Downpour;
                    Forecast = _random.NextDouble() < _settings.FalseAlarmChance ? WeatherLevel.Clear : apparent;
                    Phase = WeatherPhase.Warning;
                    PhaseTimeLeft = Mathf.Max(MinPhaseTime, _settings.WarningTime);
                    break;

                case WeatherPhase.Warning:
                    Thunder = false;
                    if (Forecast == WeatherLevel.Clear) {
                        Phase = WeatherPhase.Clear;
                        PhaseTimeLeft = Roll(_settings.ClearTime);
                    }
                    else {
                        Phase = WeatherPhase.Raining;
                        Level = Forecast;
                        PhaseTimeLeft = Roll(_settings.RainTime);
                    }
                    break;

                default: // Raining
                    bool change = _random.NextDouble() < _settings.IntensityChangeChance;
                    if (change && TotalWeight(Level) > 0f) {
                        Level = PickLevel(Level);
                        PhaseTimeLeft = Roll(_settings.RainTime);
                    }
                    else {
                        Phase = WeatherPhase.Clear;
                        Level = WeatherLevel.Clear;
                        Forecast = WeatherLevel.Clear;
                        PhaseTimeLeft = Roll(_settings.ClearTime);
                    }
                    break;
            }

            Changed?.Invoke(Phase, Level);
        }


        private float Roll(Core.FloatRange range) => Mathf.Max(MinPhaseTime, range.Roll(_random));

        // Sum of the rain weigts, leaving out one level (Clear leaves out nothing).
        private float TotalWeight(WeatherLevel exclude) {
            float total = 0f;
            for (var level = WeatherLevel.Drizzle; level <= WeatherLevel.Downpour; level++) {
                if (level != exclude) {
                    total += _settings.RainWeight(level);
                }
            }
            return total;
        }

        private WeatherLevel PickLevel(WeatherLevel exclude) {
            float roll = (float)_random.NextDouble() * TotalWeight(exclude);
            WeatherLevel picked = WeatherLevel.Downpour;
            for (var level = WeatherLevel.Drizzle; level <= WeatherLevel.Downpour; level++) {
                if (level == exclude || _settings.RainWeight(level) <= 0f) {
                    continue;
                }
                picked = level;
                roll -= _settings.RainWeight(level);
                if (roll < 0f) {
                    break;
                }
            }
            return picked;
        }
    }
}