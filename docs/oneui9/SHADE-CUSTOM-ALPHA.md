# Captured shade entry: stock accessibility and custom opacity

The single released v4c comparison restored the stock accessibility accessor,
but did not execute the capture helper. The captured view became GONE when
the donor's custom background alpha reached 1.0. This is separate from the
operator's mistaken panel-readiness observation. No new phone operation or
resource, theme, visibility, filter, exclusion, native or framework change is
part of this host trace.

## Exact donor path

The following methods in `capture-v4-verified-classes2/smali/` match the
original decoded donor byte-for-byte. Their file hashes and line references
are retained in private `capture-stock-v4c-custom-alpha-trace.json`.

| Method / resource | Behavior relevant to entry |
| --- | --- |
| `SecBlurCustomColorInteractor.<clinit>` | Sets `backgroundColorId=0x7e0607d2` and `bgOverlayColorId=0x7e060927`. |
| `0x7e0607d2`, `color/open_theme_qp_bg_color` | Exact candidate resource table contains default `#ff0f0f0f` (alpha 255). |
| `0x7e060927`, `color/sec_panel_background_color_tablet` | Exact table contains default `#66252525` (alpha 102). |
| `0x7e0500b2`, `bool/theme_designer_quick_panel_turned_on` | Default is false. The interactor can also ignore custom color for minimal battery use or night mode (`uiMode & 0x20`) when this boolean is false. |
| `SecBlurCustomColorInteractor$special$$inlined$map$1$2.emit` | Maps configuration into `(uiMode, themeSeq, assetsSeq)`; configuration changes trigger resource evaluation. |
| `SecBlurCustomColorInteractor$hasCustomColorApplied$1.invokeSuspend` | With `needToIgnore=false`, custom is true if the background differs from literal `ff0f0f0f`, or if it equals that literal **and equals** the overlay resource. The default `ff0f0f0f` / `66252525` pair is already non-custom. |
| `SecPanelBackgroundCommonInteractor$maxAlpha$1.invokeSuspend` | Massive/tablet and reduced-transparency branches use 0.95. Otherwise custom color uses `(getColor(backgroundColorId) >>> 24 & 255) / 255`; non-custom uses 0.3. |
| `SecCapturedBlurContainerViewModel$shouldBeGone$1.invokeSuspend` | Returns `blurReduced OR (!bouncerShowing AND !fullScreenBlurShowing AND maxAlpha == 1.0)`. |
| `SecCapturedBlurContainerBinder$1$1$1$1.emit` | Sets visibility to GONE (`8`) when that result is true. |
| `SecCapturedBlurContainerBinder.setFraction` | Zero fraction with no mirror sets alpha zero and clears the bitmap background. Positive alpha with an existing background is a cache condition; it does not require the generator to run again. |
| `SecCapturedBlurContainerBinder$1$1$3.invokeSuspend` | Calls the generator only with positive view alpha and no background, excluding the QUICK_PANEL popover case. Its `requestCaptureBlur` log also occurs on the skipped-generator branch. |

## Exact trial evidence

Only PID 23942 is used for these extracts from the immutable first-failure log
SHA-256 `794980f448d686f454215176bd29ddb30a7c0e281a103910ee25d8b3cc07a067`.
The times are the phone's local log times. PID values here are historical.

| Time | Line | Observation |
| --- | --- | --- |
| 22:31:24.114 | 4677 | Configuration `(17, 1, 5)`, minimal battery use false, `needToIgnore=false`. |
| 22:31:31.566 | 12088 | Bouncer false, full-screen blur false, initial maxAlpha 0.3. |
| 22:31:31.567 | 12089 | `blurReduced=false`, `hasCustomColorApplied=true`. |
| 22:31:31.567 | 12090 | Initial `shouldBeGone=false`. |
| 22:31:31.887 | 12432 | Bouncer false, full-screen blur false, maxAlpha becomes 1.0. |
| 22:31:32.702 | 14080 | `shouldBeGone=true`. |
| 22:31:34.577 | 17221 | Captured-container fraction remains 0.0, mirror false. |
| 22:31:34.642 | 17355 | Actual notification panel reaches fraction 1.0. |

The retained compact dump marks the captured container GONE while the actual
panel is fully expanded. There are no exact-trial-PID helper or fatal lines.
The stock accessor affected the setting flow; it did not establish capture,
filter application, translucent appearance, legibility, smoothness or persistence.

Runtime maxAlpha 1.0 supports effective alpha 255 on the custom branch. The
retained trial log alone does not identify the winning RGB or overlay. The
bounded read-only assessment below adds shell-context resolution evidence,
with an explicit process-configuration limitation.

