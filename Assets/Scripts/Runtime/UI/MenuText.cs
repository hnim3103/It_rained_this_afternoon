using UnityEngine;

namespace ItRained.UI {
    /// <summary>Every line the menu shows; edit Data/Text/MenuText.asset. Lines marked draft await the designer.</summary>
    [CreateAssetMenu(menuName = "It Rained/Menu Text", fileName = "MenuText")]
    public sealed class MenuText : ScriptableObject {
        [SerializeField] private string _gameTitle = "It rained this afternoon";
        [SerializeField, Tooltip("draft")] private string _tagline = "Một chiều Sài Gòn, trời đổ mưa…";
        [SerializeField] private string _play = "Chơi";
        [SerializeField] private string _levels = "Chọn màn";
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

        public string GameTitle => _gameTitle;
        public string Tagline => _tagline;
        public string Play => _play;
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
