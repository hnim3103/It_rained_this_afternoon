# Phase 0 — Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Finish Phase 0 without adding code to the repository: a TextMeshPro font asset that renders every Vietnamese letter, Web player settings for a small release build, and a first Web build of an empty scene running in three browsers.

**Architecture:** An agent drives the Unity Editor the user has open, through `unity command eval` (package `com.unity.pipeline`, skill `unity-cli`). Each step runs a C# statement block in the live Editor, saves, and is verified from disk. Nothing but assets and settings is committed. The scripted `BuildScript` arrives with CI in Phase 2 (task 2.9), when a headless build needs it.

**Tech Stack:** Unity 6000.4.7f1 with Web Build Support, TextMeshPro (in `com.unity.ugui` 2.0), Unity CLI 1.0 beta, `com.unity.pipeline` 0.9.1-exp.1.

**Spec:** [`Docs/GDD.md`](../GDD.md) §9 (Web constraints) and §10 (font risk); [`Docs/development_plan.md`](../development_plan.md) Phase 0.

## Global Constraints

- Done already: 0.1 setup (on `master`), 0.4 `chore/trim-packages`, 0.5 `chore/unity-pipeline`. Both branches must be merged before this plan starts; merge 0.4 first, then rebase 0.5 and let Unity regenerate `Packages/packages-lock.json`.
- The user opens the project in Unity **as a normal user** (not Administrator) and keeps it open; the agent never edits `ProjectSettings/*.asset` or `.asset` YAML by hand.
- Before every Editor step: `unity status` shows the Editor `ready`, and `unity command` lists `eval`. If not: stop and tell the user (Safe Mode means a compile error — fix it first, skill `unity-cli`).
- `eval` takes a statement block: no `using`, fully qualified type names, `return` a string to see results. Default timeout 30 s; pass `--timeout <s>` for long steps.
- After every write: `UnityEditor.AssetDatabase.SaveAssets()`, then verify **from disk** (`git diff`, or a fresh read after `AssetDatabase.Refresh()`), never only from the object just written (skill `optimize-web`, "Verify from disk").
- Third-party files come only from their official source and carry their licence file next to them.

## Review Focus

1. **Decomposed Vietnamese text:** text typed in some editors arrives as a base letter plus combining marks (U+0300, U+0301, U+0303, U+0309, U+0323) instead of one precomposed letter. The character set includes the combining marks so such strings still render. Check: step 2.6 verifies the five marks are in the atlas.
2. **Atlas overflow:** a 1024 × 1024 atlas may not hold every glyph at the chosen size; a glyph that does not fit silently falls back to a box. Check: step 2.6 asserts `missing` is empty for the whole set.
3. **Wrong server headers:** a host that serves `.br` files without `Content-Encoding: br` breaks loading unless decompression fallback is on. Check: step 3.6 serves the build from a server that sends no such header.
4. **Settings that only live in the open Editor:** a value applied through `eval` but never saved disappears when Unity closes. Check: steps 3.3 and 3.4 read the values back after `git diff` shows them in `ProjectSettings/`.
5. **Pipeline package in the player:** `com.unity.pipeline` must add nothing beyond its small attributes assembly to a release build. Check: step 3.7 reads the build report.

---

## File Structure

| File | Responsibility |
|---|---|
| `Assets/Fonts/BeVietnamPro/BeVietnamPro-Regular.ttf`, `BeVietnamPro-Bold.ttf`, `OFL.txt` | Source fonts and their licence (SIL Open Font License 1.1) |
| `Assets/Fonts/BeVietnamPro/VietnameseCharset.txt` | The exact characters baked into the atlases (data, so the atlases can be rebuilt) |
| `Assets/Fonts/BeVietnamPro-Regular SDF.asset`, `BeVietnamPro-Bold SDF.asset` | Static TMP font assets with their atlas texture and material as sub-assets |
| `Assets/TextMesh Pro/` | TMP Essential Resources (TMP Settings, default shaders); Unity's required location — add it to `unity_conventions.md` §1 |
| `ProjectSettings/ProjectSettings.asset`, `EditorBuildSettings.asset` | Web player settings |
| `Assets/Settings/Mobile_RPAsset.asset` | URP asset used by the Web quality level: soft shadows off |

---

### Task 1: Vietnamese TMP font — branch `chore/vietnamese-font`

