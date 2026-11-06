using System.Collections.Generic;
using ItRained.Core;
using ItRained.Traffic;
using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>
    /// Films the arrival scene (Docs/story_plan.md §7): from behind the person waiting while the stand-in bike rides in
    /// with Minh on it, Minh getting off beside it, his close-up, then each line framed over his shoulder onto its
    /// speaker — in the cut's own place for the lines said there.
    /// </summary>
    public sealed class CutsceneDirector : MonoBehaviour {
        private const float CutDepth = -200f;   // m: the cut's place is built under the street, out of every other shot

        [SerializeField] private Transform _camera;
        [SerializeField] private GameObject _cockpit;
        [SerializeField, Tooltip("a Motorbike traffic prefab in the scene: the player's bike seen from outside")] private TrafficVehicle _standIn;
        [SerializeField, Tooltip("Minh, helmet on")] private GameObject _minh;
        [SerializeField, Tooltip("Minh in his poncho")] private GameObject _minhPoncho;
        [Header("Minh, in the bike's space")]
        [SerializeField, Tooltip("his feet's origin while seated")] private Vector3 _seat = new Vector3(0f, -0.1f, -0.2f);
        [SerializeField, Tooltip("where he stands once off, toward the curb (+X)")] private Vector3 _beside = new Vector3(0.9f, 0f, 0.4f);
        [Header("Framing")]
        [SerializeField, Tooltip("m: eye and head height of a standing person")] private float _headHeight = 1.5f;
        [SerializeField, Tooltip("shot 1, in the space of the person waiting: behind them, over their shoulder")] private Vector3 _behindWaiter = new Vector3(0.45f, 1.75f, -1.4f);
        [SerializeField, Tooltip("shot 1 holds here, in the waiter's space: the curb in front of them, where the bike stops")] private Vector3 _parkingSpot = new Vector3(0f, 1f, 2.5f);
        [SerializeField, Tooltip("the close-up camera, in Minh's space: in front of his visor")] private Vector3 _closeUp = new Vector3(0.25f, 1.55f, 1.5f);
        [SerializeField, Tooltip("over Minh's shoulder, in the space of Minh facing the speaker")] private Vector3 _overShoulder = new Vector3(-0.5f, 1.75f, -1f);
        [Header("Inside lights: the sets' ceilings do not glow")]
        [SerializeField] private Color _interiorColor = new Color(1f, 0.95f, 0.85f);
        [SerializeField, Min(0f)] private float _interiorIntensity = 6f;
        [SerializeField, Min(0f)] private float _interiorRange = 9f;
        [SerializeField, Tooltip("set space: under the ceiling, behind the front")] private Vector3 _interiorAt = new Vector3(0f, 2.7f, -2.5f);

        private readonly List<GameObject> _spawned = new List<GameObject>();
        private readonly List<Transform> _cutCast = new List<Transform>();
        private LevelStory _story;
        private ArrivalSceneData _scene;
        private Pose _set;
        private Transform _cut;
        private Transform _cutMinh;

        internal Transform Minh { get; private set; }   // tests
        internal TrafficVehicle StandIn => _standIn;

        public void Begin() {
            foreach (GameObject spawned in _spawned) {
                if (spawned != null) {   // a set's light goes with the set when the stage clears it
                    Destroy(spawned);
                }
            }
            _spawned.Clear();
            _cutCast.Clear();
            Minh = null;
            _cut = null;
            _standIn.gameObject.SetActive(false);
            _cockpit.SetActive(true);
        }

        /// <summary>Starts filming: the story and scene may be null (a level without a story gets the default shots).</summary>
        public void Play(Transform bike, bool coatWorn, LevelStory story, ArrivalSceneData scene, Pose set, Transform setInstance) {
            Begin();
            _story = story;
            _scene = scene;
            _set = set;
            _cockpit.SetActive(false);
            _standIn.gameObject.SetActive(true);
            _standIn.Dress(0, coatWorn); // look 0 is the Dream, like the player's cockpit
            _standIn.HideRider();
            GameObject minh = coatWorn ? _minhPoncho : _minh;
            Minh = Spawn(minh, bike.TransformPoint(_seat), bike.rotation).transform;
            if (setInstance != null) {
                Light(setInstance, _interiorAt);
            }
            if (scene != null && scene.CutSet != null) {
                _cut = Spawn(scene.CutSet, new Vector3(set.position.x, CutDepth, set.position.z), Quaternion.identity).transform;
                Light(_cut, new Vector3(0f, 2.6f, 0f));
                foreach (StoryActor actor in scene.CutCast) {
                    _cutCast.Add(Spawn(actor.Prefab, _cut.TransformPoint(actor.Position), _cut.rotation * Quaternion.Euler(0f, actor.Yaw, 0f)).transform);
                }
                _cutMinh = Spawn(minh, _cut.TransformPoint(scene.CutMinh), _cut.rotation).transform;
            }
            Seat(Minh, 1f);
        }

        public void Apply(CutsceneTimeline timeline, Transform bike, IReadOnlyList<Transform> cast) {
            _standIn.transform.SetPositionAndRotation(bike.position, bike.rotation);
            Vector3 lookOut = _story != null ? _story.CameraLookAt : new Vector3(0f, 1f, 4f);
            Vector3 inside = _story != null ? _story.CameraPosition : new Vector3(0f, 1.5f, -3f);
            // Shot 1 (designer, 2026-11-06): a still shot from behind the person waiting, past them at the curb, so the
            // bike rides in from the left and stops in front of them; a set with nobody waiting falls back to the inside camera.
            bool waiter = cast != null && cast.Count > 0;
            Vector3 shotFrom = waiter ? cast[0].TransformPoint(_behindWaiter) : SetPoint(inside);
            Vector3 shotAt = waiter ? cast[0].TransformPoint(_parkingSpot) : SetPoint(lookOut);
            switch (timeline.Phase) {
                case CutscenePhase.RideIn:
                    PlaceOnBike(bike);
                    Shoot(shotFrom, shotAt);
                    break;
                case CutscenePhase.Dismount:
                    float t = Smooth(timeline.PhaseProgress);
                    Vector3 seat = bike.TransformPoint(_seat);
                    Vector3 beside = bike.TransformPoint(_beside);
                    Minh.SetPositionAndRotation(Vector3.Lerp(seat, beside, t) + Vector3.up * Mathf.Sin(t * Mathf.PI) * 0.15f,
                        Quaternion.Slerp(bike.rotation, FacingSet(beside), t));
                    Seat(Minh, 1f - t);
                    Shoot(shotFrom, shotAt);
                    break;
                case CutscenePhase.CloseUp:
                    Stand(bike);
                    Shoot(Minh.TransformPoint(_closeUp), Minh.position + Vector3.up * _headHeight);
                    break;
                case CutscenePhase.Lines:
                    Stand(bike);
                    FrameLine(timeline.Line, cast);
                    break;
            }
        }

        private void FrameLine(int line, IReadOnlyList<Transform> cast) {
            bool inCut = _scene != null && _scene.InCut(line);
            int speaker = _scene != null ? _scene.Lines[line].Speaker : -1;
            IReadOnlyList<Transform> people = inCut ? _cutCast : cast;
            Transform listener = inCut ? _cutMinh : Minh;
            if (speaker < 0 || speaker >= people.Count) {   // a caption: the wide shot of the place
                if (inCut) {
                    Shoot(_cut.TransformPoint(_scene.CutCamera), _cut.position + Vector3.up);
                }
                return;
            }
            Vector3 head = people[speaker].position + Vector3.up * _headHeight;
            Vector3 toSpeaker = head - listener.position;
            toSpeaker.y = 0f;
            Quaternion facing = Quaternion.LookRotation(toSpeaker.sqrMagnitude > 1e-4f ? toSpeaker : listener.forward);
            Shoot(listener.position + facing * _overShoulder, head);
        }

        private void PlaceOnBike(Transform bike) {
            Minh.SetPositionAndRotation(bike.TransformPoint(_seat), bike.rotation);
        }

        private void Stand(Transform bike) {
            Vector3 beside = bike.TransformPoint(_beside);
            Minh.SetPositionAndRotation(beside, FacingSet(beside));
            Seat(Minh, 0f);
        }

        private Quaternion FacingSet(Vector3 from) {
            Vector3 toSet = _set.position - from;
            toSet.y = 0f;
            return Quaternion.LookRotation(toSet.sqrMagnitude > 1e-4f ? toSet : Vector3.right);
        }

        private Vector3 SetPoint(Vector3 local) => _set.position + _set.rotation * local;

        private void Shoot(Vector3 position, Vector3 lookAt) =>
            _camera.SetPositionAndRotation(position, Quaternion.LookRotation(lookAt - position));

        private static float Smooth(float t) => t * t * (3f - 2f * t);

        // shortcut: a seated pose by joint rotations until the PoseLibrary (cutscene plan, task D) takes over Minh's poses.
        private static void Seat(Transform person, float amount) {
            Turn(person, "ThighL", -85f * amount);
            Turn(person, "ThighR", -85f * amount);
            Turn(person, "ShinL", 85f * amount);
            Turn(person, "ShinR", 85f * amount);
            Turn(person, "UpperArmL", -55f * amount);
            Turn(person, "UpperArmR", -55f * amount);
            Turn(person, "ForearmL", -25f * amount);
            Turn(person, "ForearmR", -25f * amount);
        }

        private static void Turn(Transform person, string part, float pitch) {
            Transform joint = Find(person, part);
            if (joint != null) {
                joint.localRotation = Quaternion.Euler(pitch, 0f, 0f);
            }
        }

        private static Transform Find(Transform root, string name) {
            foreach (Transform child in root.GetComponentsInChildren<Transform>()) {
                if (child.name == name) {
                    return child;
                }
            }
            return null;
        }

        private GameObject Spawn(GameObject prefab, Vector3 position, Quaternion rotation) {
            GameObject spawned = Instantiate(prefab, position, rotation);
            _spawned.Add(spawned);
            return spawned;
        }

        private void Light(Transform place, Vector3 local) {
            var light = new GameObject("InteriorLight").AddComponent<Light>();
            light.transform.SetParent(place, false);
            light.transform.localPosition = local;
            light.type = LightType.Point;
            light.color = _interiorColor;
            light.intensity = _interiorIntensity;
            light.range = _interiorRange;
            light.shadows = LightShadows.None;
            _spawned.Add(light.gameObject);
        }
    }
}
