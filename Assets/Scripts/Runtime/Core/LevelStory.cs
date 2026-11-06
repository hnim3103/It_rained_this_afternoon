using System.Collections.Generic; // IReadOnlyList
using ItRained.Weather; // TimeOfday
using UnityEngine;

namespace ItRained.Core {
    [CreateAssetMenu(menuName = "It Rained/Level Story", fileName = "LevelStory")]
    public sealed class LevelStory : ScriptableObject {
        [SerializeField] private GameObject _destination;
        [SerializeField] private StoryActor[] _cast = new StoryActor[0];
        [SerializeField] private TimeOfDay _timeOfDay;
        [SerializeField, TextArea] private string _victoryLine = "";
        [SerializeField, TextArea] private string _lateLine = "";
        [SerializeField, TextArea] private string _soakedLine = "";
        [SerializeField, TextArea] private string _embarrassedLine = "";

        public GameObject Destination => _destination;
        public IReadOnlyList<StoryActor> Cast => _cast;
        public TimeOfDay TimeOfDay => _timeOfDay;

        public string Line(ArrivalScene scene) => scene switch {
            ArrivalScene.Late => _lateLine,
            ArrivalScene.Soaked => _soakedLine,
            ArrivalScene.Embarrassed => _embarrassedLine,
            _ => _victoryLine,
        };

        internal void Configure(GameObject destination, StoryActor[] cast, TimeOfDay timeOfDay,
            string victoryLine, string lateLine, string soakedLine, string embarrassedLine) {
            _destination = destination;
            _cast = cast;
            _timeOfDay = timeOfDay;
            _victoryLine = victoryLine;
            _lateLine = lateLine;
            _soakedLine = soakedLine;
            _embarrassedLine = embarrassedLine;
        }
    }
}