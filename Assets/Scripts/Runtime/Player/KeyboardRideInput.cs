using UnityEngine;
using UnityEngine.InputSystem;

namespace ItRained.Player {
    /// <summary>Reads the Ride map: buttons are held state, Steer is the 1D axis.</summary>
    public sealed class KeyboardRideInput : RideInputSource {
        [SerializeField, Tooltip("leave empty to use the project-wide actions")] private InputActionAsset _actions;

        private InputAction _throttle;
        private InputAction _brake;
        private InputAction _steer;
        private InputAction _raincoat;

        internal InputActionAsset Actions { // tests set it before Awake
            get => _actions;
            set => _actions = value;
        }

        private void Awake() {
            if (_actions == null) {
                _actions = InputSystem.actions;
            }
            _throttle = _actions.FindAction("Ride/Throttle", throwIfNotFound: true);
            _brake = _actions.FindAction("Ride/Brake", throwIfNotFound: true);
            _steer = _actions.FindAction("Ride/Steer", throwIfNotFound: true);
            _raincoat = _actions.FindAction("Ride/Raincoat", throwIfNotFound: true);
        }

        private void OnEnable() => _actions.FindActionMap("Ride", throwIfNotFound: true).Enable();

        private void OnDisable() => _actions.FindActionMap("Ride", throwIfNotFound: true).Disable();

        public override RideCommands Read() => new RideCommands {
            Throttle = _throttle.IsPressed(),
            Brake = _brake.IsPressed(),
            Steer = _steer.ReadValue<float>(),
            HoldRaincoat = _raincoat.IsPressed(),
        };
    }
}