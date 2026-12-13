# Design: Unified Dalamud Plugin Repository ("plugin-repo")

## Intent / Why

Landelor (GitHub `Landelor`, alias "Aki") currently maintains four FFXIV Dalamud
plugins, each with its own GitHub repo and its own `pluginmaster.json`:

- `auto-market` (AutoMarket) — fork of `k1miyama/auto-market`, public
- `KaySquadron` — fork of `KayrozDbs/KaySquadron`, public
- `StockTracker` — wholly original work, currently public
- `CopeSeetheMeld` — fork of `xanunderscore/CopeSeetheMeld`, public, AGPL-3.0

Players currently have to add three/four separate "Custom Plugin Repository"
URLs in the Dalamud plugin installer to get all of these plugins. The owner
wants a single URL instead, backed by one umbrella repo (`plugin-repo`) whose
`pluginmaster.json` lists all four plugins.

StockTracker is wholly authored by the owner, so they've chosen to make that
one source repo private going forward (their call as sole copyright holder).
The other three stay public — this project only consolidates *where users
download from*, it doesn't change those three repos' visibility.

## Goals

- One Dalamud custom-repo URL (pointing at `plugin-repo`'s `pluginmaster.json`)
  lists and serves all four plugins: AutoMarket, KaySquadron, StockTracker,
  CopeSeetheMeld.
- `plugin-repo` is public (required — Dalamud fetches the manifest, zip, and
  icon with no authentication).
- Each plugin's release zip and icon are hosted from `plugin-repo`, not from
  the plugin's own repo (needed anyway once StockTracker's repo goes private,
  and done uniformly for the other three for consistency).
- Releasing a new version requires **no manual step beyond tagging the
  plugin's own repo** — a GitHub Actions workflow in each of the four plugin
  repos builds, zips, and pushes the asset + updated manifest entry to
  `plugin-repo` automatically. (KaySquadron already has a working
  tag-triggered release workflow — 42 real runs confirmed via the Actions API
  — so that pattern is the template; AutoMarket, StockTracker, and
  CopeSeetheMeld need one built from scratch.)
- StockTracker's source repo (`Landelor/StockTracker`) becomes private.
- `plugin-repo`'s `pluginmaster.json` always matches each plugin's
  latest tagged release — verified after the first real run of each
  workflow, not assumed from the YAML alone.

## Non-goals

- Not migrating issue trackers, wikis, or PRs anywhere.
- Not changing any plugin's actual functionality/code.
- Not making AutoMarket, KaySquadron, or CopeSeetheMeld private.
- Not relicensing CopeSeetheMeld (can't — it's a derivative of an AGPL-3.0
  upstream, must stay AGPL-3.0, and its source stays public).
- Not building a cross-repo polling/sync service — the chosen approach is
  push-based (each plugin's own release triggers the copy), not a scheduler
  reading all four repos.

## Anti-goals (would make this a failure even if "technically" working)

- A manifest in `plugin-repo` that silently goes stale after a release
  (old `AssemblyVersion`/dead download link) — every release must be
  verified end-to-end (asset fetchable, manifest version matches) before
  being considered shipped, same bar as the existing single-plugin release
  process.
- Breaking in-game auto-update for existing users mid-migration — the old
  per-repo `pluginmaster.json` URLs will stop being the "current" source of
  truth; players need to be told to switch to the new single URL (covered
  under "what's left to the builder" below as a comms/README item, not a
  technical one).
- A cross-repo credential (PAT) that's broader-scoped than it needs to be,
  or that silently stops working (expires) without anyone noticing until a
  release fails to show up.

## Constraints

- Dalamud's installer fetches the manifest JSON, the release `.zip`, and the
  icon PNG anonymously — all three must stay reachable with no auth, which
  means `plugin-repo` itself must be public even though StockTracker's
  source becomes private.
- GitHub Actions' default `GITHUB_TOKEN` is scoped only to the repo the
  workflow runs in — pushing a release/commit to a *different* repo
  (`plugin-repo`) requires an explicit credential with write access there.
- This machine has no working `gh` CLI session and no headless git credential
  helper (per prior verification) — day-to-day release work has been done via
  direct GitHub REST API calls with a token pulled from the git credential
  cache. That's irrelevant to the CI design itself (CI uses its own PAT
  secret) but matters if any step needs to be done by hand/verified from
  this machine.

## Approaches considered

1. **Manual sync** — new umbrella repo, combined manifest hand-updated by
   the agent each time a plugin ships. Rejected: adds a step that's easy to
   forget/go stale, no better than today's process.
2. **Scheduled poller in the umbrella repo** reading each plugin repo's
   latest release via the GitHub API. Rejected: once StockTracker is private,
   the poller needs its own auth into a private repo anyway, so it has no
   simplicity advantage over a push from the source side — and it's an extra
   moving part (a 5th workflow, in a 5th place) for no benefit.
3. **Push-based: each plugin's own tag-triggered release workflow uploads
   its asset + updates the umbrella manifest directly.** Chosen. KaySquadron
   already proves this pattern works (confirmed 42 successful runs). Extending
   it to the other three, re-pointed at `plugin-repo`, needs one PAT secret
   duplicated across the four repos and no new always-on infrastructure.

