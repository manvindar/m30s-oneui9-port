# Stock Samsung Home: donor audit and reversible setup

Desk audit, 2026-11-09. **Minimum further donor restoration: zero APKs.**
Keep One UI Home and the restored Samsung Weather. Install the missing Internet,
Notes and Google app through their official stores, then place their shortcuts
and widgets through Home's interface. This adds no files to the system image.
Pam remains the sole phone operator; this worker made no device calls.

## What the original donor establishes

[`audit-summary.json`](stock-home-evidence/audit-summary.json) records an actual
manifest-package scan of all **348 regular APK files** in the supplied donor
`fw-oneui9/work/img/system.img`. Internet (`com.sec.android.app.sbrowser`), Notes
(`com.samsung.android.app.notes`) and Google (`com.google.android.googlequicksearchbox`)
are absent. They cannot be recovered from this system image. This conclusion
does not cover other donor partitions, data preloads or current Store availability.
The installed Clock and Calendar apps also came from outside this donor system
APK set. `ClockPack_v80` is `com.samsung.android.app.clockpack`, a different
package from Clock `com.sec.android.app.clockpackage`; keep the installed Clock.

| Original APK | Version | Bytes / SHA-256 |
| --- | --- | --- |
| `/system/priv-app/TouchWizHome_2017/TouchWizHome_2017.apk` | One UI Home `18.0.07.61`, minimum SDK 35 | 62,531,534 / `a6e7ccf870d9dceadbd4ca56b23bd9571ab8c3ee438dd26c025d1b5266a3bade` |
| `/system/app/SamsungWeather/SamsungWeather.apk` | Weather `1.7.30.66`, minimum SDK 30 | 64,913,496 / `d3d6fbe840f96fe5a9bf5121d510eb07466e1fd8fdaff0b9265d3e9f75481be2` |

Android SDK `apksigner verify --print-certs` passes for both original APKs.
Both have Samsung certificate SHA-256
`34df0e7a9f1cf1892e45c056b4973cd81ccf148a4050d11aea4ac5a65f900a42`.
The legacy preload filename therefore does not indicate an old TouchWiz launcher.
Do not downgrade or replace the current updated Home package to obtain a layout.

Home declares `androidx.window.extensions` and `androidx.window.sidecar` as
optional libraries. Weather declares those and `org.apache.http.legacy` as
optional. No mandatory `uses-library` declaration appears in these two manifests;
this does not establish complete dynamic dependency coverage. Both original APKs
have root ownership `0:0`, mode `0644`, SELinux label
`u:object_r:system_file:s0`. Preserve the original Home privilege/default-permission
XMLs, recorded with hashes and metadata in the evidence folder. In particular,
Home already requests and is allowlisted for `android.permission.BIND_APPWIDGET`.
No permission grants, manifest edits, re-signing or installation-policy changes
are needed for this recommendation.

## Stock resources already present

The SDK resource table resolves renamed archive members; the checked dumps are
in [`stock-home-evidence`](stock-home-evidence/audit-summary.json):

| Resource / APK member | Observed contents |
| --- | --- |
| `xml/default_front_workspace` / `res/BLc.xml` | Weather `WeatherAppWidget2x1`, 4×1 at `(0,2)`; Google `SearchWidgetProvider`, 4×1 at `(0,3)`; Store/Gallery/Play Store below |
| `xml/default_workspace_homeonly` / `res/iBA.xml` | Weather 3×3 and Google Search 5×1; Phone, Messages, Internet, Play Store, Camera dock entries |
| `xml/default_workspace` / `res/rCS.xml` | `nowbrief` element, Google Search, Store/Gallery/Play Store, Chrome/Notes app pair, Google/Microsoft folders |
| `xml/default_land_workspace` / `res/zuo.xml` | Weather, Google Search and app shortcuts in a landscape template |
| `xml/default_application_order` / `res/RNw.xml` | Original app-drawer ordering and folders |

These are several static seed templates. They do **not** prove which template,
regional override or runtime grid this M30s currently selects. Copying the seed
into an existing launcher database would overwrite choices. Restoring apps alone
also does not prove that missing seeded shortcuts will be added automatically.
Use ordinary Home placement below; leave the current grid and Home/Apps mode alone.

The parent's saved `experience-video-20261109/widget-providers.txt` already has
21 Clock, **18 Weather**, 14 Calendar and 3 Calculator provider entries. The exact
stock Weather component is registered:
`com.sec.android.daemonapp/com.sec.android.daemonapp.appwidget.WeatherAppWidget2x1`,
with `zombie=false` and no locked/quiet/suspended mask. Clock already includes
analog/digital widgets. Google Search has no provider entry in this saved dump.
Registration is historical evidence, not a new widget-rendering acceptance pass.

Home's resource strings also include **Show search on Home screen**, Finder,
Search and None. They establish a packaged setting, not that every option is
available on this phone. Finder can be checked as an existing Samsung option;
it does not supply the absent Google Search widget.

## Space and official app installation

The parent build receipt for image `fb6227c4...` records **116,277,248 free bytes
(110.9 MiB)**. That is a saved build measurement, not current phone free space.
Keep the existing Weather rather than adding a second widget APK. ClockPack,
GalleryWidget, Microsoft preloads and the `nowbrief` ecosystem are unnecessary
for this minimum setup. No new debloat change or larger system image is proposed.
Store installs consume `/data`, whose free space must be checked by Pam first.

