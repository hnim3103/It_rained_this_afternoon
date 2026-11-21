using System.Collections.Generic;
using ItRained.Core;
using ItRained.Traffic;
using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>
    /// Films the arrival scene (Docs/story_plan.md §7) by a few filming rules (ShotFraming), with the angles the designer
    /// chose: low at the curb as the bike rides in, Minh getting off with a slow push-in, his close-up as the reverse shot
    /// from the waiter's side, then each line as a 3/4 two-shot. Every shot has its own lens (CameraTuning), stays on one
    /// side of the line between the person waiting and Minh (180° rule) and in front of the set's facade; a new shot is a
    /// cut, and only a small reframing (the push-in, the next speaker a step away) is eased.
    /// </summary>
    public sealed class CutsceneDirector : MonoBehaviour {
        private const float CutDepth = -200f;   // m: the cut's place is built under the street, out of every other shot

        [SerializeField] private Transform _camera;
        [SerializeField, Tooltip("the shots' lenses, distances and easing (Data/Tuning/CameraTuning.asset)")] private CameraTuning _tuning;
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
        [SerializeField, Tooltip("m: eye and head height of a standing person")] private float _headHeight = 1.5f;
        [Header("Inside lights: the sets' ceilings do not glow")]
        [SerializeField] private Color _interiorColor = new Color(1f, 0.95f, 0.85f);
        [SerializeField, Min(0f)] private float _interiorIntensity = 6f;
        [SerializeField, Min(0f)] private float _interiorRange = 9f;
        [SerializeField, Tooltip("set space: under the ceiling, behind the front")] private Vector3 _interiorAt = new Vector3(0f, 2.7f, -2.5f);

        private readonly List<GameObject> _spawned = new List<GameObject>();
        private readonly List<Transform> _cutCast = new List<Transform>();
        private readonly List<Vector3> _inTheWay = new List<Vector3>();   // where the people at the set stand, for the close-up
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
        private float _fov;
        private float _fovVelocity;

        internal Transform Minh { get; private set; }   // tests
        internal TrafficVehicle StandIn => _standIn;
        internal int Look => _look;   // tests
        internal GameObject StandInLook => _standIn.Looks[_look];
        internal Vector3 ShotFrom { get; private set; }     // the shot the camera eases toward
        internal Vector3 ShotSubject { get; private set; }
        internal int ShotSide { get; private set; }
        internal float ShotFov { get; private set; }        // degrees, vertical

        /// <summary>The player's bike: the cockpit hidden while filming, and the stand-in's look of the same name (0 if none).</summary>
        public void UseBike(GameObject cockpit, string id) {
            _cockpit = cockpit;
            _look = Mathf.Max(0, System.Array.FindIndex(_standIn.Looks, look => look.name == id));
        }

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
                case CutscenePhase.CloseUp:   // the reverse shot: from the waiter's side onto Minh
                    Stand(bike);
                    Settle();
                    CloseUp(waiter);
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
        // camera with the waiter standing at the door; the camera pushes in a little as Minh gets off. It stands at the
        // curb wherever the waiter does (deep inside a café, it would film a wall), with the bike on the third away from the set.
        private void Establish(Transform waiter, Vector3 subject, float pushIn) {
            Vector3 at = _tuning.ArrivalFrom;
            Vector3 from = waiter.TransformPoint(new Vector3(at.x, at.y, 0f));
            if (_road != null) {
                from.x = _road.CurbX - at.z;   // the street runs along world Z
            }
            from += (subject - from).normalized * (_tuning.ArrivalPushIn * pushIn);
            Aim(from, subject, ThirdAwayFrom(from, subject, _set.position), _tuning.ArrivalFov);
        }

        // Shot 2: Minh's reaction on a long lens, from the waiter's side of him and a little off the line on the waiter's
        // right, so a waiter standing close is a shoulder at the frame's edge and never a back across it; the camera steps
        // farther round, up to side-on, while anyone stands between it and Minh.
        private void CloseUp(Transform waiter) {
            Vector3 head = Minh.position + Vector3.up * _headHeight;
            Vector3 toWaiter = waiter.position - Minh.position;
            toWaiter.y = 0f;
            Quaternion line = Quaternion.LookRotation(toWaiter.sqrMagnitude > 1e-4f ? toWaiter : Minh.forward);
            _inTheWay.Clear();
            foreach (Transform person in _cast) {
                if (person.gameObject.activeInHierarchy) {
                    _inTheWay.Add(person.position);
                }
            }
            Vector3 from = head;
            for (float angle = _tuning.CloseUpAngle; angle <= 90f; angle += _tuning.CloseUpAngleStep) {
                from = InFront(head + line * Quaternion.Euler(0f, -angle, 0f) * Vector3.forward * _tuning.CloseUpDistance);
                if (!ShotFraming.IsBlocked(from, head, _inTheWay, _tuning.SightRadius)) {
                    break;
                }
            }
            Aim(from, head, ThirdAwayFrom(from, head, waiter.position), _tuning.CloseUpFov);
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
                    Aim(_cut.TransformPoint(_scene.CutCamera), _cut.position + Vector3.up, 0, _tuning.RoomFov);
                }
                return;
            }
            if (inCut) {   // a room: its own camera, which the set's builder placed inside the walls, close to the people
                Vector3 inRoom = _cut.TransformPoint(_scene.CutCamera);
                Vector3 chest = Vector3.up * _tuning.TwoShotHeight;
                Aim(inRoom, ShotFraming.Between(inRoom, people[speaker].position + chest, listener.position + chest), 0, _tuning.RoomFov);
                return;
            }
            Vector3 toListener = listener.position - people[speaker].position;
            toListener.y = 0f;
            Quaternion facing = Quaternion.LookRotation(toListener.sqrMagnitude > 1e-4f ? toListener : people[speaker].forward);
            TwoShot(InFront(listener.position + facing * _tuning.TwoShotFrom), people[speaker], listener);
        }

        // Both people either side of the centre, on a lens long enough that a speaker far inside the set is still read.
        private void TwoShot(Vector3 from, Transform speaker, Transform listener) {
            Vector3 a = speaker.position + Vector3.up * _tuning.TwoShotHeight;
            Vector3 b = listener.position + Vector3.up * _tuning.TwoShotHeight;
            float fov = ShotFraming.FovToHold(from, a, b, _lens != null ? _lens.aspect : 16f / 9f, _tuning.TwoShotFill);
            Aim(from, ShotFraming.Between(from, a, b), 0, Mathf.Clamp(fov, _tuning.TwoShotMinFov, _tuning.TwoShotMaxFov));
        }

        // The third that keeps `other` (the set, the waiter's shoulder) on the far side of the frame from the subject.
        private static int ThirdAwayFrom(Vector3 from, Vector3 subject, Vector3 other) {
            Vector3 right = Quaternion.LookRotation(subject - from) * Vector3.right;
            return Vector3.Dot(right, other - from) < 0f ? 1 : -1;
        }

        // Never behind the set's front: there the camera films from inside a wall.
        private Vector3 InFront(Vector3 point) {
            Vector3 local = Quaternion.Inverse(_set.rotation) * (point - _set.position);
            local.z = Mathf.Max(local.z, _tuning.FacadeGap);
            return SetPoint(local);
        }

        private void Aim(Vector3 from, Vector3 subject, int side, float fov) {
            ShotFrom = from;
            ShotSubject = subject;
            ShotSide = side;
            ShotFov = fov;
        }

        // A new shot is a cut (so is the first frame); a shot a step away, like the push-in, is eased onto (critically damped).
        private void Film(float dt) {
            if (_snap || Vector3.Distance(_from, ShotFrom) > _tuning.CutDistance) {
                _from = ShotFrom;
                _subject = ShotSubject;
                _fov = ShotFov;
                _fromVelocity = Vector3.zero;
                _subjectVelocity = Vector3.zero;
                _fovVelocity = 0f;
                _snap = false;
            }
            else {
                float time = _tuning.ShotSmoothTime;
                _from = Vector3.SmoothDamp(_from, ShotFrom, ref _fromVelocity, time, Mathf.Infinity, dt);
                _subject = Vector3.SmoothDamp(_subject, ShotSubject, ref _subjectVelocity, time * 0.6f, Mathf.Infinity, dt);
                _fov = Mathf.SmoothDamp(_fov, ShotFov, ref _fovVelocity, time, Mathf.Infinity, dt);
            }
            float aspect = 16f / 9f;
            if (_lens != null) {
                _lens.fieldOfView = _fov;
                aspect = _lens.aspect;
            }
            _camera.SetPositionAndRotation(_from, ShotFraming.Thirds(_from, _subject, _fov, aspect, ShotSide));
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
