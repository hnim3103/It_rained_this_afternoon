using System;
using UnityEngine;

namespace ItRained.Core {
    /// <summary>One line of an arrival scene: who says it, what, and for how long.</summary>
    [Serializable]
    public struct SceneLine {
        [SerializeField, Tooltip("index in the cast (the cut's cast for lines in the cut); -1 = nobody, a caption")] private int _speaker;
        [SerializeField, TextArea] private string _text;
        [SerializeField, Min(0f), Tooltip("s on screen; 0 = SessionTuning's line time")] private float _seconds;

        public SceneLine(int speaker, string text, float seconds) {
            _speaker = speaker;
            _text = text;
            _seconds = seconds;
        }

        public int Speaker => _speaker;
        public string Text => _text;
        public float Seconds => _seconds;
    }
}
