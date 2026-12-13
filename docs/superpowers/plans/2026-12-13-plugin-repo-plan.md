# Unified Dalamud Plugin Repository Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Consolidate distribution of AutoMarket, KaySquadron, StockTracker, and
CopeSeetheMeld into one public umbrella repo (`Landelor/plugin-repo`) with one
Dalamud custom-repo URL, releases pushed there automatically by each plugin's
own tag-triggered CI, StockTracker's source made private, and the three
now-redundant per-plugin `pluginmaster.json` files removed/redirected.

**Architecture:** A new public GitHub repo (`plugin-repo`) holds the combined
`pluginmaster.json`, per-plugin icons, and one GitHub Release per
plugin-version (asset = that plugin's `latest.zip`). Each of the four plugin
repos gets a tag-triggered GitHub Actions workflow (KaySquadron's existing one
adapted, the other three built from its pattern) that builds, zips, and pushes
the release asset + a single-entry update to `plugin-repo`'s manifest, using a
PAT scoped to `contents: write` on `plugin-repo` only, stored as the
`UMBRELLA_REPO_TOKEN` secret in all four repos.

**Tech Stack:** GitHub Actions (windows-latest runners, actions/setup-dotnet,
Dalamud dev runtime via goatcorp/dalamud-distrib), `dotnet build` with
`Dalamud.NET.Sdk`/`DalamudPackager`, `softprops/action-gh-release`, GitHub REST
API (`curl`) for the manifest commit/secret setup, `jq`/Python for JSON edits.

**Spec:** `C:\Users\riaan\AppData\Local\hermes\cache\scratch\plugin-repo-design.md`

## Global Constraints

- `plugin-repo` must stay public — Dalamud fetches manifest/zip/icon with no auth.
- Default `GITHUB_TOKEN` in Actions is scoped to its own repo only; cross-repo
  pushes need the separate `UMBRELLA_REPO_TOKEN` secret, `contents: write`
  scope on `plugin-repo` only (least privilege — not org-wide, not access to
  the four source repos).
- The manifest-update step must pull-rebase-retry (up to ~5 attempts) before
  pushing, since up to four workflows can write to the same file concurrently.
- `plugin-repo`'s default branch stays unprotected (no required
  reviews/status checks) so the bot pushes never get rejected.
