# Phase 5 — Release Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The game live on its own web page (GDD: not itch.io or Facebook Instant Games), served correctly, reproducible from the repository, and tagged `v1.0.0`.

**Architecture:** CI builds the release Web player with `BuildScript.BuildWeb()` (Phase 2 task 9) and publishes it to a static host that can send `Content-Encoding` headers. A custom Web template gives a Vietnamese loading screen and a responsive canvas. Because browser saves belong to the site (IndexedDB), the final URL is fixed before the first public build.

**Tech Stack:** Unity 6000.4.7f1 Web build, GitHub Actions (GameCI builder), a static host with custom headers (Cloudflare Pages recommended; Netlify works the same way), Git tags.

**Spec:** [`Docs/GDD.md`](../GDD.md) §9 (download, compression), §10 (open questions: name, hosting); [`Docs/development_plan.md`](../development_plan.md) Phase 5 and §8 questions 12–13.

## Global Constraints

- Starts from `v1.0.0-rc.1` (Phase 4).
- Decided before task 1: the game's final name and the page's final URL (development plan §8, questions 12 and 13).
- The release build uses Brotli; decompression fallback is **off** when the host sends `Content-Encoding: br` (faster start), and stays **on** for a host that cannot (GitHub Pages).
- Nothing secret in the repository: hosting tokens and the Unity licence live in GitHub secrets.

## Review Focus

1. **Wrong headers in production** — `.wasm` served without `application/wasm`, or `.br` without `Content-Encoding: br`: the page fails to load. Check: task 3 step 3 inspects the live response headers.
2. **Changing the product or company name after launch** moves desktop save paths; changing the URL loses browser saves. Check: task 1 sets them once, before the first public build.
3. **A release built from a dirty or unknown commit.** Check: the CI build runs only on a tag and stamps the version and commit into the page.
4. **Old cached files after an update** (`dataCaching` on). Check: task 2 names build files with content hashes.
5. **Mobile visitors** (out of scope, GDD §10) landing on the page. Check: the template shows a short "Chơi trên máy tính" notice on touch-only devices instead of a broken game.

---

### Task 1: Release settings and identity — branch `build/release`

- [ ] **Step 1:** Set, through the connected Editor: product name (the final title), company name, `bundleVersion` `1.0.0`, Web favicon and icon.
- [ ] **Step 2:** Release player settings (skill `optimize-web` "Player Settings audit"): exceptions **None** unless a `try/catch` path needs them, code optimisation "Disk Size with LTO" applied as a CI build step (it lives in `Library/`, not in the repository), decompression fallback per the chosen host.
- [ ] **Step 3:** Verify from disk (`git diff ProjectSettings/`) and with the skill's Pre-Flight read; paste both into the PR.
- [ ] **Step 4:** Commit and PR — `build(build): set the release identity and Web settings`.

### Task 2: Web template — branch `build/web-template`

- [ ] **Step 1:** Custom template in `Assets/WebGLTemplates/ItRainedThisAfternoon/` (Unity's required folder; add it to `unity_conventions.md` §1): full-window responsive canvas, loading bar with "Đang tải…" and the game's logo, the touch-device notice, `<meta>` title, description and Open Graph image in Vietnamese.
- [ ] **Step 2:** Turn on "Name Files As Hashes" so updated builds never mix with cached files.
- [ ] **Step 3:** Check in Chrome and Firefox at 1366 × 768 and 1920 × 1080; the canvas fills the window without stretching the HUD.
- [ ] **Step 4:** Commit and PR — `build(build): add a Vietnamese Web template`.

### Task 3: Hosting and release pipeline — branch `ci/release`

- [ ] **Step 1:** Create the host project (Cloudflare Pages: direct upload from CI) on the final domain.
- [ ] **Step 2:** `.github/workflows/release.yml` on tags `v*`: GameCI `unity-builder@v4` with `targetPlatform: WebGL` and `buildMethod: ItRained.EditorTools.BuildScript.BuildWeb`, then upload `Builds/Web` with a `_headers` file:

```text
/Build/*.br
  Content-Encoding: br
/Build/*.wasm.br
  Content-Type: application/wasm
  Content-Encoding: br
/Build/*.js.br
  Content-Type: application/javascript
  Content-Encoding: br
/Build/*.data.br
  Content-Type: application/octet-stream
  Content-Encoding: br
```

- [ ] **Step 3:** Tag `v1.0.0-rc.2` to test the pipeline; on the preview URL check with DevTools → Network that the `.wasm.br` response carries `Content-Type: application/wasm` and `Content-Encoding: br`, and that the game starts.
- [ ] **Step 4:** Commit and PR — `ci(ci): build and publish tagged releases to the game's page`.

### Task 4: Launch — on `master`

- [ ] **Step 1:** Launch checklist on the live URL: loads within 10 s on a 20 Mbit/s connection; full playthrough; progress survives a reload; audio after the first click; the three browsers of Phase 4.
- [ ] **Step 2:** Tag `v1.0.0` and push the tag; the release workflow publishes.
- [ ] **Step 3:** Write the release notes (GitHub Release): what the game is, controls, known issues.
- [ ] **Step 4:** For two weeks after launch, every bug gets a `fix/<issue>` branch and a patch tag (`v1.0.1`, …). Saigon's rainy season starts in May: a launch or a push then suits the theme (development plan §1).