**Files:** the font rows of the table above; `Docs/unity_conventions.md` §1 (add `Assets/TextMesh Pro/`).

**Interfaces:**
- Consumes: nothing.
- Produces: `Assets/Fonts/BeVietnamPro-Regular SDF.asset` set as the TMP default font; every later UI task uses it (`unity_conventions.md` §3.4 "Text").

- [ ] **Step 1: Branch and check the Editor**

```bash
git switch master && git pull --ff-only && git switch -c chore/vietnamese-font
unity status            # expect state "ready"
unity command           # expect "eval" in the list
```

- [ ] **Step 2: Download the fonts and the licence** into `Assets/Fonts/BeVietnamPro/` from Google Fonts' repository

```bash
mkdir -p Assets/Fonts/BeVietnamPro && cd Assets/Fonts/BeVietnamPro
curl -fsSLO https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Regular.ttf
curl -fsSLO https://github.com/google/fonts/raw/main/ofl/bevietnampro/BeVietnamPro-Bold.ttf
curl -fsSLO https://github.com/google/fonts/raw/main/ofl/bevietnampro/OFL.txt
cd -
```

Expected: three files, each larger than 1 KB (`ls -l`). Delete `Assets/Fonts/.gitkeep`.

- [ ] **Step 3: Write `Assets/Fonts/BeVietnamPro/VietnameseCharset.txt`** — UTF-8 without BOM, one line, exactly:

```text
 !"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\]^_`abcdefghijklmnopqrstuvwxyz{|}~ÀÁÂÃÈÉÊÌÍÒÓÔÕÙÚÝàáâãèéêìíòóôõùúýĂăĐđĨĩŨũƠơƯưẠạẢảẤấẦầẨẩẪẫẬậẮắẰằẲẳẴẵẶặẸẹẺẻẼẽẾếỀềỂểỄễỆệỈỉỊịỌọỎỏỐốỒồỔổỖỗỘộỚớỜờỞởỠỡỢợỤụỦủỨứỪừỬửỮữỰựỲỳỴỵỶỷỸỹ…–—‘’“”•·×°%
