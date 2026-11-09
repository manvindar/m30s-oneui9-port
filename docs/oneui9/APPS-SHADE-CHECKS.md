# One UI 9 apps and shade checks

Desk review, 2026-11-09. Pam remains the sole device operator. No device calls,
parent edits, downloads, account/media reads, data clearing or policy changes
were made for this review.

## Restore the four missing apps

Use these official Samsung package IDs in Galaxy Store, in this order. Confirm
that the detail page names the expected app and Samsung as publisher before
installing; stop on an unavailable/incompatible listing instead of sideloading a
donor build or changing installation checks.

| Order | App | Package ID / Galaxy Store detail link |
| --- | --- | --- |
| 1 | Samsung Calculator | `com.sec.android.app.popupcalculator` — <https://galaxystore.samsung.com/detail/com.sec.android.app.popupcalculator> |
| 2 | Samsung Calendar | `com.samsung.android.calendar` — <https://galaxystore.samsung.com/detail/com.samsung.android.calendar> |
| 3 | Samsung Internet Browser | `com.sec.android.app.sbrowser` — <https://galaxystore.samsung.com/detail/com.sec.android.app.sbrowser> |
| 4 | Samsung Notes | `com.samsung.android.app.notes` — <https://galaxystore.samsung.com/detail/com.samsung.android.app.notes> |

These are the Samsung application IDs; live Galaxy Store availability/version
could not be checked from this worker because network access failed. The four
apps are absent according to the dispatch. The saved `app-audit/installed.txt`
and `launcher-activities.txt` predate the later Store installs; they cannot prove
current absence. Clock `com.sec.android.app.clockpackage` and Messages are
already installed according to Pam: keep their versions and data.

Exact parent UI check: open each link in Galaxy Store, or use its detail intent
`samsungapps://ProductDetail/<package ID>`. Install one app at a time. Verify its
icon in Apps, then open only its initial screen: Calculator calculation,
Calendar empty/default view, Internet start page, Notes landing page. Do not open
existing events, notes, browser history, messages, accounts or Gallery content.
Record unavailable/incompatible listings separately from launch failures.

Local APK badging confirms staged Weather is `com.sec.android.daemonapp`,
version `1.7.30.66`, with launcher
`com.samsung.android.weather.app.AppLauncherActivity`; Galaxy Store is
`com.sec.android.app.samsungapps`, version `4.6.10.8`. Weather is restored in the
pending image, not verified on the phone by this worker. The donor inventory has
`SamsungCalendarProvider.apk`, which is a provider rather than the Calendar app.
The old stage receipt contains ClockPack; it does not establish that the actual
Clock app was in the donor. Do not reinstall those donor packages as substitutes.

## Minimal home arrangement, preserving the current layout

The trial screenshots show an existing large Clock widget, Store/Gallery/Play
Store icons and Phone plus Apps in the dock. Keep the widget, pages, grid size,
wallpaper, dock and current shortcuts. Add restored app shortcuts only to free
cells; if needed use one additional page: Messages, Internet, Calendar, Calculator
on the first free row, Notes/Clock/Weather/My Files below. Keep Camera available
in Apps until its separate preview checks pass. This is a placement suggestion,
not a launcher database replacement.

Parent UI checks: long-press an empty cell and inspect Widgets after the image
restart. Confirm existing Clock/weather widgets survive. Add a Weather widget
only if wanted and space exists; leave location/account prompts for the owner.
Confirm the Home button returns to One UI Home and all new icons remain after a
normal restart. Never clear One UI Home, reset its layout, remove existing widgets
or import another launcher database to obtain a stock-looking screen.

## “No controls” is a quick-panel grid empty state

The screenshot alone does not establish the cause. It is **not sufficient to
classify this as a SmartThings/device-controls page or a successful shade fix**.

Evidence under `fw-oneui9/work/systemui-nullguard-20261109/`:

- `shade/quick-settings-before.png` shows the populated full Samsung quick panel.
  `opaque-quick-settings-trial.png` shows the same edit/power/settings header but
  “No controls”. `opaque-notifications-trial.png` and `opaque-physical-pull.png`
  show six working compact tiles and brightness over a dimmed home background.
  The background remains visible; this is not a demonstrated fully opaque panel.
