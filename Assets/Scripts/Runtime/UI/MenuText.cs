using UnityEngine;

namespace ItRained.UI {
    /// <summary>Every line the menu shows; edit Data/Text/MenuText.asset. Lines marked draft await the designer.</summary>
    [CreateAssetMenu(menuName = "It Rained/Menu Text", fileName = "MenuText")]
    public sealed class MenuText : ScriptableObject {
        [SerializeField] private string _gameTitle = "It rained this afternoon";
        [SerializeField] private string _play = "Chơi";
        [SerializeField] private string _levels = "Chọn màn";
        [SerializeField, Tooltip("the Fun Race button: for children, the bike rides itself and every ride wins")] private string _funRace = "Đua Vui";
        [SerializeField] private string _bike = "Chọn xe";
        [SerializeField] private string _settings = "Cài đặt";
        [SerializeField] private string _back = "Quay lại";
        [SerializeField, Tooltip("{0} = level number")] private string _levelNumber = "Màn {0}";
        [SerializeField] private string _locked = "Chưa mở";
        [SerializeField] private string _volume = "Âm lượng";
        [SerializeField] private string _lowQuality = "Đồ họa nhẹ (máy yếu)";
        [SerializeField, Tooltip("draft")] private string _bikeHint = "Xe nào cũng chạy như nhau, chỉ khác dáng.";
        [SerializeField, Tooltip("after the chosen bike's name")] private string _chosen = "đang dùng";
        [SerializeField, Tooltip("draft; before the colour's name on the bike screen")] private string _colour = "Màu";

        [Header("Input choice (drafts)")]
        [SerializeField] private string _inputHeading = "Chọn cách điều khiển";
        [SerializeField] private string _keyboard = "Bàn phím";
        [SerializeField] private string _camera = "Camera";
        [SerializeField] private string _inputHint = "Bàn phím: W A S D, giữ E để mặc áo mưa.\nCamera: hai tay cầm tay lái vô hình trước webcam.";
        [SerializeField, Tooltip("{0} = Bàn phím or Camera")] private string _inputSetting = "Điều khiển: {0}";
        [SerializeField, Tooltip("replays the chosen control's guide")] private string _replayGuide = "Xem lại hướng dẫn";

        [Header("Keyboard card (drafts)")]
        [SerializeField] private string _keyboardHeading = "Điều khiển bằng bàn phím";
        [SerializeField] private string _keyboardControls =
            "W hoặc phím lên: chạy\nA, D hoặc phím trái, phải: đổi làn\nS hoặc Space: phanh\nGiữ E: mặc, cởi áo mưa (dừng sát lề trước)\nEsc: tạm dừng    R: chơi lại";
        [SerializeField] private string _start = "Bắt đầu";
        [SerializeField, Tooltip("closes a guide replayed from the settings")] private string _gotIt = "Đã hiểu";

        [Header("Camera setup (drafts)")]
        [SerializeField] private string _cameraHeading = "Lái bằng camera";
        [SerializeField] private string _cameraWhy =
            "Hai tay bạn là tay lái: game nhìn chúng qua webcam để biết bạn chạy, rẽ hay phanh.\nGame dùng camera để nhìn hai tay bạn. Hình ảnh không rời khỏi máy bạn: không lưu, không gửi đi đâu.";
        [SerializeField] private string _cameraOn = "Bật camera";
        [SerializeField] private string _cameraAsking = "Trình duyệt sẽ hỏi quyền dùng camera. Hãy bấm Cho phép.";
        [SerializeField, Tooltip("{0} = percent")] private string _cameraLoading = "Đang tải bộ nhận diện tay... {0}%\nLần đầu khoảng 22 MB, lần sau nhanh hơn.";
        [SerializeField] private string _cameraCalibrate = "Ngồi cách màn hình một sải tay. Nắm hai tay như đang cầm tay lái, giữ yên.";
        [SerializeField] private string _practiceHeading = "Tập thử từng động tác";
        [SerializeField, Tooltip("in CameraSetupStep order, Go to Resume")] private string[] _practice = {
            "Nắm hai tay: xe chạy",
            "Nghiêng tay lái sang phải, rồi sang trái: xe rẽ",
            "Mở hai bàn tay về phía camera: phanh",
            "Giơ hai tay lên ngang mặt và giữ: mặc áo mưa",
            "Bỏ hai tay ra khỏi khung hình: tạm dừng",
            "Nắm hai tay lại, giữ 1 giây: chạy tiếp",
        };
        [SerializeField, Tooltip("after a practised gesture")] private string _practiceDone = "xong";
        [SerializeField] private string _cameraReady = "Xong! Lên đường thôi.";
        [SerializeField] private string _retry = "Thử lại";
        [SerializeField] private string _useKeyboard = "Dùng bàn phím";
        [SerializeField, Tooltip("{0}: the webcam's name")] private string _cameraSwitch = "Đổi camera ({0})";

        [Header("Camera problems (drafts)")]
        [SerializeField] private string _cameraDenied = "Trình duyệt chưa cho game dùng camera. Bấm vào biểu tượng camera trên thanh địa chỉ, chọn Cho phép, rồi thử lại.";
        [SerializeField] private string _cameraMissing = "Không tìm thấy camera.";
        [SerializeField] private string _cameraInsecure = "Camera chỉ chạy trên trang HTTPS.";
        [SerializeField] private string _cameraFailed = "Không tải được bộ nhận diện tay. Kiểm tra mạng rồi thử lại.";
        [SerializeField] private string _cameraUnsupported = "Camera chỉ dùng được khi chơi trên trình duyệt.";

        public string GameTitle => _gameTitle;
        public string InputHeading => _inputHeading;
        public string Keyboard => _keyboard;
        public string Camera => _camera;
        public string InputHint => _inputHint;
        public string InputSetting => _inputSetting;
        public string ReplayGuide => _replayGuide;
        public string KeyboardHeading => _keyboardHeading;
        public string KeyboardControls => _keyboardControls;
        public string Start => _start;
        public string GotIt => _gotIt;
        public string CameraHeading => _cameraHeading;
        public string CameraWhy => _cameraWhy;
        public string CameraOn => _cameraOn;
        public string CameraAsking => _cameraAsking;
        public string CameraLoading => _cameraLoading;
        public string CameraCalibrate => _cameraCalibrate;
        public string PracticeHeading => _practiceHeading;
        public string[] Practice => _practice;
        public string PracticeDone => _practiceDone;
        public string CameraReady => _cameraReady;
        public string Retry => _retry;
        public string UseKeyboard => _useKeyboard;
        public string CameraSwitch(string name) => string.Format(_cameraSwitch, name);

        public string CameraProblem(Player.TrackerState state) {
            switch (state) {
                case Player.TrackerState.Denied: return _cameraDenied;
                case Player.TrackerState.NoCamera: return _cameraMissing;
                case Player.TrackerState.Insecure: return _cameraInsecure;
                case Player.TrackerState.Failed: return _cameraFailed;
                default: return _cameraUnsupported;
            }
        }
        public string Play => _play;
        public string FunRace => _funRace;
        public string Levels => _levels;
        public string Bike => _bike;
        public string Settings => _settings;
        public string Back => _back;
        public string LevelNumber => _levelNumber;
        public string Locked => _locked;
        public string Volume => _volume;
        public string LowQuality => _lowQuality;
        public string BikeHint => _bikeHint;
        public string Chosen => _chosen;
        public string Colour => _colour;
    }
}