```

followed by the five combining marks U+0300 U+0301 U+0303 U+0309 U+0323 (write them with `printf '̣̀́̃̉' >> …` in Git Bash, no newline at the end).

- [ ] **Step 4: Import TMP Essential Resources and refresh**

```bash
unity command eval --timeout 120 --code 'UnityEditor.AssetDatabase.Refresh(); TMPro.TMP_PackageResourceImporter.ImportResources(true, false, false); return "ok";'
```

Expected: `Assets/TextMesh Pro/Resources/TMP Settings.asset` exists.

- [ ] **Step 5: Create the two static font assets**

Run once with `name` = `BeVietnamPro-Regular`, once with `BeVietnamPro-Bold`:

```bash
unity command eval --timeout 300 --code '
var name = "BeVietnamPro-Regular";
var font = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Font>("Assets/Fonts/BeVietnamPro/" + name + ".ttf");
var chars = System.IO.File.ReadAllText("Assets/Fonts/BeVietnamPro/VietnameseCharset.txt");
var asset = TMPro.TMP_FontAsset.CreateFontAsset(font, 72, 7, UnityEngine.TextCore.LowLevel.GlyphRenderMode.SDFAA, 2048, 1024, TMPro.AtlasPopulationMode.Dynamic, false);
string missing;
asset.TryAddCharacters(chars, out missing);
asset.atlasPopulationMode = TMPro.AtlasPopulationMode.Static;
var path = "Assets/Fonts/" + name + " SDF.asset";
UnityEditor.AssetDatabase.CreateAsset(asset, path);
asset.atlasTextures[0].name = name + " SDF Atlas";
UnityEditor.AssetDatabase.AddObjectToAsset(asset.atlasTextures[0], asset);
asset.material.name = name + " SDF Material";
UnityEditor.AssetDatabase.AddObjectToAsset(asset.material, asset);
UnityEditor.EditorUtility.SetDirty(asset);
UnityEditor.AssetDatabase.SaveAssets();
return "missing=[" + missing + "]";'
```

Expected: `missing=[]`. Sampling size 72 with padding 7 (10 %) follows `optimize-text-mesh-pro` (Latin 70–90); at that size the ~245 glyphs need the 2048 × 1024 atlas (1024 × 1024 overflows at `Ự`). A glyph still missing is absent from the font itself — Be Vietnam Pro has no `★`, so stars are sprite icons.

- [ ] **Step 6: Verify from disk**

```bash
unity command eval --code '
UnityEditor.AssetDatabase.Refresh();
var chars = System.IO.File.ReadAllText("Assets/Fonts/BeVietnamPro/VietnameseCharset.txt");
var result = "";
foreach (var name in new[] { "BeVietnamPro-Regular", "BeVietnamPro-Bold" })
{
    var asset = UnityEditor.AssetDatabase.LoadAssetAtPath<TMPro.TMP_FontAsset>("Assets/Fonts/" + name + " SDF.asset");
    uint[] missing;
    asset.HasCharacters(chars, out missing);
    result += name + ": mode=" + asset.atlasPopulationMode + " glyphs=" + asset.characterTable.Count + " missing=" + (missing == null ? 0 : missing.Length) + "\n";
}
return result;'
```

Expected: both `mode=Static`, about 240 glyphs, `missing=0`.

- [ ] **Step 7: Make Regular the TMP default font**

```bash
unity command eval --code '
var settings = UnityEditor.AssetDatabase.LoadAssetAtPath<TMPro.TMP_Settings>("Assets/TextMesh Pro/Resources/TMP Settings.asset");
var so = new UnityEditor.SerializedObject(settings);
so.FindProperty("m_defaultFontAsset").objectReferenceValue = UnityEditor.AssetDatabase.LoadAssetAtPath<TMPro.TMP_FontAsset>("Assets/Fonts/BeVietnamPro-Regular SDF.asset");
so.ApplyModifiedPropertiesWithoutUndo();
UnityEditor.AssetDatabase.SaveAssets();
return TMPro.TMP_Settings.defaultFontAsset.name;'
```

Expected: `BeVietnamPro-Regular SDF`, and `git diff "Assets/TextMesh Pro/Resources/TMP Settings.asset"` shows the new font GUID.

- [ ] **Step 8: Look at it** — ask the user to add a temporary TextMeshPro text to the open scene with `Ướt như chuột lột! Quê độ! Trễ giờ! Sếp đang gọi điện... Mưa rồi! Tấp vào lề (D)`, check that no glyph shows as a box, take a screenshot for the PR, then delete the object **without saving the scene**.

- [ ] **Step 9: Record the TMP folder** — add `├── TextMesh Pro/   # TMP Essential Resources (Unity's required location)` to the tree in `Docs/unity_conventions.md` §1.

- [ ] **Step 10: Commit, push, open the PR**

```bash
git rm -q Assets/Fonts/.gitkeep
git add Assets/Fonts "Assets/TextMesh Pro" "Assets/TextMesh Pro.meta" Docs/unity_conventions.md
git commit -m "chore(art): add Be Vietnam Pro TMP font assets with Vietnamese glyphs"
git push -u origin chore/vietnamese-font
```

The pre-commit hook checks every new file has its `.meta`. PR description: the screenshot from step 8.

---

### Task 2: Web player settings and the first Web build — branch `build/web-build`

**Files:** `ProjectSettings/ProjectSettings.asset`, `Assets/Settings/Mobile_RPAsset.asset` (written by the Editor).

