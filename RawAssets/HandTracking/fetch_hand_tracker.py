"""Downloads the pinned MediaPipe hand tracker into Assets/StreamingAssets/HandTracking/ and checks every file's SHA-256
(Docs/plans/2026-11-12-camera-control.md). The files stay out of Git until Git LFS is set up (NOTICE.md there): run this
before a Web or Windows build, or camera mode reports that the tracker failed to load and offers the keyboard.

Run from the repository root, with any Python 3.8+:
    python RawAssets/HandTracking/fetch_hand_tracker.py

@mediapipe/tasks-vision 1.2.0 (Apache 2.0): vision_bundle.mjs and the module build of the WebAssembly runtime, the only
runtime files a module worker loads. hand_landmarker.task: the float16 hand model, version 1.
"""
import hashlib
import io
import os
import sys
import tarfile
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Assets", "StreamingAssets", "HandTracking")
PACKAGE = "https://registry.npmjs.org/@mediapipe/tasks-vision/-/tasks-vision-1.2.0.tgz"
PACKAGE_SHA256 = "535175845f4ef8509b0240a0831abe8bcb3fa882accda6d080a4ede562a50a71"
MODEL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
# (path inside the package, where it goes under OUT, SHA-256)
FILES = [
    ("package/vision_bundle.mjs", "vision_bundle.mjs",
     "870da5cfc43bfcf2a8b0f14e8152dae8c7e701722e1191b0e592b94b81b4127a"),
    ("package/wasm/vision_wasm_module_internal.js", "wasm/vision_wasm_module_internal.js",
     "60384c9014750321c0fc1d489b3329e5eaed0fcf3c328d404ecb1a6c75e89d17"),
    ("package/wasm/vision_wasm_module_internal.wasm", "wasm/vision_wasm_module_internal.wasm",
     "2e326b9d9584ac22e230c263f47e6fe694a7df1ce22a8546c72df0e5c0fc1066"),
]
MODEL_SHA256 = "fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1"
# The Windows player's models (NativeHandTracker): MediaPipe's palm detector and hand landmarker as ONNX, from Unity's
# BlazeHand sample (Apache 2.0). Imported by Inference Engine; BuildScript.BuildWindows turns them into .sentis files.
NATIVE_OUT = os.path.join(ROOT, "Assets", "Data", "HandTracking")
NATIVE = "https://huggingface.co/unity/inference-engine-blaze-hand/resolve/main/models/"
NATIVE_FILES = [
    ("hand_detector.onnx", "c620c7c17de68a6568d0ce9e1ee1335531b7c7a6567dfd1150856e20921cbba9"),
    ("hand_landmarks_detector.onnx", "e18a95135b40c732ea53d2dd6af66cbec6d3f8bf0296bb529a4c4be0e8349ec1"),
]


def download(url, sha256):
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != sha256:
        sys.exit(f"{url}: SHA-256 {digest}, expected {sha256}")
    return data


def write(relative, data, sha256, out=OUT):
    if hashlib.sha256(data).hexdigest() != sha256:
        sys.exit(f"{relative}: SHA-256 mismatch")
    path = os.path.join(out, relative)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    print(f"{relative}: {len(data) / 1e6:.1f} MB")


def main():
    with tarfile.open(fileobj=io.BytesIO(download(PACKAGE, PACKAGE_SHA256)), mode="r:gz") as package:
        for inside, relative, sha256 in FILES:
            write(relative, package.extractfile(inside).read(), sha256)
    write("hand_landmarker.task", download(MODEL, MODEL_SHA256), MODEL_SHA256)
    for name, sha256 in NATIVE_FILES:
        write(name, download(NATIVE + name, sha256), sha256, NATIVE_OUT)


if __name__ == "__main__":
    main()
