using UnityEngine;

namespace ItRained.Cameras {
    /// <summary>FOV widens with speed; the view leans into the turn.</summary>
    public static class CameraFeel {
        public static float Fov(float speed, float maxSpeed, CameraTuning camera) =>
            Mathf.Lerp(camera.RestFov, camera.FastFov, maxSpeed > 0f ? speed / maxSpeed : 0f); // Lerp clamps

         // Heading + is outward (a left turn); a positive Z roll tilts the view left, into it.
         public static float Roll(float heading, float maxHeading, CameraTuning camera) =>
            maxHeading > 0f ? camera.MaxRoll * Mathf.Clamp(heading / maxHeading, -1f, 1f) : 0f;
    }
}