**Interfaces:**
- Consumes: task 1 (the build shows the font's size cost).
- Produces: Web settings every later Web build uses; the baseline size and browser results recorded in `Docs/development_plan.md` §5 Phase 0.

- [ ] **Step 1: Branch and check the Editor** — `git switch master && git pull --ff-only && git switch -c build/web-build`, then `unity status` / `unity command` as in task 1.

- [ ] **Step 2: Switch the active platform to Web** (stored per machine in `Library/`, nothing to commit)

```bash
unity command eval --timeout 900 --code 'return UnityEditor.EditorUserBuildSettings.SwitchActiveBuildTarget(UnityEditor.BuildTargetGroup.WebGL, UnityEditor.BuildTarget.WebGL).ToString();'
```

Expected: `True`, after a reimport.

- [ ] **Step 3: Apply the player settings** (skill `optimize-web`; decompression fallback stays on until the host is chosen in task 5.2)

```bash
unity command eval --code '
var web = UnityEditor.Build.NamedBuildTarget.WebGL;
UnityEditor.PlayerSettings.WebGL.compressionFormat = UnityEditor.WebGLCompressionFormat.Brotli;
UnityEditor.PlayerSettings.WebGL.decompressionFallback = true;
UnityEditor.PlayerSettings.WebGL.exceptionSupport = UnityEditor.WebGLExceptionSupport.ExplicitlyThrownExceptionsOnly;
UnityEditor.PlayerSettings.WebGL.dataCaching = true;
UnityEditor.PlayerSettings.WebGL.memoryGrowthMode = UnityEditor.WebGLMemoryGrowthMode.Geometric;
UnityEditor.PlayerSettings.stripEngineCode = true;
UnityEditor.PlayerSettings.SetManagedStrippingLevel(web, UnityEditor.ManagedStrippingLevel.High);
UnityEditor.PlayerSettings.SetIl2CppCodeGeneration(web, UnityEditor.Build.Il2CppCodeGeneration.OptimizeSize);
UnityEditor.PlayerSettings.SetApiCompatibilityLevel(web, UnityEditor.ApiCompatibilityLevel.NET_Standard);
UnityEditor.AssetDatabase.SaveAssets();
return "ok";'
```

- [ ] **Step 4: Soft shadows off for the Web quality level** — WebGL already defaults to the `Mobile` level (`QualitySettings.asset`, `WebGL: 0`), which uses `Mobile_RPAsset`:

```bash
unity command eval --code '
var urp = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Object>("Assets/Settings/Mobile_RPAsset.asset");
var so = new UnityEditor.SerializedObject(urp);
so.FindProperty("m_SoftShadowsSupported").boolValue = false;
so.ApplyModifiedPropertiesWithoutUndo();
UnityEditor.AssetDatabase.SaveAssets();
return "soft shadows: " + so.FindProperty("m_SoftShadowsSupported").boolValue;'
```

- [ ] **Step 5: Verify from disk**

Run: `git diff --stat` — expected: `ProjectSettings/ProjectSettings.asset` and `Assets/Settings/Mobile_RPAsset.asset` changed. Then run the Pre-Flight read snippet from the `optimize-web` skill ("Reading the settings this skill audits") through `unity command eval` and paste its output into the PR. Expected: `compressionFormat=Brotli`, `decompressionFallback=True`, `stripEngineCode=True`, `managedStrippingLevel=High`, `il2cppCodeGeneration=OptimizeSize`, `exceptionSupport=ExplicitlyThrownExceptionsOnly`, `dataCaching=True`, `memoryGrowthMode=Geometric`.

- [ ] **Step 6: Build the empty scene and serve it**

```bash
unity command eval --timeout 1800 --code '
var options = new UnityEditor.BuildPlayerOptions
{
    scenes = new[] { "Assets/Scenes/SampleScene.unity" },
    locationPathName = "Builds/Web",
    target = UnityEditor.BuildTarget.WebGL,
    options = UnityEditor.BuildOptions.None,
};
var report = UnityEditor.BuildPipeline.BuildPlayer(options);
return report.summary.result + " " + report.summary.totalSize + " bytes, " + report.summary.totalErrors + " errors";'
python -m http.server 8000 --directory Builds/Web
```

Expected: `Succeeded`, 0 errors. The user opens `http://localhost:8000` in Chrome, Edge and Firefox; the scene renders (the plain server sends no `Content-Encoding`, so this also proves the decompression fallback). Note `du -sh Builds/Web` in the PR. If `eval` times out, build from File → Build Profiles → Build with the same output folder.

- [ ] **Step 7: Read the build report** — Window → General → Build Report (or `Library/LastBuild.buildreport`): list the five largest items in the PR and confirm no `Unity.Pipeline` assembly other than `Unity.Pipeline.Attributes` was included. If `Unity.Pipeline` itself is in the build, record it in `Docs/development_plan.md` §7 and propose removing the package before Phase 2.

- [ ] **Step 8: Record the baseline** — add one line under Phase 0 in `Docs/development_plan.md`: build size, browsers tested, date.

- [ ] **Step 9: Commit, push, open the PR**

```bash
git add ProjectSettings/ProjectSettings.asset Assets/Settings/Mobile_RPAsset.asset Docs/development_plan.md
git commit -m "build(build): set Web player settings for a small release build"
git push -u origin build/web-build
```

`Builds/` is ignored and stays out of the commit.
