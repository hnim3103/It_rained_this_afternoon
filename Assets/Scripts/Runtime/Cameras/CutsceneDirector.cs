using System.Collections.Generic;
using ItRained.Core;
using ItRained.Traffic;
using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>
    /// Films the arrival scene (Docs/story_plan.md §7) by a few filming rules (ShotFraming), with the angles the designer
    /// chose: low at the curb as the bike rides in, Minh getting off with a slow push-in, his close-up as the reverse shot
    /// over the waiter's shoulder, then each line as a 3/4 two-shot. Every shot stays on one side of the line between the person waiting
    /// and Minh (180° rule), puts its subject on a third, and the camera eases from shot to shot instead of jumping;
    /// only the cut to another place is a hard cut.
    /// </summary>
    public sealed class CutsceneDirector : MonoBehaviour {
        private const float CutDepth = -200f;   // m: the cut's place is built under the street, out of every other shot
        private const float HardCut = 20f;      // m: a camera target this far away is a cut, not a move

        [SerializeField] private Transform _camera;
        [SerializeField] private GameObject _cockpit;
        [SerializeField, Tooltip("a Motorbike traffic prefab in the scene: the player's bike seen from outside")] private TrafficVehicle _standIn;
        [SerializeField, Tooltip("Minh, helmet on")] private GameObject _minh;
        [SerializeField, Tooltip("Minh in his poncho")] private GameObject _minhPoncho;
        [SerializeField, Tooltip("the poses the scenes name (Data/Story/PoseLibrary.asset)")] private PoseLibrary _poses;
        [Header("Minh, in the bike's space")]
        [SerializeField, Tooltip("his feet's origin while seated")] private Vector3 _seat = new Vector3(0f, -0.1f, -0.2f);
        [SerializeField, Tooltip("a pillion passenger's feet's origin, behind him")] private Vector3 _pillion = new Vector3(0f, -0.05f, -0.62f);
        [SerializeField, Tooltip("where he stands once off, toward the curb (+X)")] private Vector3 _beside = new Vector3(0.9f, 0f, 0.4f);
        [SerializeField, Tooltip("set space: where Minh walks to on a failure, just outside the door")] private Vector3 _atTheDoor = new Vector3(0f, 0f, 0.4f);
        [SerializeField, Tooltip("m in front of where Minh stops in the cut: the door he walks in by")] private float _cutWalk = 1.4f;
        [Header("Shots: all on the waiter's right of the waiter–Minh line")]
        [SerializeField, Tooltip("m: eye and head height of a standing person")] private float _headHeight = 1.5f;
        [SerializeField, Tooltip("the arrival, in the waiter's space: low at the curb up the road, the bike riding at the camera")] private Vector3 _arrival = new Vector3(5f, 0.7f, 2.6f);
        [SerializeField, Tooltip("m the establishing camera pushes in toward Minh while he gets off")] private float _pushIn = 0.6f;
        [SerializeField, Tooltip("close-up on Minh: over the waiter's right shoulder, in the space of the waiter facing Minh")] private Vector3 _reverse = new Vector3(0.5f, 1.7f, -0.9f);
        [SerializeField, Tooltip("a line's 3/4 two-shot, in the space of the speaker looking at Minh: x across the line (+ the waiter's right), z past Minh")] private Vector3 _twoShot = new Vector3(2.2f, 1.6f, 2.2f);
        [SerializeField, Tooltip("m above the ground the two-shot centres on")] private float _twoShotHeight = 1.4f;
        [SerializeField, Min(0.01f), Tooltip("s the camera takes to settle on a new shot")] private float _smoothTime = 0.45f;
        [Header("Inside lights: the sets' ceilings do not glow")]
        [SerializeField] private Color _interiorColor = new Color(1f, 0.95f, 0.85f);
        [SerializeField, Min(0f)] private float _interiorIntensity = 6f;
        [SerializeField, Min(0f)] private float _interiorRange = 9f;
        [SerializeField, Tooltip("set space: under the ceiling, behind the front")] private Vector3 _interiorAt = new Vector3(0f, 2.7f, -2.5f);

        private readonly List<GameObject> _spawned = new List<GameObject>();
        private readonly List<Transform> _cutCast = new List<Transform>();
        private readonly Dictionary<Transform, Dictionary<string, Transform>> _joints = new Dictionary<Transform, Dictionary<string, Transform>>();
        private IReadOnlyList<Transform> _cast = new Transform[0];
        private RoadTuning _road;
        private Transform _waiterSpot;   // where the person waiting stands, or would: the shots are framed from it
        private readonly List<(Transform Person, Pose Place)> _riders = new List<(Transform, Pose)>();   // on the bike, then at their place
        private ArrivalSceneData _scene;
        private Pose _set;
        private Transform _cut;
        private Transform _cutMinh;
        private Camera _lens;
        private bool _snap;
        private int _look;   // the stand-in's model: the player's bike
        private Vector3 _from;
        private Vector3 _subject;
        private Vector3 _fromVelocity;
        private Vector3 _subjectVelocity;

        internal Transform Minh { get; private set; }   // tests
        internal TrafficVehicle StandIn => _standIn;
        internal int Look => _look;   // tests
        internal GameObject StandInLook => _standIn.Looks[_look];
        internal Vector3 ShotFrom { get; private set; }     // the shot the camera eases toward
        internal Vector3 ShotSubject { get; private set; }
        internal int ShotSide { get; private set; }

        /// <summary>The player's bike: the cockpit hidden while filming, and the stand-in's look of the same name (0 if none).</summary>
        public void UseBike(GameObject cockpit, string id) {
            _cockpit = cockpit;
            _look = Mathf.Max(0, System.Array.FindIndex(_standIn.Looks, look => look.name == id));
        }

        public void Begin() {
            foreach (GameObject spawned in _spawned) {
                if (spawned != null) {   // a set's light goes with the set when the stage clears it
                    Destroy(spawned);
                }
            }
            _spawned.Clear();
            _cutCast.Clear();
            _riders.Clear();
            _joints.Clear();
            _cast = new Transform[0];
            Minh = null;
            _cut = null;
            _standIn.gameObject.SetActive(false);
            _cockpit.SetActive(true);
        }

        /// <summary>Starts filming: the story and scene may be null (a level without a story gets the default shots).</summary>
        public void Play(Transform bike, bool coatWorn, LevelStory story, ArrivalSceneData scene, Pose set, Transform setInstance,
            IReadOnlyList<Transform> cast, RoadTuning road) {
            Begin();
            _road = road;
            _cast = cast;
            _scene = scene;
            _set = set;
            _lens = _camera.GetComponent<Camera>();
            _snap = true;
            _cockpit.SetActive(false);
            _standIn.gameObject.SetActive(true);
            _standIn.Dress(_look, coatWorn);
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
            // The shots frame from where the person waiting stands; on an empty door they are hidden and the spot stays.
            _waiterSpot = new GameObject("WaiterSpot").transform;
            _spawned.Add(_waiterSpot.gameObject);
            if (cast.Count > 0) {
                _waiterSpot.SetPositionAndRotation(cast[0].position, cast[0].rotation);
            }
            else {
                _waiterSpot.SetPositionAndRotation(SetPoint(new Vector3(0f, 0f, 2f)), set.rotation);
            }
            if (scene != null && scene.EmptyDoor) {
                foreach (Transform person in cast) {
                    person.gameObject.SetActive(false);
                }
            }
            if (scene != null) {
                foreach (int absent in scene.Absent) {
                    cast[absent].gameObject.SetActive(false);
                }
            }
            for (int i = 0; story != null && i < cast.Count && i < story.Cast.Count; i++) {
                if (story.Cast[i].RidesWithMinh) {   // their place in the set waits for them; they come on the bike
                    _riders.Add((cast[i], new Pose(cast[i].position, cast[i].rotation)));
                    cast[i].gameObject.SetActive(true);
                }
            }
            if (scene != null) {
                HoldProps(_cast, scene.Poses);
                HoldProps(_cutCast, scene.CutPoses);
            }
        }

        public void Apply(CutsceneTimeline timeline, Transform bike, IReadOnlyList<Transform> cast) {
            _standIn.transform.SetPositionAndRotation(bike.position, bike.rotation);
            Transform waiter = _waiterSpot;
            switch (timeline.Phase) {
                case CutscenePhase.RideIn:
                    PlaceOnBike(bike);
                    foreach (var (person, _) in _riders) {
                        person.SetPositionAndRotation(bike.TransformPoint(_pillion), bike.rotation);
                        Seat(person, 1f);
                    }
                    Establish(waiter, bike.position + Vector3.up * 1.1f, 0f);
                    break;
                case CutscenePhase.Dismount:
                    float t = Smooth(timeline.PhaseProgress);
                    Vector3 seat = bike.TransformPoint(_seat);
                    Vector3 beside = Grounded(bike.TransformPoint(_beside));
                    Minh.SetPositionAndRotation(Vector3.Lerp(seat, beside, t) + Vector3.up * Mathf.Sin(t * Mathf.PI) * 0.15f,
                        Quaternion.Slerp(bike.rotation, FacingSet(beside), t));
                    Seat(Minh, 1f - t);
                    foreach (var (person, place) in _riders) {   // off the pillion to their place
                        person.SetPositionAndRotation(Vector3.Lerp(bike.TransformPoint(_pillion), place.position, t) + Vector3.up * Mathf.Sin(t * Mathf.PI) * 0.15f,
                            Quaternion.Slerp(bike.rotation, place.rotation, t));
                        Seat(person, 1f - t);
                    }
                    Establish(waiter, Minh.position + Vector3.up * 1.3f, t);
                    break;
                case CutscenePhase.CloseUp when EmptyDoor:
                    Settle();   // a failure: he walks off the curb into the office
                    Vector3 from = Grounded(bike.TransformPoint(_beside));
                    Vector3 door = SetPoint(_atTheDoor);
                    Walk(Minh, from, door, timeline.PhaseProgress);
                    Establish(waiter, Minh.position + Vector3.up * 1.3f, 1f);
                    break;
                case CutscenePhase.CloseUp:   // the reverse shot: over the waiter's shoulder onto Minh
                    Stand(bike);
                    Settle();
                    OverShoulder(waiter, _reverse, Minh);
                    break;
                case CutscenePhase.Lines:
                    if (EmptyDoor) {
                        Minh.gameObject.SetActive(false);   // he has gone inside
                    }
                    else {
                        Stand(bike);
                    }
                    if (_cutMinh != null && timeline.Line == 0 && _scene.InCut(0)) {   // in the cut he comes in by its door first
                        Vector3 stop = _cut.TransformPoint(_scene.CutMinh);
                        Walk(_cutMinh, stop - _cut.forward * _cutWalk, stop, Mathf.Clamp01(timeline.PhaseProgress * 2f));
                    }
                    FrameLine(timeline.Line, cast);
                    break;
            }
            if (_scene != null) {
                PoseAll(_cast, _scene.Poses);
                PoseAll(_cutCast, _scene.CutPoses);
            }
            Film(Time.deltaTime);
        }

        // Shot 1 (designer, 2026-11-06, option C): low at the curb up the road on the waiter's right, the bike riding at the
        // camera with the waiter standing at the door; the camera pushes in a little as Minh gets off.
        private void Establish(Transform waiter, Vector3 subject, float pushIn) {
            Vector3 from = waiter.TransformPoint(_arrival);
            from += (subject - from).normalized * (_pushIn * pushIn);
            Aim(from, subject, 0);
        }

        // A line (designer, 2026-11-06, option 3): a 3/4 two-shot from past Minh on the waiter's right of the line, both in
        // frame, the speaker facing the camera.
        private void FrameLine(int line, IReadOnlyList<Transform> cast) {
            bool inCut = _scene != null && _scene.InCut(line);
            int speaker = _scene != null ? _scene.Lines[line].Speaker : -1;
            IReadOnlyList<Transform> people = inCut ? _cutCast : cast;
            Transform listener = inCut ? _cutMinh : Minh;
            if (speaker < 0 || speaker >= people.Count) {   // a caption: the wide shot of the place
                if (inCut) {
                    Aim(_cut.TransformPoint(_scene.CutCamera), _cut.position + Vector3.up, 0);
                }
                return;
            }
            if (inCut) {   // a room: its own camera, which the set's builder placed inside the walls
                Vector3 middle = (people[speaker].position + listener.position) * 0.5f + Vector3.up * _twoShotHeight;
                Aim(_cut.TransformPoint(_scene.CutCamera), middle, 0);
                return;
            }
            TwoShot(people[speaker], listener);
        }

        private void TwoShot(Transform speaker, Transform listener) {
            Vector3 toListener = listener.position - speaker.position;
            toListener.y = 0f;
            Quaternion facing = Quaternion.LookRotation(toListener.sqrMagnitude > 1e-4f ? toListener : speaker.forward);
            Vector3 middle = (speaker.position + listener.position) * 0.5f + Vector3.up * _twoShotHeight;
            Aim(listener.position + facing * _twoShot, middle, 0);
        }

        // Over `near`'s shoulder onto `far`: the shoulder fills one side of the frame, `far` takes the third on the other.
        private void OverShoulder(Transform near, Vector3 offset, Transform far) {
            Vector3 head = far.position + Vector3.up * _headHeight;
            Vector3 toFar = head - near.position;
            toFar.y = 0f;
            Quaternion facing = Quaternion.LookRotation(toFar.sqrMagnitude > 1e-4f ? toFar : near.forward);
            Vector3 from = near.position + facing * offset;
            Vector3 shoulder = near.position + Vector3.up * (_headHeight - 0.1f);
            Vector3 right = Quaternion.LookRotation(head - from) * Vector3.right;
            Aim(from, head, Vector3.Dot(right, shoulder - from) < 0f ? 1 : -1);
        }

        private void Aim(Vector3 from, Vector3 subject, int side) {
            ShotFrom = from;
            ShotSubject = subject;
            ShotSide = side;
        }

        // The camera eases toward the shot (critically damped), except on the first frame and on a cut to another place.
        private void Film(float dt) {
            if (_snap || Vector3.Distance(_from, ShotFrom) > HardCut) {
                _from = ShotFrom;
                _subject = ShotSubject;
                _fromVelocity = Vector3.zero;
                _subjectVelocity = Vector3.zero;
                _snap = false;
            }
            else {
                _from = Vector3.SmoothDamp(_from, ShotFrom, ref _fromVelocity, _smoothTime, Mathf.Infinity, dt);
                _subject = Vector3.SmoothDamp(_subject, ShotSubject, ref _subjectVelocity, _smoothTime * 0.6f, Mathf.Infinity, dt);
            }
            float fov = _lens != null ? _lens.fieldOfView : 60f;
            float aspect = _lens != null ? _lens.aspect : 16f / 9f;
            _camera.SetPositionAndRotation(_from, ShotFraming.Thirds(_from, _subject, fov, aspect, ShotSide));
        }

        private void PoseAll(IReadOnlyList<Transform> people, IReadOnlyList<string> poses) {
            for (int i = 0; i < people.Count && i < poses.Count; i++) {
                ApplyPose(people[i], _poses.Find(poses[i]), Time.time, 1f);
            }
        }

        private void HoldProps(IReadOnlyList<Transform> people, IReadOnlyList<string> poses) {
            for (int i = 0; i < people.Count && i < poses.Count; i++) {
                CharacterPose pose = _poses.Find(poses[i]);
                Transform joint = pose != null && pose.Prop != null ? Joint(people[i], pose.PropJoint) : null;
                if (joint == null) {
                    continue;
                }
                GameObject prop = Spawn(pose.Prop, joint.position, joint.rotation);
                prop.transform.SetParent(joint, true);
                prop.transform.SetLocalPositionAndRotation(pose.PropPosition, Quaternion.Euler(pose.PropEuler));
            }
        }

        private void ApplyPose(Transform person, CharacterPose pose, float time, float amount) {
            if (pose == null) {
                return;
            }
            foreach (string name in pose.Joints) {
                Transform joint = Joint(person, name);
                if (joint != null) {
                    joint.localRotation = Quaternion.Euler(pose.Angle(name, time, amount));
                }
            }
        }

        private Transform Joint(Transform person, string name) {
            if (!_joints.TryGetValue(person, out Dictionary<string, Transform> joints)) {
                joints = new Dictionary<string, Transform>();
                foreach (Transform child in person.GetComponentsInChildren<Transform>()) {
                    joints[child.name] = child;
                }
                _joints[person] = joints;
            }
            return joints.TryGetValue(name, out Transform joint) ? joint : null;
        }

        private void PlaceOnBike(Transform bike) {
            Minh.SetPositionAndRotation(bike.TransformPoint(_seat), bike.rotation);
        }

        private bool EmptyDoor => _scene != null && _scene.EmptyDoor;

        private void Settle() {   // riders who got off stand at their place from here on
            foreach (var (person, place) in _riders) {
                person.SetPositionAndRotation(place.position, place.rotation);
            }
        }

        // Walks a person from one spot to another as t goes 0..1, facing the way; legs swing until they arrive.
        private void Walk(Transform person, Vector3 from, Vector3 to, float t) {
            Vector3 way = to - from;
            way.y = 0f;
            person.SetPositionAndRotation(Vector3.Lerp(from, to, t), way.sqrMagnitude > 1e-4f ? Quaternion.LookRotation(way) : person.rotation);
            ApplyPose(person, _poses.Find(PoseLibrary.Walking), Time.time, t < 1f ? 1f : 0f);
        }

        // Feet on what is under them: the road, or the curb's top once he has stepped onto the sidewalk.
        private Vector3 Grounded(Vector3 point) {
            point.y = _road != null ? _road.GroundAt(point.x) : 0f;
            return point;
        }

        private void Stand(Transform bike) {
            Vector3 beside = Grounded(bike.TransformPoint(_beside));
            Minh.SetPositionAndRotation(beside, FacingSet(beside));
            Seat(Minh, 0f);
        }

        private Quaternion FacingSet(Vector3 from) {
            Vector3 toSet = _set.position - from;
            toSet.y = 0f;
            return Quaternion.LookRotation(toSet.sqrMagnitude > 1e-4f ? toSet : Vector3.right);
        }

        private Vector3 SetPoint(Vector3 local) => _set.position + _set.rotation * local;

        private static float Smooth(float t) => t * t * (3f - 2f * t);

        private void Seat(Transform person, float amount) => ApplyPose(person, _poses.Find(PoseLibrary.Seated), 0f, amount);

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