## Correction to the earlier static trace

Commit `d238bad` reversed the overlay-equality branch when describing custom
detection. Executing the actual donor instructions in host tests caught this:
the unequal **default** pair returns false; the equal default-colored pair
returns true when not ignored. The default resource table alone does not
explain custom=true. The classifier is preserved byte-for-byte in the proposed
correction. Earlier immutable receipts and source pins remain retained; this
corrected explanation supersedes the earlier inference.

## One authorized read-only effective-resource assessment

Original SystemUI PID 24703/starttime 2718088 was freshly identified under
normal UID 10168 / `platform_app`, with original active/global/process APK
`05845fb9…60da`. Before and after identity, APK bytes/metadata/label, protected
hashes/core PIDs, complete raw mount inventory/root namespace, both transparency
settings and screen-awake value match. No bind, launch, restart, setting/theme/
overlay mutation or screen interaction occurred.

`cmd overlay list --user 0 com.android.systemui` lists enabled lock and SystemUI
overlays for the active theme. Each requested resource was looked up once:

| Target resource | Shell effective value | Winning entry |
| --- | --- | --- |
| `color/open_theme_qp_bg_color` | `#ffe9dfcd`, alpha 255, RGB `e9dfcd` | Default configuration in `TTART.CappyFiendly.lock`; resolved overlay ID `0x0d030131`. |
| `color/sec_panel_background_color_tablet` | `#ffe9dfcd`, alpha 255, RGB `e9dfcd` | Same lock-theme entry and overlay ID. |
| `bool/theme_designer_quick_panel_turned_on` | false | Default configuration in original SystemUI. |

The lookups use shell resource configuration `uiModeType=2`, not-night. The
saved original process dump reports `uiMode=17` (type 1, not-night), portrait,
420 dpi, assets sequence 5 and theme sequence 1. Both color resolutions select
default overlay entries, but an in-process getter was not queried and no probe
was installed or launched. Shell/process equivalence and exact process RGB
remain unverified. The lookup identifies a winning shell theme entry; it does
not establish an erroneous user theme or an overlay change requirement.

Private `effective-resources-readonly-20261110/receipt.json` SHA-256
`91f30b29d935cf7087fa30610e0441557b5dcc91b6e3a9a8d137b763fed4e989`
retains every command/output pin and full before/after state. `summary.json`
SHA-256 `d095835ced29f9508106170c6f8b60032f80050e48eed146e5434bbac2e5c09a`
links lookups and process-configuration line references. Help returned 255
while emitting its help text; the list, three lookups, configuration and
SystemUI dump commands succeeded. No retry or further phone assessment followed.

## Minimal host-only source proposal

`tools/oneui/patch_systemui_custom_alpha.py` accepts the two pinned donor files
and leaves custom classification exact. It changes only the custom branch in
`SecPanelBackgroundCommonInteractor$maxAlpha$1.invokeSuspend`: after resource
alpha is divided by 255, **exactly 1.0** becomes the existing donor value 0.95.
Every partial alpha and stock non-custom/reduced/massive-tablet branch stays
exact. Theme resource/RGB values are never replaced or written.

This upstream scalar correction retains `shouldBeGone`, bouncer/full-screen
visibility branches, minimal-battery/night ignore logic, stock accessibility,
secure/own-layer exclusions, capture helper and stock filter. It does not force
visibility or add a static scene. The common panel flow is shared: other
SystemUI panel appearances can change for opaque custom colors, and bouncer
appearance still needs scope and runtime review even though its visibility and
authentication code remain unchanged.

Ten actual-donor host tests execute the selected smali control flow with
resource inputs, including the shell themed pair, default classification,
all 255 partial alphas, reduced/tablet branches, night/minimal-battery guards
and unchanged bouncer/full-screen/accessibility visibility logic. The two source
classes also assemble into a small syntax-only DEX. Root accepted source commit
`3798982` for host APK assembly and a separately reviewed comparison packet.
This is not Android runtime verification.

## Assembled comparison candidate and consumed v4e outcome

The reviewed alpha method is now assembled onto stock-accessor/capture-v4 APK
`1b282ced…8049`. Candidate `SystemUI.capture-v4-stock-alpha095.apk` has SHA-256
`d2e1ef7e693d25a177bd97294af70a7fcc6de4fc5af641d139b28de727a9e1c4`.
Only `classes2.dex` changes. All 16,612 classes in that DEX were compared from
their actual disassembly: only the reviewed alpha class changes, and its other
methods stay exact. The remaining four DEX files, classifier, capture helper,
stock filter, resources and unrelated ZIP members retain their contents.

