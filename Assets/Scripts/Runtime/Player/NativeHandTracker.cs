using System;
using System.Collections.Generic;
using System.IO;
using Unity.InferenceEngine;
using Unity.Mathematics;
using UnityEngine;
using Object = UnityEngine.Object;

namespace ItRained.Player {
    /// <summary>
    /// The Windows player's hand tracker: the webcam through WebCamTexture and MediaPipe's palm detector and hand
    /// landmarker on the GPU through Inference Engine (BlazeHands does the arithmetic), so it gives the same points as the
    /// Web build's tracker. The models are .sentis files BuildScript.BuildWindows writes into StreamingAssets/HandModels.
    /// Stop closes the camera; the loaded models stay for the session.
    /// </summary>
    public sealed class NativeHandTracker : IHandTracker {
        public const string DetectorFile = "hand_detector.sentis";
        public const string LandmarkerFile = "hand_landmarks_detector.sentis";
        private const float CameraWaitSeconds = 10f;   // a webcam with no picture by then is taken or broken
        private const int NoPicture = 16;
        private const string CameraKey = "HandCamera";   // PlayerPrefs: the player's pick             // WebCamTexture's size until the first picture arrives

        private readonly string _modelFolder;
        private readonly float[] _buffer = new float[HandFrame.Floats];
        private readonly float2[] _anchors = BlazeHands.Anchors();
        private readonly List<BlazeHands.Palm> _palms = new List<BlazeHands.Palm>();
        private readonly float[][] _hands = { new float[2 * HandPose.PointCount], new float[2 * HandPose.PointCount] };
        private readonly float[] _detectorPixels = new float[BlazeHands.DetectorSize * BlazeHands.DetectorSize * 3];
        private readonly float[] _landmarkerPixels = new float[BlazeHands.LandmarkerSize * BlazeHands.LandmarkerSize * 3];
        private Worker _detector;
        private Worker _landmarker;
        private Tensor<float> _detectorInput;
        private Tensor<float> _landmarkerInput;
        private WebCamTexture _camera;
        private Color32[] _pixels;
        private TrackerState _state = TrackerState.Off;
        private int _session;
        private float _lastResult = -1f;
        private HandPreviewOverlay _overlay;
        private string _opened;

        /// <param name="modelFolder">where the .sentis files are; null: StreamingAssets/HandModels</param>
        public NativeHandTracker(string modelFolder = null) {
            _modelFolder = modelFolder;
        }

        public TrackerState State => _state;
        public float LoadProgress => _detector == null ? 0f : 0.5f;   // the rest is the webcam's first picture

        public string[] Cameras => Array.ConvertAll(WebCamTexture.devices, device => device.name);

        public string CameraName {
            get => _opened ?? PlayerPrefs.GetString(CameraKey, string.Empty);
            set {
                _opened = value;
                PlayerPrefs.SetString(CameraKey, value);
                PlayerPrefs.Save();
            }
        }

        internal Texture Picture => _camera;
        internal float[] Points => _buffer;   // the preview's dots

        public void Start(HandControlTuning tuning) {
            if (_camera != null) {
                return;
            }
            WebCamDevice[] devices = WebCamTexture.devices;
            if (devices.Length == 0) {
                _state = TrackerState.NoCamera;
                return;
            }
            _state = TrackerState.Loading;
            try {
                LoadModels();
            } catch (Exception error) {
                Debug.LogWarning($"hand tracking: the models did not load: {error.Message}");
                _state = TrackerState.Failed;
                return;
            }
            string picked = PlayerPrefs.GetString(CameraKey, string.Empty);
            _opened = Array.Exists(devices, device => device.name == picked) ? picked : devices[0].name;
            _camera = new WebCamTexture(_opened, tuning.CameraWidth, tuning.CameraHeight, tuning.MaxRate);
            _camera.Play();
            Run(++_session, 1f / tuning.MaxRate);
        }

        public void Stop() {
            _session++;   // the running loop ends at its next step
            if (_camera != null) {
                _camera.Stop();   // the camera's light goes off
                Object.Destroy(_camera);
                _camera = null;
            }
            _state = TrackerState.Off;
            ShowPreview(false);
        }

