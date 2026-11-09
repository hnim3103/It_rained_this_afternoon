using System;
using System.Collections.Generic;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>
    /// One outcome's scene at a destination (Docs/story_plan.md §7): its lines, a pose per person waiting, and an
    /// optional cut to a third place with its own people, from line CutFrom on.
    /// </summary>
    [Serializable]
    public sealed class ArrivalSceneData {
        [SerializeField] private SceneLine[] _lines = new SceneLine[0];
        [SerializeField, Tooltip("nobody waits at the door: the people of the set are hidden for this scene")] private bool _emptyDoor;
        [SerializeField, Tooltip("cast indices missing from this scene (the interviewer has given up waiting…)")] private int[] _absent = new int[0];
        [SerializeField, TextArea, Tooltip("a story card on black after the last line, or empty")] private string _card = "";
        [SerializeField, Tooltip("a PoseLibrary name per cast member, in cast order; empty = everyone at rest")] private string[] _poses = new string[0];
        [SerializeField, Tooltip("a third place to cut to, or none")] private GameObject _cutSet;
        [SerializeField] private StoryActor[] _cutCast = new StoryActor[0];
        [SerializeField, Tooltip("a PoseLibrary name per cut cast member, in order; empty = at rest")] private string[] _cutPoses = new string[0];
        [SerializeField, Tooltip("the first line said in the cut; -1 = no cut")] private int _cutFrom = -1;
        [SerializeField, Tooltip("cut set space: where the cut's camera stands")] private Vector3 _cutCamera = new Vector3(0f, 1.55f, -3f);
        [SerializeField, Tooltip("cut set space: where Minh stands in the cut, facing +Z")] private Vector3 _cutMinh = Vector3.zero;

        public ArrivalSceneData(SceneLine[] lines, string[] poses = null, GameObject cutSet = null, StoryActor[] cutCast = null,
            int cutFrom = -1, Vector3 cutCamera = default, Vector3 cutMinh = default, string[] cutPoses = null, bool emptyDoor = false,
            int[] absent = null, string card = "") {
            _lines = lines;
            _poses = poses ?? new string[0];
            _cutSet = cutSet;
            _cutCast = cutCast ?? new StoryActor[0];
            _cutFrom = cutFrom;
            _cutCamera = cutCamera;
            _cutMinh = cutMinh;
            _cutPoses = cutPoses ?? new string[0];
            _emptyDoor = emptyDoor;
            _absent = absent ?? new int[0];
            _card = card ?? "";
        }

        public IReadOnlyList<SceneLine> Lines => _lines;
        public bool EmptyDoor => _emptyDoor;
        public IReadOnlyList<int> Absent => _absent;
        public string Card => _card;

        internal void ConfigureCard(string card) => _card = card;   // the editor seeder
        public IReadOnlyList<string> Poses => _poses;
        public GameObject CutSet => _cutSet;
        public IReadOnlyList<StoryActor> CutCast => _cutCast;
        public IReadOnlyList<string> CutPoses => _cutPoses;
        public Vector3 CutCamera => _cutCamera;
        public Vector3 CutMinh => _cutMinh;

        public bool InCut(int line) => _cutFrom >= 0 && line >= _cutFrom;

        public float[] Seconds(float fallback) {
            var seconds = new float[_lines.Length];
            for (int i = 0; i < seconds.Length; i++) {
                seconds[i] = _lines[i].Seconds > 0f ? _lines[i].Seconds : fallback;
            }
            return seconds;
        }
    }
}
