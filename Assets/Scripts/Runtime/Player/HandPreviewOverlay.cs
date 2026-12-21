using UnityEngine;

namespace ItRained.Player {
    /// <summary>
    /// The Windows player's camera preview: NativeHandTracker's webcam picture, mirrored, with the tracked points, in the
    /// bottom-right corner where the Web build's page draws its own (hand-tracker.js, same size and colour). Enabled only
    /// while the preview is on.
    /// </summary>
    public sealed class HandPreviewOverlay : MonoBehaviour {
        private const float Width = 240f;
        private const float Height = 180f;
        private const float Margin = 8f;
        private const float Dot = 4f;
        private static readonly Color DotColour = new Color32(0xF5, 0xC5, 0x18, 0xFF);

        internal NativeHandTracker Source { get; set; }

        private void OnGUI() {
            Texture picture = Source?.Picture;
            if (picture == null || Event.current.type != EventType.Repaint) {
                return;
            }
            var area = new Rect(Screen.width - Width - Margin, Screen.height - Height - Margin, Width, Height);
            GUI.DrawTextureWithTexCoords(area, picture, new Rect(1f, 0f, -1f, 1f));   // mirrored, like the points
            Color before = GUI.color;
            GUI.color = DotColour;
            float[] points = Source.Points;
            for (int slot = 0; slot < 2; slot++) {
                int at = 2 + slot * (1 + 2 * HandPose.PointCount);
                if (points[at] < 0.5f) {
                    continue;
                }
                for (int i = 0; i < HandPose.PointCount; i++) {
                    float x = area.x + points[at + 1 + 2 * i] * area.width;
                    float y = area.yMax - points[at + 2 + 2 * i] * area.width;   // image widths up from the bottom
                    GUI.DrawTexture(new Rect(x - Dot / 2f, y - Dot / 2f, Dot, Dot), Texture2D.whiteTexture);
                }
            }
            GUI.color = before;
        }
    }
}
