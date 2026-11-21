using System.Collections.Generic;
using ItRained.Weather;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>How a level ends (Docs/story_plan.md): the destination set, who waits there, the light, and one scene per outcome.</summary>
    [CreateAssetMenu(menuName = "It Rained/Level Story", fileName = "LevelStory")]
    public sealed class LevelStory : ScriptableObject {
        [SerializeField] private GameObject _destination;
        [SerializeField] private StoryActor[] _cast = new StoryActor[0];
        [SerializeField] private TimeOfDay _timeOfDay;
        [SerializeField, Tooltip("written on the destination's sign")] private string _signText = "";
        [SerializeField, Tooltip("the segment prefabs of this level's street, at least three; none = the scene's own")]
        private Transform[] _streetSegments = new Transform[0];
        [Header("Shot 1: inside the set, looking out (set space: facade at z 0, street toward +Z)")]
        [SerializeField] private Vector3 _cameraPosition = new Vector3(0f, 1.5f, -3f);
        [SerializeField] private Vector3 _cameraLookAt = new Vector3(0f, 1f, 4f);
        [Header("Scenes")]
        [SerializeField] private ArrivalSceneData _victory = new ArrivalSceneData(new SceneLine[0]);
        [SerializeField] private ArrivalSceneData _late = new ArrivalSceneData(new SceneLine[0]);
        [SerializeField] private ArrivalSceneData _soaked = new ArrivalSceneData(new SceneLine[0]);
        [SerializeField] private ArrivalSceneData _embarrassed = new ArrivalSceneData(new SceneLine[0]);

        public GameObject Destination => _destination;
        public IReadOnlyList<StoryActor> Cast => _cast;
        public TimeOfDay TimeOfDay => _timeOfDay;
        public string SignText => _signText;
        public IReadOnlyList<Transform> StreetSegments => _streetSegments;
        public Vector3 CameraPosition => _cameraPosition;
        public Vector3 CameraLookAt => _cameraLookAt;

        public ArrivalSceneData Scene(ArrivalScene scene) => scene switch {
            ArrivalScene.Late => _late,
            ArrivalScene.Soaked => _soaked,
            ArrivalScene.Embarrassed => _embarrassed,
            _ => _victory,
        };

        // Only the editor seeder and tests fill stories.
        internal void Configure(GameObject destination, StoryActor[] cast, TimeOfDay timeOfDay, ArrivalSceneData victory,
            ArrivalSceneData late, ArrivalSceneData soaked, ArrivalSceneData embarrassed) {
            _destination = destination;
            _cast = cast;
            _timeOfDay = timeOfDay;
            _victory = victory;
            _late = late;
            _soaked = soaked;
            _embarrassed = embarrassed;
        }

        internal void ConfigureSign(string text) => _signText = text;

        internal void ConfigureStreet(Transform[] segments) => _streetSegments = segments;

        internal void ConfigureCamera(Vector3 position, Vector3 lookAt) {
            _cameraPosition = position;
            _cameraLookAt = lookAt;
        }
    }
}
