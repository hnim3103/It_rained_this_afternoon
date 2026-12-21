using System.Collections.Generic;
using ItRained.Weather;
using ItRained.Traffic;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>One level's numbers (GDD §6); one asset per level in Data/Levels.</summary>
    [CreateAssetMenu(menuName = "It Rained/Level Config", fileName = "Level")]
    public sealed class LevelConfig : ScriptableObject {
        [SerializeField, Range(1, 7)] private int _number = 1;
        [SerializeField] private string _title = "";
        [SerializeField, TextArea] private string _intro = "";
        [SerializeField, TextArea, Tooltip("Minh to himself on the intro card, one line per Enter; none = the intro line")]
        private string[] _monologue = new string[0];
        [SerializeField, Min(1f), Tooltip("m")] private float _distance = 800f;
        [SerializeField, Min(1f), Tooltip("s")] private float _timeLimit = 120f;
        [SerializeField, Range(1f, 100f)] private float _wetLimit = 70f;
        [SerializeField, Range(1f, 100f)] private float _embarrassmentLimit = 60f;
        [SerializeField, Min(0f), Tooltip("vehicles per second")] private float _trafficDensity = 0.8f;
        [SerializeField] private WeatherSettings _weather = new WeatherSettings();
        [SerializeField] private TrafficSettings _traffic = new TrafficSettings();
        [SerializeField] private LevelStory _story;
        [SerializeField, Tooltip("Đua Vui, for children: the bike rides itself, steering is the only control, every ride ends at the finish, and the race starts over for the next child")]
        private bool _funRace;

        public int Number => _number;
        public string Title => _title;
        public string Intro => _intro;
        public IReadOnlyList<string> Monologue => _monologue;
        public float Distance => _distance;
        public float TimeLimit => _timeLimit;
        public float WetLimit => _wetLimit;
        public float EmbarrassmentLimit => _embarrassmentLimit;
        public float TrafficDensity => _trafficDensity;
        public WeatherSettings Weather => _weather;
        public TrafficSettings Traffic => _traffic;
        public LevelStory Story => _story;
        public bool IsFunRace => _funRace;

        // Only the editor seeder fills assets from the GDD tables.
        internal void Configure(int number, string title, string intro, float distance, float timeLimit,
            float wetLimit, float embarrassmentLimit, float trafficDensity, WeatherSettings weather, TrafficSettings traffic) {
            _number = number;
            _title = title;
            _intro = intro;
            _distance = distance;
            _timeLimit = timeLimit;
            _wetLimit = wetLimit;
            _embarrassmentLimit = embarrassmentLimit;
            _trafficDensity = trafficDensity;
            _weather = weather;
            _traffic = traffic;
        }
    }
}
