using UnityEngine;

namespace ItRained.Core {
    /// <summary>Every player-facing line; edit Data/Text/GameText.asset. Defaults are the GDD copy.</summary>
    [CreateAssetMenu(menuName = "It Rained/Game Text", fileName = "GameText")]
    public sealed class GameTextTable : ScriptableObject {
        [Header("Result (GDD §3)")]
        [SerializeField] private string _soaked = "Ướt như chuột lột!";
        [SerializeField] private string _embarrassed = "Quê độ!";
        [SerializeField] private string _late = "Trễ giờ! Sếp đang gọi điện...";
        [SerializeField] private string _won = "Tới nơi rồi! Khô ráo, đúng giờ.";
        [SerializeField, Tooltip("{0} = stars")] private string _stars = "{0} / 3 sao";
        [SerializeField] private string _resultHint = "R: chơi lại    Enter: màn tiếp    M: về menu";
        [SerializeField] private string _paused = "Tạm dừng\nEsc: chơi tiếp    R: chơi lại    M: về menu";


        [Header("Intro and pause")]
        [SerializeField, Tooltip("{0} m, {1} s, {2} wet limit, {3} embarrassment limit")]
        private string _goals = "Quãng đường {0:0} m, thời gian {1:0} giây\nƯớt tối đa {2:0}, quê tối đa {3:0}";
        [SerializeField] private string _startHint = "Nhấn Enter để bắt đầu";

        [Header("Riding (GDD §7)")]
        [SerializeField] private string _pullOverHint = "Mưa rồi! Tấp vào lề (D)";

        [Header("Level 1 hints (phase 2 plan, task 8; drafts but the pull-over line)")]
        [SerializeField] private string _throttleHint = "Giữ W để chạy";
        [SerializeField] private string _changeLaneHint = "Giữ A để ra làn ngoài, nhanh hơn";
        [SerializeField] private string _holdRaincoatHint = "Giữ E để mặc áo mưa";
        [SerializeField] private string _backToSpeedHint = "Nhìn gương trái trước khi ra làn ngoài";

        [SerializeField, Tooltip("HUD bar label")] private string _wetLabel = "Ướt";
        [SerializeField, Tooltip("HUD bar label")] private string _embarrassmentLabel = "Quê";

        public string Soaked => _soaked;
        public string Embarrassed => _embarrassed;
        public string Late => _late;
        public string Won => _won;
        public string Stars => _stars;
        public string ResultHint => _resultHint;
        public string Goals => _goals;
        public string StartHint => _startHint;
        public string Paused => _paused;
        public string PullOverHint => _pullOverHint;
        public string ThrottleHint => _throttleHint;
        public string ChangeLaneHint => _changeLaneHint;
        public string HoldRaincoatHint => _holdRaincoatHint;
        public string BackToSpeedHint => _backToSpeedHint;
        public string WetLabel => _wetLabel;
        public string EmbarrassmentLabel => _embarrassmentLabel;

        public string ForOutcome(RunOutcome outcome) {
            switch (outcome) {
                case RunOutcome.Soaked: return _soaked;
                case RunOutcome.Embarressed: return _embarrassed;
                case RunOutcome.Late: return _late;
                case RunOutcome.Won: return _won;
                default: return string.Empty;
            }
        }
    }
}
