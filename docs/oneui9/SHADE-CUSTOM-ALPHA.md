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
| `SecBlurCustomColorInteractor$special$$inlined$map$1$2.emit` | Maps configuration into `(uiMode, orientation, assetsSeq)`; configuration changes trigger resource evaluation. |
| `SecBlurCustomColorInteractor$hasCustomColorApplied$1.invokeSuspend` | With `needToIgnore=false`, custom is true if the background differs from literal `ff0f0f0f`, or if it equals that literal but differs from the overlay resource. The two default resource values differ, so this path can be true without proving a theme overlay caused it. |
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

The runtime logs also identify an active Samsung theme. They do not identify
the winning resource overlay or exact effective RGB values. The default donor
table already supports the observed custom/opaque branch. Runtime maxAlpha 1.0
supports effective alpha 255 on that branch; blaming a specific theme package
or claiming a fresh resource lookup would go beyond the retained evidence.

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
