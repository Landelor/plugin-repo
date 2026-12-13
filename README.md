# plugin-repo

Unified Dalamud custom-plugin-repository for Landelor's plugins:

- **AutoMarket** — plan a shopping list, travel efficiently, and buy live market listings.
- **KaySquadron** — Grand Company Squadron optimizer.
- **StockTracker** — tracks retainer sell-list stock vs. crafted item targets.
- **CopeSeetheMeld** (fork of xanunderscore/CopeSeetheMeld, AGPL-3.0) — auto-melds your gear.

## For users

Add this as a custom plugin repository in Dalamud's plugin installer settings:

```
https://raw.githubusercontent.com/Landelor/plugin-repo/main/pluginmaster.json
```

All four plugins above will then show up in the installer and update automatically.

## For maintainers

**This repo is machine-maintained.** `pluginmaster.json` and the release assets
under `images/` are written by each plugin's own GitHub Actions release
workflow (triggered by pushing a version tag in that plugin's own repo) — do
not hand-edit `pluginmaster.json` directly; a hand edit will be overwritten
or will conflict with the next automated release.

Each plugin's source lives in its own repo:
- https://github.com/Landelor/auto-market
- https://github.com/Landelor/KaySquadron
- https://github.com/Landelor/StockTracker (private)
- https://github.com/Landelor/CopeSeetheMeld

See `docs/superpowers/specs/2026-12-13-plugin-repo-design.md` and
`docs/superpowers/plans/2026-12-13-plugin-repo-plan.md` for the design and
build plan behind this repo's automation.
# conflict test 13 Dec 2026 11:08:22
