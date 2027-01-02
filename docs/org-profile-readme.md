# Organization Profile README (Single Source of Truth Moved)

The PlainAnalog GitHub organization profile README is no longer mirrored manually in `plain-analog/plain-analog.github.io`.

- **Canonical location**: [`plain-analog/.github/profile/README.md`](https://github.com/plain-analog/.github/blob/main/profile/README.md)
- **Automated sync script**: [`scripts/sync_profile_readme.py`](https://github.com/plain-analog/.github/blob/main/scripts/sync_profile_readme.py)
- **Scheduled & manual workflow**: [`.github/workflows/sync-profile-readme.yml`](https://github.com/plain-analog/.github/blob/main/.github/workflows/sync-profile-readme.yml) (runs daily at `04:00 UTC` and on `workflow_dispatch`, zero secrets required)

## How It Stays in Sync

`sync_profile_readme.py` fetches [`manifest.json`](https://github.com/plain-analog/tools/blob/main/manifest.json) and [`compatible.json`](https://github.com/plain-analog/tools/blob/main/compatible.json) directly from [`plain-analog/tools`](https://github.com/plain-analog/tools) and regenerates all three catalog tables inside `profile/README.md`:

1. **Included Tools & Toolboxes**
2. **Open PDK Packs**
3. **Verified Compatible Ecosystem Tools**

To update wording, structure, or table formatting for the organization profile page, edit [`plain-analog/.github`](https://github.com/plain-analog/.github) directly instead of keeping a second copy here.
