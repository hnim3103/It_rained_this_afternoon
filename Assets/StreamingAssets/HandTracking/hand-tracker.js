// The page side of hand tracking (Docs/plans/2026-11-12-camera-control.md §3). No game logic here.
// start(): asks for the webcam first (state Asking 8), and only once it is allowed loads hand-worker.js and the tracker
// files (Loading 1, with `progress` 0-1), so a player who refuses downloads nothing. Then sends at most maxRate frames a
// second to the worker (a frame is skipped while the worker is busy) and keeps the latest result in `data`, the
// 88-float layout HandTracking.jslib copies into C#:
//   [0] state (Off 0, Loading 1, Running 2, Denied 3, NoCamera 4, Insecure 5, Failed 6, Asking 8), [1] result number;
//   then two hand slots of 43 floats: present (0 or 1) and 21 points as x, y.
// Points are mirrored (the screen's left is the player's left) and in image widths on both axes, y up from the image's
// bottom, so angles are true. Slot 0 is the hand further left. stop() closes the camera; the worker stays loaded.
(function () {
    "use strict";
    var State = { Off: 0, Loading: 1, Running: 2, Denied: 3, NoCamera: 4, Insecure: 5, Failed: 6, Asking: 8 };
    var PalmPoints = [0, 5, 9, 13, 17];

    var tracker = { state: State.Off, progress: 0, data: new Float32Array(88) };
    var worker = null, workerReady = false, video = null, stream = null, busy = false, timer = 0, session = 0;
    var preview = null, previewOn = false;

    function setState(state) {
        tracker.state = state;
        tracker.data[0] = state;
    }

    function fail(state, error) {
        if (error) {
            console.warn("hand tracking:", error);
        }
        stopCamera();
        setState(state);
    }

    function stopCamera() {
        session++;   // a camera that opens after this is closed again
        clearInterval(timer);
        timer = 0;
        busy = false;
        if (stream) {
            stream.getTracks().forEach(function (track) { track.stop(); });   // the camera's light goes off
            stream = null;
        }
    }

    function tick() {
        if (busy || !workerReady || !video || video.readyState < 2) {
            return;
        }
        busy = true;
        createImageBitmap(video).then(function (bitmap) {
            worker.postMessage({ type: "frame", bitmap: bitmap, t: performance.now() }, [bitmap]);
        }, function (error) {
            busy = false;
            console.warn("hand tracking: frame", error);
        });
    }

    function onResult(hands) {
        var aspect = video.videoHeight / video.videoWidth;   // image heights -> image widths
        var slots = hands.slice(0, 2).map(function (hand) {
            var points = new Float32Array(42), palm = 0;
            for (var i = 0; i < 21; i++) {
                points[2 * i] = 1 - hand[2 * i];                     // mirrored
                points[2 * i + 1] = (1 - hand[2 * i + 1]) * aspect;  // up, in image widths
            }
            PalmPoints.forEach(function (p) { palm += points[2 * p]; });
            return { palm: palm, points: points };
        }).sort(function (a, b) { return a.palm - b.palm; });
        var data = tracker.data;
        for (var slot = 0; slot < 2; slot++) {
            var at = 2 + 43 * slot;
            data[at] = slot < slots.length ? 1 : 0;
            if (slot < slots.length) {
                data.set(slots[slot].points, at + 1);
            }
        }
        data[1] += 1;
        if (previewOn) {
            drawPreview(slots);
        }
    }

    function drawPreview(slots) {
        var context = preview.getContext("2d"), w = preview.width, h = preview.height;
        context.save();
        context.translate(w, 0);
        context.scale(-1, 1);                                    // mirrored, like the points
        context.drawImage(video, 0, 0, w, h);
        context.restore();
        context.fillStyle = "#F5C518";
        slots.forEach(function (slot) {
            for (var i = 0; i < 21; i++) {
                var x = slot.points[2 * i] * w, y = h - slot.points[2 * i + 1] * w;   // back to pixels, y down
                context.fillRect(x - 2, y - 2, 4, 4);
            }
        });
    }

    function loadWorker(baseUrl) {
        try {
            worker = new Worker(baseUrl + "hand-worker.js", { type: "module" });
        } catch (error) {
            worker = null;
            fail(State.Failed, error);
            return;
        }
        worker.onerror = function (event) { worker = null; fail(State.Failed, event.message); };
        worker.onmessage = function (event) {
            var message = event.data;
            if (message.type === "progress") {
                tracker.progress = message.share;
            } else if (message.type === "ready") {
                workerReady = true;
                tracker.progress = 1;
                if (stream) {
                    setState(State.Running);
                }
            } else if (message.type === "error") {
                if (!workerReady) {
                    worker.terminate();
                    worker = null;   // a retry loads it again
                }
                fail(State.Failed, message.message);
            } else if (message.type === "result") {
                busy = false;
                if (tracker.state === State.Running) {
                    onResult(message.hands);
                }
            }
        };
        worker.postMessage({ type: "init" });
    }

    tracker.start = function (baseUrl, width, height, maxRate) {
        if (stream || tracker.state === State.Asking || tracker.state === State.Loading) {
            return;
        }
        if (!window.isSecureContext || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
            fail(State.Insecure);
            return;
        }
        setState(State.Asking);
        var mine = ++session;
        video = video || document.createElement("video");
        video.muted = true;
        video.playsInline = true;
        navigator.mediaDevices.getUserMedia({ video: { width: width, height: height, facingMode: "user" }, audio: false })
            .then(function (s) {
                if (mine !== session) {   // stopped while the browser asked
                    s.getTracks().forEach(function (track) { track.stop(); });
                    return null;
                }
                stream = s;
                video.srcObject = s;
                return video.play().then(function () {
                    timer = setInterval(tick, 1000 / maxRate);
                    if (workerReady) {
                        setState(State.Running);
                        return;
                    }
                    setState(State.Loading);
                    if (!worker) {
                        loadWorker(baseUrl);
                    }
                });
            })
            .catch(function (error) {
                var name = error && error.name;
                fail(name === "NotAllowedError" || name === "SecurityError" ? State.Denied
                    : name === "NotFoundError" || name === "OverconstrainedError" || name === "NotReadableError"
                        ? State.NoCamera : State.Failed, error);
            });
    };

    tracker.stop = function () {
        stopCamera();
        tracker.showPreview(false);
        setState(State.Off);
    };

    tracker.showPreview = function (show) {
        previewOn = show;
        if (show && !preview) {
            preview = document.createElement("canvas");
            preview.width = 240;
            preview.height = 180;
            preview.style.cssText = "position:fixed;right:8px;bottom:8px;z-index:10;border:2px solid #F5C518;pointer-events:none";
            document.body.appendChild(preview);
        }
        if (preview) {
            preview.style.display = show ? "block" : "none";
        }
    };

    window.handTracker = tracker;
})();
