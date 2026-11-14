"""Downloads the pinned MediaPipe hand tracker into Assets/StreamingAssets/HandTracking/ and checks every file's SHA-256
(Docs/plans/2026-11-12-camera-control.md). The files stay out of Git until Git LFS is set up (NOTICE.md there): run this
before a Web build, or camera mode reports that the tracker failed to load and offers the keyboard.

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


def download(url, sha256):
    with urllib.request.urlopen(url, timeout=120) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if digest != sha256:
        sys.exit(f"{url}: SHA-256 {digest}, expected {sha256}")
    return data


def write(relative, data, sha256):
    if hashlib.sha256(data).hexdigest() != sha256:
        sys.exit(f"{relative}: SHA-256 mismatch")
    path = os.path.join(OUT, relative)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data)
    print(f"{relative}: {len(data) / 1e6:.1f} MB")


def main():
    with tarfile.open(fileobj=io.BytesIO(download(PACKAGE, PACKAGE_SHA256)), mode="r:gz") as package:
        for inside, relative, sha256 in FILES:
            write(relative, package.extractfile(inside).read(), sha256)
    write("hand_landmarker.task", download(MODEL, MODEL_SHA256), MODEL_SHA256)


if __name__ == "__main__":
    main()
