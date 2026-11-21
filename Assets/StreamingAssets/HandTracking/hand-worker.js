// Module worker: MediaPipe Hand Landmarker on the CPU, off the page's main thread (Docs/plans/2026-11-12-camera-control.md).
// Messages in: {type: "init"}, {type: "frame", bitmap, t}. Out: {type: "progress", share 0-1}, {type: "ready"},
// {type: "error", message}, {type: "result", hands: [[x0, y0, ... x20, y20], ...] in MediaPipe's normalised image
// coordinates, ms}.
import { FilesetResolver, HandLandmarker } from "./vision_bundle.mjs";

// The pinned files' sizes (NOTICE.md), for the progress line: a compressed response has no usable Content-Length.
const WasmBytes = 14466676;
const ModelBytes = 7819105;

let landmarker = null;

// Downloads a file, reporting the bytes as they come.
async function fetchBytes(url, onBytes) {
    const response = await fetch(url);
    if (!response.ok) {
        throw new Error(`${url}: HTTP ${response.status}`);
    }
    const reader = response.body.getReader();
    const chunks = [];
    for (;;) {
        const { done, value } = await reader.read();
        if (done) {
            break;
        }
        chunks.push(value);
        onBytes(value.length);
    }
    return new Blob(chunks);
}

self.onmessage = async (event) => {
    const message = event.data;
    if (message.type === "init") {
        try {
            let loaded = 0;
            const count = (bytes) => {
                loaded += bytes;
                self.postMessage({ type: "progress", share: Math.min(loaded / (WasmBytes + ModelBytes), 0.99) });
            };
            // true: the module build of the runtime, which a module worker loads with import()
            const fileset = await FilesetResolver.forVisionTasks(new URL("wasm", import.meta.url).href, true);
            const wasm = await fetchBytes(fileset.wasmBinaryPath, count);
            fileset.wasmBinaryPath = URL.createObjectURL(new Blob([wasm], { type: "application/wasm" }));
            const model = await fetchBytes(new URL("hand_landmarker.task", import.meta.url).href, count);
            landmarker = await HandLandmarker.createFromOptions(fileset, {
                baseOptions: { modelAssetBuffer: new Uint8Array(await model.arrayBuffer()), delegate: "CPU" },
                runningMode: "VIDEO",
                numHands: 2,
            });
            self.postMessage({ type: "ready" });
        } catch (error) {
            self.postMessage({ type: "error", message: String(error) });
        }
        return;
    }
    if (message.type === "frame") {
        const start = performance.now();
        let hands = [];
        try {
            const result = landmarker.detectForVideo(message.bitmap, message.t);
            hands = result.landmarks.map((hand) => hand.flatMap((point) => [point.x, point.y]));
        } catch (error) {
            self.postMessage({ type: "error", message: String(error) });
            return;
        } finally {
            message.bitmap.close();
        }
        self.postMessage({ type: "result", hands, ms: performance.now() - start });
    }
};
