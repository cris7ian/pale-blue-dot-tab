# Production

## Hosting

[home.salsaparapizza.com](https://home.salsaparapizza.com/) is served by Caddy. The deployment directory is configured in the [workflow](../.github/workflows/ci.yml).

**The production `public/` directory is live.** Do not build previews into it or run the legacy `build.py` in the production checkout. The current `experiments/build_globe.py` writes to `extension/` and `experiments/preview-local/` instead.

## Website deployment

Pushes to `main` trigger [CI and deploy](../.github/workflows/ci.yml). Pull requests run checks but do not deploy. After the checks pass, a self-hosted runner publishes `experiments/preview-local/globe.html` as `index.html` and `experiments/store/privacy.html` as `privacy.html`. The workflow skips publication if a newer `main` commit exists.

To redeploy the current `main`, use **CI and deploy → Run workflow** in GitHub Actions, or run:

```sh
gh workflow run ci.yml --ref main
```

After the workflow succeeds, check the deployed commit over public HTTPS:

```sh
curl -fsS https://home.salsaparapizza.com/deployment.json
```

Compare its `commit` with the intended `main` commit. The website workflow does not publish Chrome extension releases.

## Release checklist

1. Set the version in `experiments/manifest.json` and every Safari `MARKETING_VERSION` setting.
2. Build with `python3 experiments/build_globe.py`. Verify the website, Chrome new-tab override, and target-specific packages.
3. Commit the generated `extension/` files with their sources. Tag the verified commit `vX.Y.Z`.
4. Attach the manual Chrome ZIP and the individual store packages to the GitHub release. Label each artifact by destination.
5. Submit each package separately. Record each store’s status and do not link to a pending listing as an install link.

| Destination | Artifact | Expected layout |
| --- | --- | --- |
| Chrome manual install | `pale-blue-dot-tab-vX.Y.Z.zip` | `extension/manifest.json` |
| Chrome Web Store | `pale-blue-dot-tab-web-store-X.Y.Z.zip` | Root `manifest.json`; no `host_permissions` |
| Firefox Add-ons | `pale-blue-dot-tab-firefox-X.Y.Z.zip` | Root `manifest.json`; Gecko ID and data consent |
| Mac App Store | Signed `Pale Blue Dot.pkg` or Xcode Organizer upload | Native app with embedded Safari extension |

Build the manual Chrome ZIP with `git archive --format=zip -o pale-blue-dot-tab-vX.Y.Z.zip vX.Y.Z extension`.

## Chrome extension releases

The published listing is [Add to Chrome](https://chromewebstore.google.com/detail/home-new-tab/pgeahicgbpcfobknhbgjhlldjpapbgol). The website links to this listing and to the repository in the desktop masthead and mobile footer. Safari on Mac shows only the repository link. The README includes Safari homepage setup and manual Chrome installation.

The manual-install ZIP contains an `extension/` folder. The Chrome Web Store ZIP has `manifest.json` at its root. A GitHub release does not upload or submit a Store update.

To prepare a Store package and screenshots from a committed release:

```sh
uv run --with playwright --with pillow python experiments/store/prepare.py \
  --ref v1.3.0 --out experiments/artifacts/store-v1.3.0 \
  --chromium /path/to/chromium
```

Upload the Store ZIP to the existing listing in the Developer Dashboard and submit it for review separately. Do not create a new listing for a name change.

## Firefox extension releases

Build from the release checkout and test with desktop Firefox:

```sh
python3 experiments/build_globe.py
python3 experiments/store/firefox.py --out experiments/artifacts/firefox
uv run --with selenium python experiments/store/verify_firefox.py \
  experiments/artifacts/firefox/pale-blue-dot-tab-firefox-1.3.0.zip
```

The Firefox package requires Firefox 142 or later. It retains a stable Gecko ID and uses Firefox’s built-in consent for device location and city search. It does not request host permissions. The package targets desktop Firefox; do not mark it compatible with Android.

1. Sign in to the [Add-ons Developer Hub](https://addons.mozilla.org/en-US/developers/). Complete account two-step authentication yourself when prompted.
2. For the first release, select **Submit a New Add-on → On this site**. For updates, upload a version to the existing listing.
3. Upload the Firefox ZIP. If Mozilla requests source, upload `git archive --format=zip -o source.zip v1.3.0` and give the two build commands above. No bundler or network downloads are needed to build the ZIP.
4. Use the live privacy policy. Explain optional permissions, third-party API requests, and how reviewers can test the new-tab override.
5. Verify validation and submission status in the Developer Hub. Verify the public listing and signed install after approval.

## Safari extension releases

The Mac App Store listing is **Pale Blue Dot Tab**. The installed macOS app is named **Pale Blue Dot**. Each Xcode build runs `safari/stage-extension.py`, which copies `extension/` into the app and changes only that copy:

- The manifest gets icons, requires Safari 16.5 (`strict_min_version`) for the dashboard's CSS nesting, and drops Chrome's `geolocation` permission and host permissions. Safari asks for location itself when **Use my location** reads it.
- Safari has no geolocation extension permission, so after that opt-in, a new tab refreshes the saved location only when Safari reports the page's location permission as `granted`. A permission Safari reports as `prompt`, such as a temporary grant in a fresh tab, keeps the saved location and shows no prompt.
- Until a place is chosen, the weather starts at the main city of the device's time zone, from `safari/zone-cities.json`. It reads only the time zone, not the device location.

Keep `MARKETING_VERSION` in the Xcode project equal to the manifest `version`; the unit tests check this. To refresh the generated files, run `python3 safari/generate-zone-cities.py` for the time zones and `uv run safari/generate-icons.py --chromium /path/to/chromium` for the icons.

Use the existing [macOS App Store Connect record](https://appstoreconnect.apple.com/apps/6840578454/distribution/macos/version/inflight).

1. Build the shared extension. Set the authorized Apple team and retain the existing app and extension bundle identifiers.
2. Archive for generic macOS in Xcode. Validate and upload via Organizer or use `xcodebuild -exportArchive` with the `app-store-connect` method and `upload` destination.
3. Attach the processed build to the matching version. Update screenshots, release notes, and reviewer instructions as needed.
4. Verify the live privacy policy, privacy labels, encryption declaration, and regional requirements. Do not publish private review contact details in public listing text.
5. Select **Add for Review**, then **Submit for Review** from **App Review**. Confirm **Waiting for Review**. Uploading the build alone does not submit it.

Use a separately signed and notarized Developer ID build for distribution outside the Mac App Store. Do not treat the Mac App Store `.pkg` as a manual installer.

An App Store release does not update the Chrome Web Store listing, and a Chrome release does not update the Safari app.
