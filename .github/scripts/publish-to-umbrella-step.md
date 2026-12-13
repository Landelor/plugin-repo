# Shared "publish to plugin-repo" workflow steps

Paste these steps at the end of a plugin's own release workflow, after that
plugin's own zip has been built, with env vars set per-plugin:
`PLUGIN_INTERNAL_NAME`, `PLUGIN_VERSION`, optionally `PLUGIN_REPO_URL` /
`PLUGIN_ICON_PATH`, and `PLUGIN_ZIP_PATH` (local path to the already-built
`latest.zip`).

Requires `secrets.UMBRELLA_REPO_TOKEN` (contents:write on
`Landelor/plugin-repo` only) to already be set in the calling repo.

```yaml
      - name: Checkout plugin-repo
        uses: actions/checkout@v4
        with:
          repository: Landelor/plugin-repo
          token: ${{ secrets.UMBRELLA_REPO_TOKEN }}
          path: plugin-repo

      - name: Upload release asset to plugin-repo
        uses: softprops/action-gh-release@v2
        with:
          repository: Landelor/plugin-repo
          token: ${{ secrets.UMBRELLA_REPO_TOKEN }}
          tag_name: ${{ env.PLUGIN_INTERNAL_NAME }}-${{ env.PLUGIN_VERSION }}
          files: ${{ env.PLUGIN_ZIP_PATH }}
          generate_release_notes: false

      - name: Update plugin-repo manifest (pull-rebase-retry)
        working-directory: plugin-repo
        env:
          PLUGIN_INTERNAL_NAME: ${{ env.PLUGIN_INTERNAL_NAME }}
          PLUGIN_VERSION: ${{ env.PLUGIN_VERSION }}
          PLUGIN_REPO_URL: ${{ env.PLUGIN_REPO_URL }}
          PLUGIN_ICON_PATH: ${{ env.PLUGIN_ICON_PATH }}
        run: |
          git config user.email "landelor-bot@users.noreply.github.com"
          git config user.name "Landelor"
          for i in 1 2 3 4 5; do
            git pull --rebase origin main
            python .github/scripts/update-manifest.py
            git add pluginmaster.json images/ 2>/dev/null || true
            git commit -m "Update ${PLUGIN_INTERNAL_NAME} to ${PLUGIN_VERSION}" --allow-empty
            if git push origin main; then
              echo "manifest push succeeded on attempt $i"
              exit 0
            fi
            if [ "$i" -eq 5 ]; then
              echo "manifest push failed after 5 retries"
              exit 1
            fi
            sleep $(( (RANDOM % 5) + 1 ))
          done
```
