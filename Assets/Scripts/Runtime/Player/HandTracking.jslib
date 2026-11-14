// The bridge between WebHandTracker and StreamingAssets/HandTracking/hand-tracker.js
// (Docs/plans/2026-11-12-camera-control.md §3). ES5 only. hand-tracker.js is loaded on the first Start, never with the
// game. Reads go through the current HEAPF32 every call: the heap can grow and replace the view.
mergeInto(LibraryManager.library, {
    HandTracking_Start: function (baseUrlPtr, width, height, maxRate) {
        var base = UTF8ToString(baseUrlPtr);
        if (window.handTracker) {
            window.handTracker.start(base, width, height, maxRate);
            return;
        }
        if (window.handTrackerScript && !window.handTrackerLoadFailed) {
            return;   // still loading; its onload starts the tracker
        }
        window.handTrackerLoadFailed = false;
        var script = document.createElement("script");
        script.src = base + "hand-tracker.js";
        script.onload = function () { window.handTracker.start(base, width, height, maxRate); };
        script.onerror = function () { window.handTrackerLoadFailed = true; };
        window.handTrackerScript = script;
        document.head.appendChild(script);
    },

    HandTracking_Stop: function () {
        if (window.handTracker) {
            window.handTracker.stop();
        }
    },

    HandTracking_ShowPreview: function (show) {
        if (window.handTracker) {
            window.handTracker.showPreview(!!show);
        }
    },

    // TrackerState: while hand-tracker.js itself loads, the browser is about to ask for the camera (Asking 8).
    HandTracking_State: function () {
        if (window.handTracker) {
            return window.handTracker.state;
        }
        return window.handTrackerLoadFailed ? 6 : (window.handTrackerScript ? 8 : 0);
    },

    HandTracking_Progress: function () {
        return window.handTracker ? window.handTracker.progress : 0;
    },

    // Copies the 88-float result into the C# buffer at ptr.
    HandTracking_Read: function (ptr) {
        if (window.handTracker) {
            HEAPF32.set(window.handTracker.data, ptr >> 2);
        }
    },
});