- Each manifest entry's `RepoUrl` must keep pointing at that plugin's real
  source repo (AGPL distribution-source requirement) — except StockTracker,
  whose source repo is deliberately going private (owner's explicit call).
- Only `Landelor/StockTracker` changes visibility; AutoMarket, KaySquadron,
  CopeSeetheMeld stay public.
- Each plugin's old `pluginmaster.json` is replaced with a redirect
  note, not kept in sync and not left stale silently.

## Review Focus

- A release tag pushed on two plugins within the same few minutes must not
  lose either update to `plugin-repo/pluginmaster.json` (the concurrency case
  the design doc flags as highest risk) — covered by Task 3's retry-loop test.
- A plugin's `DownloadLinkInstall`/`DownloadLinkUpdate`/`IconUrl` in the
  combined manifest must point at `plugin-repo`, never back at the plugin's
  own repo — covered by Task 2's manifest-shape check and each Task 4-7
  verification.
- The umbrella PAT must not be usable against the four source repos (scope
  leak) — covered by Task 1's token-scope verification.
- A workflow run that fails partway (e.g. build succeeds, umbrella push
  fails) must surface as a failed Actions run, not a silently-partial
  release — covered by each Task 4-7's failure-path check.
- Someone still on an old per-plugin `pluginmaster.json` URL must get a
  clear signal to move, not a silently frozen version — covered by Task 8.

---

### Task 1: Create `plugin-repo` and the cross-repo PAT

**Files:**
- Create (in a fresh local clone): `plugin-repo/pluginmaster.json`
- Create: `plugin-repo/README.md`
- Create: `plugin-repo/images/<Plugin>/icon.png` (×4, copied from each
  plugin's current icon)
- Create: `plugin-repo/docs/superpowers/specs/2026-12-13-plugin-repo-design.md`
  (copy of the approved design doc)
- Create: `plugin-repo/docs/superpowers/plans/2026-12-13-plugin-repo-plan.md`
  (this file)

**Interfaces:**
- Produces: the manifest shape every later task's workflow writes into —
  a JSON array of 4 objects, each with (at minimum) `InternalName`,
  `AssemblyVersion`, `RepoUrl`, `IconUrl`, `DownloadLinkInstall`,
  `DownloadLinkUpdate`, `LastUpdate` (unix epoch string). `DownloadLinkInstall`
  / `DownloadLinkUpdate` for plugin `X` version `V` resolve to
  `https://github.com/Landelor/plugin-repo/releases/download/X-V/latest.zip`.
  `IconUrl` resolves to
  `https://raw.githubusercontent.com/Landelor/plugin-repo/<default-branch>/images/X/icon.png`.

- [ ] **Step 1: Create the repo**

`gh repo create Landelor/plugin-repo --public --description "Unified Dalamud custom-repo for AutoMarket, KaySquadron, StockTracker, CopeSeetheMeld"`
(fall back to the credential-helper + REST `POST /user/repos` pattern from
references/release-publishing.md if `gh` isn't usable).

- [ ] **Step 2: Seed the manifest with current known values**

Write `pluginmaster.json` as a 4-entry array, values copied from the four
existing per-plugin manifests found on disk (Author, Name, InternalName,
Punchline, Description, DalamudApiLevel, Tags, etc. — carry these over
verbatim), with `RepoUrl`/`IconUrl`/`DownloadLinkInstall`/
`DownloadLinkUpdate` rewritten per the Interfaces block above, current
`AssemblyVersion` from each source repo's own manifest for now (Task 4-7
will overwrite these for real on the first automated release).

- [ ] **Step 3: Copy icons, write README, commit docs**

Copy each plugin's current `images/icon.png` into
`plugin-repo/images/<Plugin>/icon.png`. Write a short README stating this
repo is machine-maintained by each plugin's own CI and should not be
hand-edited. Copy in the design doc and this plan under `docs/superpowers/`.
Commit and push all of the above to the default branch.

- [ ] **Step 4: Create the scoped PAT**

Create a fine-grained PAT (GitHub Settings → Developer settings → Fine-grained
tokens) scoped to repository `Landelor/plugin-repo` only, permission
`Contents: Read and write`, no other repos, no other permissions. This step
needs you (the user) to do it in the browser — GitHub doesn't allow one
token to mint another. Hand the token back via the vault tool, not pasted in
chat.

- [ ] **Step 5: Verify token scope**

`curl -H "Authorization: token $PAT" https://api.github.com/repos/Landelor/plugin-repo` → expect 200.
`curl -H "Authorization: token $PAT" https://api.github.com/repos/Landelor/StockTracker` → expect 403/404 (confirms it has no access beyond `plugin-repo`).

- [ ] **Step 6: Add the secret to all four plugin repos**

For each of `auto-market`, `KaySquadron`, `StockTracker`, `CopeSeetheMeld`:
`gh secret set UMBRELLA_REPO_TOKEN --repo Landelor/<repo> --body "$PAT"`
(or the REST `PUT /repos/{owner}/{repo}/actions/secrets/UMBRELLA_REPO_TOKEN`
with libsodium-sealed value, if `gh` is unavailable).

- [ ] **Step 7: Verify**

`gh secret list --repo Landelor/<repo>` for each of the four shows
`UMBRELLA_REPO_TOKEN` present (value itself is never retrievable — presence
is the only check possible).

- [ ] **Step 8: Commit**

Nothing further to commit locally beyond what Step 3 already pushed to
`plugin-repo`; confirm `git log` on `plugin-repo` shows the seed commit.

---

### Task 2: Build the shared "publish to umbrella" workflow step

**Files:**
- Create: `plugin-repo/.github/scripts/update-manifest.py` (lives in
  `plugin-repo` since it's checked out fresh by each plugin's workflow via
  `actions/checkout` with `repository: Landelor/plugin-repo`)

**Interfaces:**
- Consumes: env vars `PLUGIN_INTERNAL_NAME`, `PLUGIN_VERSION` (the
  `AssemblyVersion` string), `PLUGIN_REPO_URL`, `PLUGIN_ICON_PATH` (local
  path to the icon to copy in, optional — only needed the first time or when
  an icon changes).
- Produces: a script callable as
  `python update-manifest.py` from inside a checkout of `plugin-repo`, that
  (1) loads `pluginmaster.json`, (2) replaces the one array entry whose
  `InternalName == PLUGIN_INTERNAL_NAME` with updated `AssemblyVersion`,
  `LastUpdate` (current unix epoch), `DownloadLinkInstall`/
  `DownloadLinkUpdate` built from `PLUGIN_INTERNAL_NAME`+`PLUGIN_VERSION`,
  (3) writes the file back, (4) returns exit code 0 on success / 1 if no
  matching entry was found (fail loudly, never silently append or no-op).

- [ ] **Step 1: Write `update-manifest.py` per the Interfaces contract above**

- [ ] **Step 2: Write a throwaway local test**

In a scratch clone of `plugin-repo`, run the script with
`PLUGIN_INTERNAL_NAME=StockTracker PLUGIN_VERSION=9.9.9.9` and confirm only
StockTracker's entry changed (diff the file before/after).

- [ ] **Step 3: Write the reusable "commit with retry" shell step**

A bash snippet (to be pasted into each plugin's workflow, not its own file —
GitHub Actions has no clean cross-repo "reusable step" primitive without a
separate composite-action repo, which is unnecessary complexity here):

```bash
for i in 1 2 3 4 5; do
  git -C plugin-repo pull --rebase origin main
  python plugin-repo/.github/scripts/update-manifest.py
  git -C plugin-repo add pluginmaster.json
  git -C plugin-repo commit -m "Update $PLUGIN_INTERNAL_NAME to $PLUGIN_VERSION" --allow-empty
  if git -C plugin-repo push origin main; then break; fi
  if [ "$i" -eq 5 ]; then echo "manifest push failed after 5 retries"; exit 1; fi
  sleep $((RANDOM % 5 + 1))
done
```

- [ ] **Step 4: Verify the retry logic manually**

Simulate a conflicting push (push an unrelated commit to `plugin-repo` from
a second clone between pull and push in the loop above) and confirm the
loop recovers on retry rather than failing on the first conflict.

- [ ] **Step 5: Commit**

Commit `update-manifest.py` to `plugin-repo`.

---

### Task 3: KaySquadron — adapt existing release workflow

**Files:**
- Modify: `KaySquadron/.github/workflows/release.yml`

**Interfaces:**
- Consumes: Task 2's `update-manifest.py` contract and retry-loop snippet.
- Produces: nothing new consumed by later tasks (each plugin repo's workflow
  is independent).

- [ ] **Step 1: Add steps after the existing "Create GitHub Release" step**

Add: checkout `Landelor/plugin-repo` into `plugin-repo/` (using
`UMBRELLA_REPO_TOKEN` for push access), upload `KaySquadron.zip` as
`latest.zip` to a `plugin-repo` release tagged `KaySquadron-${{ github.ref_name }}`
(via `softprops/action-gh-release` pointed at `repository: Landelor/plugin-repo`
and `token: ${{ secrets.UMBRELLA_REPO_TOKEN }}`), then run the Task 2
retry-loop with `PLUGIN_INTERNAL_NAME=KaySquadron PLUGIN_VERSION=${{ github.ref_name }}`.

- [ ] **Step 2: Keep the existing own-repo release step as-is** (no change —
  KaySquadron keeps publishing to its own repo too; harmless, costs nothing).

- [ ] **Step 3: Validate end-to-end with a real tagged release**

Bump `KaySquadron`'s version by its own project convention (check
`git tag --list`/`git log` for the real next value, per the dalamud-plugin-development
skill's versioning note) and push the tag.

- [ ] **Step 4: Verify**

`gh run list --repo Landelor/KaySquadron -L 1` shows the new run succeeded
(not just "exists" — check conclusion). `curl -sL plugin-repo`'s raw
`pluginmaster.json` shows KaySquadron's entry at the new version. The
release-asset URL for that version 200s via `curl -sIL`.

- [ ] **Step 5: Commit**

```bash
git add .github/workflows/release.yml
git commit -m "ci: publish releases to the plugin-repo umbrella"
git push
```

---

### Task 4: AutoMarket — new release workflow

**Files:**
- Create: `auto-market/.github/workflows/release.yml`

**Interfaces:**
- Consumes: Task 2's contract. Same shape as Task 3's workflow, built from
  KaySquadron's pattern (dotnet build + Dalamud dev runtime download + zip +
  umbrella push), triggered on the same tag pattern convention AutoMarket's
  own manifest already uses for `AssemblyVersion` (currently `0.9.0.0`-style
  4-segment versions, matching KaySquadron's `"*.*.*.*"` tag trigger).

- [ ] **Step 1: Write the workflow** (build step targets
  `auto-market/<ActualCsprojName>.csproj` — confirm the real project path
  first, don't assume it matches the repo's display name)
- [ ] **Step 2: Validate with a real tagged release** (next version per
  AutoMarket's own tag history/convention)
- [ ] **Step 3: Verify** (same three checks as Task 3 Step 4, for AutoMarket)
- [ ] **Step 4: Commit and push**

---

### Task 5: StockTracker — new release workflow + make repo private

**Files:**
- Create: `StockTracker/.github/workflows/release.yml`

**Interfaces:**
- Consumes: Task 2's contract. Same shape as Task 4.

- [ ] **Step 1: Write the workflow**, built from the same pattern.
- [ ] **Step 2: Validate with a real tagged release**
- [ ] **Step 3: Verify** (same three checks)
- [ ] **Step 4: Commit and push the workflow** (while the repo is still
  public — simpler to debug a CI failure with public Action logs; flip
  visibility only once a real release has round-tripped successfully)
- [ ] **Step 5: Make `Landelor/StockTracker` private**

`gh repo edit Landelor/StockTracker --visibility private` (or
`PATCH /repos/Landelor/StockTracker` with `"private": true`).

- [ ] **Step 6: Re-verify after going private**

Confirm `UMBRELLA_REPO_TOKEN` (scoped only to `plugin-repo`, unrelated to
StockTracker's own visibility) still lets the workflow push — trigger one
more tiny tagged release post-privacy-flip and re-run Task 5 Step 3's checks,
since this is the one path where a mistake would silently break updates for
existing StockTracker users.

---

### Task 6: CopeSeetheMeld — new release workflow

**Files:**
- Create: `CopeSeetheMeld/.github/workflows/release.yml`

**Interfaces:**
- Consumes: Task 2's contract. Same shape as Task 4. Note: this repo is a
  fork of `xanunderscore/CopeSeetheMeld` — confirm the real `.csproj` path
  and current `AssemblyVersion`/tag convention from Landelor's fork's own
  history, not the upstream's, since the fork may have diverged.

- [ ] **Step 1: Write the workflow**
- [ ] **Step 2: Validate with a real tagged release**
- [ ] **Step 3: Verify** (same three checks)
- [ ] **Step 4: Commit and push**

---

### Task 7: Retire the old per-repo manifests

**Files:**
- Modify: `auto-market/pluginmaster.json`, `KaySquadron/pluginmaster.json`,
  `StockTracker/pluginmaster.json` (CopeSeetheMeld has none to retire, per
  the directory listing done during brainstorming)
- Modify: each of those repos' `README.md`

**Interfaces:**
- None — terminal task, nothing later depends on these files.

- [ ] **Step 1: Replace each old `pluginmaster.json`** with a single-object
  array whose `Description`/`Punchline` reads as a redirect notice (e.g.
  "This repo has moved to the unified plugin-repo — add
  `https://raw.githubusercontent.com/Landelor/plugin-repo/<branch>/pluginmaster.json`
  instead") and whose `IsHide: true`, so Dalamud shows it as unavailable
  rather than silently serving a frozen old version.
- [ ] **Step 2: Add a matching note to the top of each repo's README.md**
- [ ] **Step 3: Verify**

`curl -sL` each old raw `pluginmaster.json` URL shows the redirect notice,
not the old real entry.

- [ ] **Step 4: Commit and push each repo**

---

### Task 8: Final end-to-end verification

**Files:** none (verification only)

- [ ] **Step 1: Fetch the live combined manifest**

`curl -sL https://raw.githubusercontent.com/Landelor/plugin-repo/<branch>/pluginmaster.json | jq '.[] | {InternalName, AssemblyVersion, DownloadLinkInstall}'`
— confirm all four plugins present with the versions from each Task 3-6's
real tagged release, and every `DownloadLinkInstall` 200s via
`curl -sIL`.

- [ ] **Step 2: Confirm old manifests redirect** (re-run Task 7 Step 3's check
  as a final sanity pass)

- [ ] **Step 3: Report to the user** the single URL to add in-game
  (`https://raw.githubusercontent.com/Landelor/plugin-repo/<branch>/pluginmaster.json`)
  and that the three old custom-repo URLs should be removed from their own
  installer config.
