# Karan Music

Personal Android music client with native Live Alerts (Dynamic Island / Origin Island / Now Bar), custom **K** branding, opt-in Telegram Daily Summary, and automated OTA releases.

## Automated Sync & Release Pipeline
The GitHub Actions workflow [`.github/workflows/sync-release.yml`](.github/workflows/sync-release.yml) runs automatically every 6 hours (and supports manual triggers):
1. Checks upstream BitChord releases (`TeamBitChord/BitChord` / `kushagrasinghx/BitChord`).
2. When a new release tag is published, clones it and applies all Karan Music patches via [`scripts/apply_karan_patches.py`](scripts/apply_karan_patches.py):
   - `livealert` product flavor (`applicationId = "com.apple.android.music"`)
   - Exclusive OTA updates via `300karan-spec/KaranMusic` (`KaranMusic-` APK prefix)
   - Custom **Karan Music** branding, **K** launcher/status-bar/in-app logos, and About colophon
   - Opt-in Telegram Daily Summary (`Settings -> Telegram daily summary`)
3. Signs the R8 release APKs using the repository's encrypted keystore secrets, verifies package ID / signature / compiled DEX OTA URLs via [`scripts/verify_apk.py`](scripts/verify_apk.py), and publishes the release here so installed apps receive the in-app OTA update prompt automatically.