The DEX grows by 16 bytes. Replacing its final stored ZIP entry preserves every
member offset, including the changed DEX. Signing-block bytes remain exact;
the two CRC/size fields and end-directory pointer are updated. All five DEX
integrity checks and 16 KiB alignment pass. Ordinary APK signature verification
fails with the expected digest mismatch. No signing or enforcement policy is
changed. Regeneration with the frozen assembly source produces identical DEX
bytes. The APK, comparison manifest and build logs remain private.

The new v4e operator inherits the bounded own-controller and scene-interval
observer. It retains the owned rollback and complete cleanup block, adds fresh
host/phone disk, device/boot/process-view and pre-stage baseline checks, and
brackets screenshots with complete raw scene dumps under the same process and
panel phase. A separate read-only postflight checks original global/process
APK, metadata/label, protected state, root namespace, full raw mount inventory,
settings and screen-awake restoration against this trial's fresh receipt.
Early preflight failure leaves a host failure receipt and prevents blind retry.

Root subsequently released one exact v4e comparison. It stopped at the Home
awake screenshot gate: the unchanged startup doze listener had put the phone
into Dozing. No PNG, compact/full scene, warm capture admission or measured
API pairs were produced. Exact original APK/process view, metadata, protected
state, full raw mount inventory, transparency and stay-awake state were
restored and independently checked. The trial release is consumed.

The normal trial process logged maxAlpha 0.95 and shouldBeGone false, with
collapsed fraction zero and no helper PASS. The 0.95 scalar remains a controlled
comparison candidate; common-surface and bouncer appearance remain unknown.
Admission requires a fresh normal-process helper PASS in each warm scene
interval, followed by separate review of actual stock filtering/background and
compact/full translucency and legibility. Six measured API pairs at 500 ms do
not establish gestures or persistence. Shell/process resource configurations
remain different. The separately prepared v4f operator changes host startup
sequencing only and retains this exact APK. It was subsequently independently reviewed, released once and consumed;
the v4f result is recorded below. Sleep evidence, outcome pins and limits are in
[SHADE-STARTUP-RESTORE.md](SHADE-STARTUP-RESTORE.md). No additional phone operation
or theme/resource/sleep-setting change followed v4e cleanup.

## Scene and cache evidence

`SceneCapture.capture` logs PASS after normal UID/domain, own layer exclusion,
secure-content policy, dimensions and software-bitmap transport checks. The
generator's stock `SemGfxImageFilter.applyToBitmap` and binder background
application occur afterward. A transport PASS is not a filter or appearance PASS.

The host observer compares exact-process helper lines in raw before/after
snapshots for each scene or measurement interval. A retained startup PASS
never becomes new interval execution. Missing interval helper lines leave
cache reuse unproven; they do not mean each frame recaptured or used a valid
bitmap. The donor can reuse an existing background at positive alpha and
clears it at zero fraction without a mirror. Actual cache state, application
logs and visual results need separate evidence. Six 500 ms API pairs remain
stimulus timing, not gesture smoothness or full expansion on each open.

## Consumed v4f result

The exact unchanged 0.95 APK ran once under the reviewed startup observer.
Both warm scenes produced new normal-process capture PASS, followed by stock
filter return and background application. All eleven captures have a later
main-thread applied-bitmap marker. Compact/full PNGs remain mostly beige with
weak white-text contrast, so requested translucency/legibility are not accepted.
The original app/protected/settings/mount state was independently restored.

The trial process reports themed RGB 233/223/205 and full-expansion tint alpha
0.95. This strengthens process-specific color evidence without equating the
previous shell resource configuration to other process contexts. Shared and
bouncer appearance, gestures and persistence remain unaccepted. Release v4f
is consumed; no phone operation or new APK is released. Frozen outcome pins,
precise filter/application/cache evidence and frame-window limits:
[SHADE-V4F-OUTCOME.md](SHADE-V4F-OUTCOME.md).


## Guarded normal tint source follow-up

A separate host source now routes normal tint through a guarded model flow
while keeping shared capture-entry alpha 0.95 exact. It passes the actual tint
view resource Context, preserves partial alpha/RGB and uses stock guard flows.
Eleven new host tests pass; no donor DEX/APK or phone operation was produced.
The configuration tuple label above is corrected to themeSeq from exact source;
classifier behavior and prior immutable receipts are unchanged. Source pins,
footprint, donor tests and coroutine/runtime limits:
[SHADE-NORMAL-TINT-SOURCE.md](SHADE-NORMAL-TINT-SOURCE.md).
