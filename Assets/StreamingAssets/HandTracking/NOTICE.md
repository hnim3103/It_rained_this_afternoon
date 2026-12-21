# Hand tracking files

Camera control ([`Docs/plans/2026-11-12-camera-control.md`](../../../Docs/plans/2026-11-12-camera-control.md)) runs
Google's MediaPipe Hand Landmarker in the browser. These files load only when the player starts camera mode, never
with the game.

| File | Source | Version | SHA-256 | Licence |
|---|---|---|---|---|
| `vision_bundle.mjs` (156,344 B) | [`@mediapipe/tasks-vision`](https://www.npmjs.com/package/@mediapipe/tasks-vision), `https://registry.npmjs.org/@mediapipe/tasks-vision/-/tasks-vision-1.2.0.tgz` (package SHA-256 `535175845f4ef8509b0240a0831abe8bcb3fa882accda6d080a4ede562a50a71`) | 1.2.0 | `870da5cfc43bfcf2a8b0f14e8152dae8c7e701722e1191b0e592b94b81b4127a` | Apache 2.0 |
| `wasm/vision_wasm_module_internal.js` (334,166 B) | same package | 1.2.0 | `60384c9014750321c0fc1d489b3329e5eaed0fcf3c328d404ecb1a6c75e89d17` | Apache 2.0 |
| `wasm/vision_wasm_module_internal.wasm` (14,466,676 B) | same package | 1.2.0 | `2e326b9d9584ac22e230c263f47e6fe694a7df1ce22a8546c72df0e5c0fc1066` | Apache 2.0 |
| `hand_landmarker.task` (7,819,105 B) | `https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task` | float16, 1 | `fbc2a30080c3c557093b5ddfc334698132eb341044ccee322ccf8bcf3607cde1` | see the model card (checked in task 5) |

The Windows player runs the same two models in the game instead (`NativeHandTracker`), from ONNX files in
`Assets/Data/HandTracking/` that the same script downloads and that stay out of Git too:

| File | Source | SHA-256 | Licence |
|---|---|---|---|
| `hand_detector.onnx` (4,589,374 B) | `https://huggingface.co/unity/inference-engine-blaze-hand/resolve/main/models/hand_detector.onnx` | `c620c7c17de68a6568d0ce9e1ee1335531b7c7a6567dfd1150856e20921cbba9` | Apache 2.0 |
| `hand_landmarks_detector.onnx` (10,903,207 B) | `https://huggingface.co/unity/inference-engine-blaze-hand/resolve/main/models/hand_landmarks_detector.onnx` | `e18a95135b40c732ea53d2dd6af66cbec6d3f8bf0296bb529a4c4be0e8349ec1` | Apache 2.0 |

`BlazeHands.cs` follows Unity's BlazeDetectionSample/Hand (github.com/Unity-Technologies/sentis-samples) for the
anchors, the crops and the decoding. The test picture `Assets/Tests/EditMode/Images/hand.png` is that sample's
`hand_landmarker_input.png` (Apache 2.0).

Apache License 2.0: <https://www.apache.org/licenses/LICENSE-2.0>.

**Getting them:** `python RawAssets/HandTracking/fetch_hand_tracker.py` from the repository root downloads all four and
checks every SHA-256. They are not in Git yet: Git LFS is not installed on every machine. `.gitattributes` already
sends `*.wasm` and `*.task` under this folder through LFS, so once LFS is installed they can be committed as they are.
`hand-worker.js` holds the `.wasm` and `.task` sizes for its progress line: update them with a new version.

`hand-tracker.js`, `hand-worker.js` and this file are the game's own.
