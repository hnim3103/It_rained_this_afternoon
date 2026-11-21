namespace ItRained.UI {
    /// <summary>The camera setup screen's steps, in order; Problem stops it (the tracker cannot run).</summary>
    public enum CameraSetupStep {
        Why,           // first time only: why the camera, and the privacy line, before the browser asks
        Asking,        // the browser's permission prompt
        Loading,       // the tracker files (about 22 MB the first time)
        Calibrating,   // still fists record the grip
        Go,            // first time only, from here to Resume: each gesture once
        Steer,
        Brake,
        Raincoat,
        Pause,
        Resume,
        Done,
        Problem,
    }
}
