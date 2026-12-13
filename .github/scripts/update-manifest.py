#!/usr/bin/env python3
"""Update one plugin's entry in plugin-repo/pluginmaster.json in place.

Run from inside a checkout of Landelor/plugin-repo (cwd = repo root), after
the calling workflow has already uploaded that plugin's release asset to
plugin-repo under tag "<PLUGIN_INTERNAL_NAME>-<PLUGIN_VERSION>".

Env vars:
  PLUGIN_INTERNAL_NAME  - must match an existing entry's InternalName exactly
  PLUGIN_VERSION        - new AssemblyVersion string, e.g. "0.9.1.0"
  PLUGIN_REPO_URL       - optional; if set, overwrites RepoUrl
  PLUGIN_ICON_PATH      - optional; local path to an icon to copy into
                          images/<InternalName>/icon.png (first-run / icon
                          changes only)

Exits 1 (no manifest change) if no entry's InternalName matches - this must
fail loudly rather than silently appending a new entry or doing nothing.
"""
import json
import os
import shutil
import sys
import time

MANIFEST_PATH = "pluginmaster.json"


def main() -> int:
    internal_name = os.environ["PLUGIN_INTERNAL_NAME"]
    version = os.environ["PLUGIN_VERSION"]
    repo_url = os.environ.get("PLUGIN_REPO_URL")
    icon_path = os.environ.get("PLUGIN_ICON_PATH")

    with open(MANIFEST_PATH, "r", encoding="utf-8") as f:
        entries = json.load(f)

    match = None
    for entry in entries:
        if entry.get("InternalName") == internal_name:
            match = entry
            break

    if match is None:
        print(
            f"ERROR: no pluginmaster.json entry with InternalName={internal_name!r}; "
            "refusing to silently append or no-op.",
            file=sys.stderr,
        )
        return 1

    zip_url = (
        f"https://github.com/Landelor/plugin-repo/releases/download/"
        f"{internal_name}-{version}/latest.zip"
    )
    match["AssemblyVersion"] = version
    match["LastUpdate"] = str(int(time.time()))
    match["DownloadLinkInstall"] = zip_url
    match["DownloadLinkUpdate"] = zip_url
    if "DownloadLinkTesting" in match:
        match["DownloadLinkTesting"] = zip_url
    if repo_url:
        match["RepoUrl"] = repo_url

    if icon_path:
        dest_dir = os.path.join("images", internal_name)
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, "icon.png")
        shutil.copyfile(icon_path, dest)
        match["IconUrl"] = (
            f"https://raw.githubusercontent.com/Landelor/plugin-repo/main/"
            f"images/{internal_name}/icon.png"
        )
        if "ImageUrls" in match:
            match["ImageUrls"] = [match["IconUrl"]]

    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2)
        f.write("\n")

    print(f"Updated {internal_name} to {version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