- Android SDK `aapt2 dump resources SystemUI.orig.apk` maps “No controls” to
  `string/qs_no_controls`, resource `0x7e13119f`.
- SDK `dexdump -d` of `classes3.dex` places that resource in
  `QuickSettingTileGridKt.QuickSettingTileGrid-RLNbq1o`, code item `0x3bd998`,
  instruction `0x0909` (file offset `0x3bebba`). At instructions `0x0450–0x049c`,
  the grid computes an empty flag when its panel-item list is empty, or its only
  item is a tile box whose tile-spec list is empty. Rendering also checks other
  UI-state booleans at `0x086c–0x088e`; the string is drawn in a centered box.
  This is Samsung's Compose quick-panel grid, not a missing controls-provider
  diagnosis inferred from wording.
- `opaque-systemui-state.txt:884–932` has 18 registered tile instances and no Knox
  blocked tiles. At line 977, `mQsExpanded=false`, `mQsFullyExpanded=false`,
  `mPanelExpanded=true`; `qsExpandedFraction=0.0` is at line 5427. The hierarchy
  contains `sec_quick_panel_compose_root`, while legacy `SecQSPanel` is invisible
  and zero height. These legacy fields alone cannot identify the Compose scene,
  and the dump is not proven simultaneous with the “No controls” screenshot.
- Comparing the face-nullguard and opacity APKs confirms identical ZIP member
  names and payloads except `classes4.dex` (56 differing bytes, including its
  checksum/hash). `classes3.dex` grid code and resources are identical. APK SHA-256:
  face `2eb066de109acdf53c0d542a571abddadb274bd86392ae497b1d6e493f857021`;
  trial `05845fb982248cb1889a8921d936bc690e94d8f305025284acfc5cd092c060da`.
  Parent patch/receipt identify the sole accessor change as
  `SettingsHelper.isReduceTransparencyEnabled()Z` returning true. The existing
  face guard is retained. This excludes a direct grid-code/resource edit, but
  does not exclude an indirect runtime effect of the accessor or process restart.
- `classes2.dex.background.txt:712–750` shows the stock max-alpha flow chooses
  `0.95` with blur reduction, versus `0.3` without it and without a custom color.
  A maximum alpha is not proof of the final displayed alpha or grid contents.

## Exact parent shade checks before another code change

1. From unlocked Home, collapse the shade completely. Pull from the top-left,
   then collapse and pull from the top-right. Repeat a second downward pull on
   the first panel if it remains compact. Record which gesture yields compact
   notifications, populated full quick settings or “No controls”. Do not infer
   the selected Samsung scene from a screenshot filename or expand command.
2. Repeat `cmd statusbar expand-notifications` and `cmd statusbar expand-settings`
   separately with a collapse between them. For each state, immediately capture
   the screen and `dumpsys activity service com.android.systemui/.SystemUIService`.
   Compare Compose root/scene and grid content as well as legacy expansion fields;
   the saved dump cannot settle the full-panel state by itself.
3. On the empty panel, tap its pencil. Inspect the current layout and available
   controls, then cancel without saving. If an existing populated page is selected
   by a swipe or panel choice, record it. If the current grid is empty but Wi-Fi,
   Bluetooth etc. are available in the editor, that identifies layout/initialization
   as the next boundary to inspect. Do not reset panels or write tile-spec settings.
4. Use the same gestures, user and existing layout with the original face-nullguard
   APK and the trial, each after a fresh SystemUI start using Pam's established
   restore procedure. Preserve original floating-feature flags/settings. If only
   the trial loses the populated grid, treat it as a regression and hold promotion;
   if both fail, investigate the grid's saved layout/repository loading instead.
5. Acceptance needs populated full tiles, legible compact notifications and full
   panel backgrounds, responsive navigation/settings, preserved widgets, and at
   least five minutes of stable SystemUI/system_server after the final image restart.
   Current evidence establishes dimming and compact controls, not that full pass.

REA resource decoding was denied by this worker's tool approval policy; SDK
resource/disassembly tools and the supplied captures provided the offline evidence.
No company Knowledge Graph passage matched this task. Root cause remains open
until the matched panel/layout checks above; no blind patch is proposed.