| Order | App / publisher check | Official listing |
| --- | --- | --- |
| 1 | Samsung Internet / Samsung | <https://galaxystore.samsung.com/detail/com.sec.android.app.sbrowser> or <https://play.google.com/store/apps/details?id=com.sec.android.app.sbrowser> |
| 2 | Samsung Notes / Samsung | <https://galaxystore.samsung.com/detail/com.samsung.android.app.notes> |
| 3 | Google / Google | <https://play.google.com/store/apps/details?id=com.google.android.googlequicksearchbox> |

Pam should inspect each listing's package, publisher, compatibility and size,
then install one at a time. Current versions, split APKs, signing certificates
and dependencies are unknown until the official Store supplies them; allow the
normal installer to enforce those checks. Stop on an unavailable/incompatible
listing instead of guessing a donor path or taking an unofficial APK. Do not
reinstall Clock, Calendar, Calculator, Messages, My Files or Store when present.

## Parent setup and undo packet

1. Capture the current Home page, page order, dock and Home settings before any
   placement. Keep the analog clock, Store/Gallery/Play Store, Phone/Messages/Apps
   and the existing wallpaper. The saved `ui-home-after.png` shows these items.
   Inspect free cells through the UI; use one new adjacent page if necessary.
2. Add one **Weather** widget from Home → long-press empty space → Widgets.
   Choose the smallest useful stock preview that fits the unchanged grid, using
   the registered Weather component above. Place it at the top of the free/new
   page. Leave location/account choices to the owner. If it fails, remove only
   this newly added widget and keep the original page intact.
3. After the official Google app installs, check Widgets for **Google → Search**
   and place the bar below Weather. Its current class may differ from the seeded
   `SearchWidgetProvider`; use the actual picker. Missing or blank rendering is
   a pending failure, not permission to force-bind a widget. Undo with Remove on
   this new bar; do not uninstall an app the owner has started using.
4. Add Internet, Calendar, Calculator and Notes shortcuts below the bar, then
   Clock/My Files/Weather in remaining cells. Use each app's current Apps icon,
   not the old seeded activity class. Keep Camera placement dependent on Pam's
   separate camera acceptance. Add Internet to the dock only if an unused cell
   exists; preserve every existing dock item and the Apps button.
5. Record each new item's page and cell. Undo by removing only the added
   shortcuts/widgets through Home; remove a new page only after it is empty.
   Do not change the default page, grid or Home/Apps mode, replace a database,
   clear launcher storage, trigger reset/demo/migration broadcasts or import a
   factory layout. This layout is a reversible Samsung arrangement, not a claim
   to reproduce the selected factory seed exactly.
6. Return Home from Settings and each new app's initial screen. Do not open
   existing messages, notes, events, history, accounts or media. Check widget
   rendering and absence of new Home/Weather/package crashes. After a normal
   parent-controlled restart, verify the same items and providers survive.
   Record successes individually with package version and before/after/restart
   evidence; runtime successes belong in Pam's subsequent commits.

Metadata-only examples below are **for Pam to run**, not executed by this worker:

```sh
PHONE_SERIAL=RZ8M9187SXD
adb -s "$PHONE_SERIAL" shell df -k /data
adb -s "$PHONE_SERIAL" shell pm path com.sec.android.app.sbrowser
adb -s "$PHONE_SERIAL" shell pm path com.samsung.android.app.notes
adb -s "$PHONE_SERIAL" shell pm path com.google.android.googlequicksearchbox
adb -s "$PHONE_SERIAL" shell cmd package resolve-activity --brief --user 0 -a android.intent.action.MAIN -c android.intent.category.HOME
adb -s "$PHONE_SERIAL" shell dumpsys appwidget
```

## Host reproduction and limits

[`audit_stock_home.py`](../../tools/oneui/audit_stock_home.py) reads the donor and
writes evidence to a new host directory. It never calls a device or installs
anything. The full run identified all 348 packages, verified both original APK
signatures, decoded all five selected workspace/order resources and recorded
original file metadata plus hashes of saved parent receipts/provider evidence.
The compact committed summary includes a hash of the complete package inventory.

```sh
JAVA_HOME=/opt/homebrew/opt/openjdk@17 python3 tools/oneui/audit_stock_home.py \
  --donor fw-oneui9/work/img/system.img \
  --aapt2 /Users/manvindar.singh/Library/Android/sdk/build-tools/36.1.0/aapt2 \
  --apksigner /Users/manvindar.singh/Library/Android/sdk/build-tools/36.1.0/apksigner \
  --out /private/tmp/stock-home-audit-NEW \
  --providers fw-oneui9/work/experience-video-20261109/widget-providers.txt \
  --receipt fw-oneui9/work/experience-video-20261109/receipt.json
```

REA's APK inspection was rejected by the client with “MCP tool call requires
approval, but approval policy is never”, before REA executed. Findings here are
ordinary SDK/EROFS evidence; no REA Evidence ID or decompilation result is claimed.
Live Store availability, current installed signing/dependency checks, widget
rendering, exact layout selection and restart persistence remain unverified.