## Decisions made (owner's calls)

- Umbrella repo name: `plugin-repo` (`Landelor/plugin-repo`), public.
- Only StockTracker's source repo goes private; AutoMarket, KaySquadron,
  CopeSeetheMeld stay public.
- CopeSeetheMeld is included and automated identically to the owner's own
  plugins, despite being a third-party fork (license checked: AGPL-3.0,
  matches the owner's other plugins; actively maintained, not a stale clone).
- **AGPL source-availability (resolved):** `plugin-repo` distributes
  compiled zips, so each manifest entry's `RepoUrl` must keep pointing at
  that plugin's real, reachable source repo — this is already required by
  the Dalamud manifest format and satisfies AGPL's distribution-source
  obligation for AutoMarket, KaySquadron, and CopeSeetheMeld, since all
  three stay public. StockTracker is the one exception: once its repo is
  private, `plugin-repo` will be distributing a StockTracker binary with no
  public source behind it. That's accepted here as the owner's explicit
  call as StockTracker's sole copyright holder (they can choose not to
  publish source for their own original work going forward) — flagged so
  it's an informed decision, not an oversight.
- All four get the same push-based tag-triggered-release → copy-to-umbrella
  automation; none are left on a manual process.

## What's left to the builder

- Create `Landelor/plugin-repo` (public), with:
  - `pluginmaster.json` at repo root (array of the four plugin manifests),
    `DownloadLinkInstall`/`DownloadLinkUpdate`/`IconUrl` all pointing at
    assets hosted in `plugin-repo`'s own releases (one release per
    plugin+version, e.g. tag `AutoMarket-0.9.0.0`) — not at each plugin's
    own repo.
  - A one-time import of each plugin's current icon into `plugin-repo`
    (e.g. `images/<plugin>/icon.png`), since `IconUrl` can no longer point
    at `raw.githubusercontent.com/.../StockTracker/...` once that repo is
    private, and for consistency should also stop pointing at the other
    three plugins' own repos.
- Generate one PAT (classic or fine-grained) scoped to `contents: write` on
  `Landelor/plugin-repo` only — not org-wide, not access to the four source
  repos. Store it as a repo secret (e.g. `UMBRELLA_REPO_TOKEN`) in each of
  the four plugin repos.
- Build/adapt a release workflow for each plugin repo:
  - KaySquadron: adapt its existing `.github/workflows/release.yml` to also
    push the zip + manifest update to `plugin-repo` (keep or drop its own
    repo's release — owner's call, default to keep it there too since it's
    harmless and costs nothing).
  - AutoMarket, StockTracker, CopeSeetheMeld: build a release workflow from
    scratch, modeled on KaySquadron's (tag pattern trigger, dotnet build +
    Dalamud dev runtime, zip, then push to `plugin-repo` instead of/in
    addition to its own repo).
  - The "push to plugin-repo" step: use `softprops/action-gh-release`
    (or the GitHub API directly) to create the release asset in
    `plugin-repo` under a per-plugin-version tag, then update
    `plugin-repo/pluginmaster.json`'s one array entry for that plugin.
  - **Concurrency on the manifest write (resolved):** four independent
    workflows can race to update the same file. A naive
    checkout→patch→push has a lost-update window if two plugins release
    close together. Fix: the manifest-update step must `git pull --rebase`
    immediately before committing and retry the push (re-pull, re-apply
    the same single-entry patch, re-push) up to ~5 times on a non-fast-forward
    rejection, rather than pushing once and hoping. Since each workflow only
    ever touches its own plugin's array entry, a rebase-and-retry loop can't
    lose another plugin's concurrent update. No branch-protection bypass is
    needed for this — see next point.
  - **Branch protection on `plugin-repo`'s default branch (resolved):**
    leave it unprotected (no required reviews/status checks). This repo's
    entire job is to be machine-written by the four release workflows;
    protection rules would just break the push-based design the first time
    it's turned on. If branch protection is ever wanted later, it must
    explicitly allow the `UMBRELLA_REPO_TOKEN` identity to bypass it.
- Change `Landelor/StockTracker` visibility to private (GitHub repo settings
  or `gh api`/REST `PATCH /repos/Landelor/StockTracker` with `private: true`).
- Verify end-to-end after the first real tagged release of each plugin:
  - The new tag's workflow run succeeded (not just "exists").
  - `plugin-repo/pluginmaster.json`'s entry for that plugin has the new
    `AssemblyVersion` and a download link that 200s.
  - The icon URL 200s.
  - In-game: adding `https://raw.githubusercontent.com/Landelor/plugin-repo/<branch>/pluginmaster.json`
    as a custom repo shows all four plugins with the current versions.
- Decision made: the three now-redundant per-plugin `pluginmaster.json`
  files are removed/redirected, not kept in sync or left to go stale. Each
  plugin repo's `pluginmaster.json` is replaced with a short note (and the
  repo README updated) pointing users at the new single
  `plugin-repo` custom-repo URL, so anyone still on an old URL gets a clear
  signal to switch instead of silently freezing on an old version.