        public void ShowPreview(bool show) {
            if (show && _overlay == null) {
                var holder = new GameObject("Hand preview");
                Object.DontDestroyOnLoad(holder);
                _overlay = holder.AddComponent<HandPreviewOverlay>();
                _overlay.Source = this;
            }
            if (_overlay != null) {
                _overlay.enabled = show;
            }
        }

        public bool Read(HandFrame frame) {
            if (_buffer[1] == _lastResult) {
                return false;
            }
            _lastResult = _buffer[1];
            frame.Fill(_buffer);
            return true;
        }

        internal void LoadModels() {
            if (_detector != null) {
                return;
            }
            string folder = _modelFolder ?? Path.Combine(Application.streamingAssetsPath, "HandModels");
            _detector = new Worker(ModelLoader.Load(Path.Combine(folder, DetectorFile)), BackendType.GPUCompute);
            _landmarker = new Worker(ModelLoader.Load(Path.Combine(folder, LandmarkerFile)), BackendType.GPUCompute);
            _detectorInput = new Tensor<float>(new TensorShape(1, BlazeHands.DetectorSize, BlazeHands.DetectorSize, 3));
            _landmarkerInput = new Tensor<float>(new TensorShape(1, BlazeHands.LandmarkerSize, BlazeHands.LandmarkerSize, 3));
            Application.quitting += Dispose;
        }

        /// <summary>Finds up to two hands in one picture (pixels bottom row first) and writes them into the result.</summary>
        internal async Awaitable<int> Track(Color32[] pixels, int width, int height) {
            float3x3 detectorToImage = BlazeHands.DetectorToImage(width, height);
            BlazeHands.Sample(pixels, width, height, detectorToImage, BlazeHands.DetectorSize, _detectorPixels);
            _detectorInput.Upload(_detectorPixels);
            _detector.Schedule(_detectorInput);
            using Tensor<float> boxes = await ((Tensor<float>)_detector.PeekOutput(0)).ReadbackAndCloneAsync();
            using Tensor<float> scores = await ((Tensor<float>)_detector.PeekOutput(1)).ReadbackAndCloneAsync();
            BlazeHands.FindPalms(boxes.DownloadToArray(), scores.DownloadToArray(), _anchors, _palms);
            for (int i = 0; i < _palms.Count; i++) {
                float3x3 landmarkerToImage = BlazeHands.LandmarkerToImage(detectorToImage, _palms[i]);
                BlazeHands.Sample(pixels, width, height, landmarkerToImage, BlazeHands.LandmarkerSize, _landmarkerPixels);
                _landmarkerInput.Upload(_landmarkerPixels);
                _landmarker.Schedule(_landmarkerInput);
                using Tensor<float> landmarks = await ((Tensor<float>)_landmarker.PeekOutput("Identity")).ReadbackAndCloneAsync();
                BlazeHands.ToGamePoints(landmarks.DownloadToArray(), landmarkerToImage, width, _hands[i]);
            }
            BlazeHands.Fill(_buffer, _hands, _palms.Count);
            return _palms.Count;
        }

        private async void Run(int session, float interval) {
            try {
                float waited = 0f;
                while (session == _session && _camera.width <= NoPicture) {
                    if ((waited += Time.unscaledDeltaTime) > CameraWaitSeconds) {
                        Stop();
                        _state = TrackerState.NoCamera;
                        return;
                    }
                    await Awaitable.NextFrameAsync();
                }
                float next = 0f;
                while (session == _session) {
                    _state = TrackerState.Running;
                    if (Time.realtimeSinceStartup >= next) {
                        next = Time.realtimeSinceStartup + interval;
                        _pixels = _camera.GetPixels32(_pixels);
                        await Track(_pixels, _camera.width, _camera.height);
                    }
                    await Awaitable.NextFrameAsync();
                }
            } catch (Exception error) {
                if (session == _session) {
                    Debug.LogWarning($"hand tracking: {error}");
                    Stop();
                    _state = TrackerState.Failed;
                }
            }
        }

        internal void Dispose() {
            _session++;
            _detector?.Dispose();
            _landmarker?.Dispose();
            _detectorInput?.Dispose();
            _landmarkerInput?.Dispose();
            _detector = _landmarker = null;
        }
    }
}
