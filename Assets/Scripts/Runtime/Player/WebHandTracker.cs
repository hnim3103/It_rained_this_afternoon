using System.Runtime.InteropServices;
using UnityEngine;

namespace ItRained.Player {
    /// <summary>
    /// The browser's hand tracker through HandTracking.jslib (StreamingAssets/HandTracking/hand-tracker.js). Outside a Web
    /// player it reports Unsupported (the Windows player uses NativeHandTracker), so the Editor and the tests ride on the keyboard.
    /// </summary>
    public sealed class WebHandTracker : IHandTracker {
        public string[] Cameras => System.Array.Empty<string>();   // the browser picks the camera
        public string CameraName { get => string.Empty; set { } }

#if UNITY_WEBGL && !UNITY_EDITOR
        private readonly float[] _buffer = new float[HandFrame.Floats];
        private float _lastResult = -1f;

        public TrackerState State => (TrackerState)HandTracking_State();
        public float LoadProgress => HandTracking_Progress();

        public void Start(HandControlTuning tuning) =>
            HandTracking_Start(Application.streamingAssetsPath + "/HandTracking/", tuning.CameraWidth, tuning.CameraHeight, tuning.MaxRate);

        public void Stop() => HandTracking_Stop();

        public void ShowPreview(bool show) => HandTracking_ShowPreview(show ? 1 : 0);

        public bool Read(HandFrame frame) {
            HandTracking_Read(_buffer);
            if (_buffer[1] == _lastResult) {
                return false;
            }
            _lastResult = _buffer[1];
            frame.Fill(_buffer);
            return true;
        }

        [DllImport("__Internal")] private static extern void HandTracking_Start(string baseUrl, int width, int height, int maxRate);
        [DllImport("__Internal")] private static extern void HandTracking_Stop();
        [DllImport("__Internal")] private static extern void HandTracking_ShowPreview(int show);
        [DllImport("__Internal")] private static extern int HandTracking_State();
        [DllImport("__Internal")] private static extern float HandTracking_Progress();
        [DllImport("__Internal")] private static extern void HandTracking_Read(float[] buffer);
#else
        public TrackerState State => TrackerState.Unsupported;
        public float LoadProgress => 0f;

        public void Start(HandControlTuning tuning) { }
        public void Stop() { }
        public void ShowPreview(bool show) { }
        public bool Read(HandFrame frame) => false;
#endif
    }
}
