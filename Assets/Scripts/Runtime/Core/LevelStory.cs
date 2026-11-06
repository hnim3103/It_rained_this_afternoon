using System.Collections.Generic; // IReadOnlyList
using ItRained.Weather; // TimeOfday
using UnityEngine;

namespace ItRained.Core {
    [CreateAssetMenu(menuName = "It Rained/Level Story", fileName = "LevelStory")]
    public sealed class LevelStory : ScriptableObject {
        [SerializeField] private GameObject _destination;
        [SerializeField] private StoryActor[] _cast = new StoryActor[0];
        [SerializeField] private TimeOfDay _timeOfDay;
        [SerializeField, TextArea] private string _perfectLine = "";
        [SerializeField, TextArea] private string _wetLine = "";
        [SerializeField, TextArea] private string _coatedLine = "";

        public GameObject Destination => _destination;
        public IReadOnlyList<StoryActor> Cast => _cast;
        public TimeOfDay TimeOfDay => _timeOfDay;

        public string Line(ArrivalReaction reaction) => reaction switch {
            ArrivalReaction.Wet => _wetLine,
            ArrivalReaction.Coated => _coatedLine,
            _ => _perfectLine,
        };

        internal void Configure(GameObject destination, StoryActor[] cast, TimeOfDay timeOfDay,
            string perfectLine, string wetLine, string coatedLine) {
            _destination = destination;
            _cast = cast;
            _timeOfDay = timeOfDay;
            _perfectLine = perfectLine;
            _wetLine = wetLine;
            _coatedLine = coatedLine;
        }
    }
}