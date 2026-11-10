# V4f: real capture and stock background application; appearance held

The exact v4f comparison ran once and its release is consumed. Both warm
scenes produced new capture PASS evidence in normal SystemUI, followed by
stock filter return and background application. Compact and full screenshots
remain predominantly beige and do not meet the requested translucency and
legibility. Original phone state was restored and independently checked.
No further phone operation or permanent promotion is authorized.

## Frozen outcome

Artifacts are private under `fw-oneui9/work/oneui-shade-20261110/`.
These outcome files are separate from the frozen operator/host packet.

| Artifact | SHA-256 |
| --- | --- |
| `capture-stock-v4f-trial-receipt.json` | `7c3d92f0d8673342b2d6a3522f5d00d0be145d295a0a9529deabf323dd3105fb` |
| `capture-stock-v4f-independent-postflight.json` | `3e3771ce51a4d3fd5e9c53ec92bdc420be57d97c904a65f88c8248b0dd2d9ec6` |
| `capture-stock-v4f-trial-summary.json` | `18aee9186d9c94a17ebd91d75f1b8a551f5c76635b04a76ff64b1e3d248612c8` |
| `capture-stock-v4f-all-runtime.log` | `08c50770d68271e6e17b99b46b449e684db63c6fc96c8fdd04a3df8bdc7b50d5` |
| `capture-stock-v4f-visual-host-review.json` | `b3d5e011568c4dc787dc73a66979560a30f88f8bdbb551e5bf4d0af438fc902b` |
| `v4f-outcome-host-20261110/analysis.json` | `7814840184f19ab1d215f2fc592acc1b9a0fbb394b4599f934dd2eacd4c312c1` |

The host analysis freshly verified all 134 frozen packet pins and all 86
summary artifact pins before this documentation checkpoint. Historical source
and documentation remain available at `2056b246ed5134070a57eea530698f2786ec48bd`.
The unchanged trial APK is `d2e1ef7e…a9e1c4`. No APK/source/operator was modified
by the outcome analysis.

Fresh gates identified original PID 1623/start 2943694, trial PID 9188/start
3100203 and restored PID 11675/start 3110192. These are historical identities,
never reusable gates. Trial user identifier (UID) 10168 and `platform_app`
domain were normal. Startup admission observed the exact callback, protected
system-server caller/effect and settled noninteractive power before one wake.
All six Home/compact/full raw visual boundaries remained Awake, unlocked and
in the expected own-controller phase with wake/sleep epochs 31025019/31014676.

Owned mount 5937 returned EBUSY on ordinary unmount. Fresh ownership validation
then permitted lazy detach of that mount only. Trial cleanup and independent
postflight show exact original global/process APK, metadata/label, active
package/no stale preoptimization, root namespace, protected PIDs/hashes,
transparency settings, stay-awake value 0 and full 28,741-byte raw mount
inventory equality. All nine independent checks pass; no trial or cleanup
error remains. The candidate stage is unbound.

## Capture, filter and cache evidence

All eleven PASS calls are PID/TID 9188, therefore on the main thread. They
report display 0, 216×468, own NotificationShade excluded and secure content
false. No trial-process helper warning/failure or fatal line was found.

| Interval | New captures | Capture elapsed, ms | Filter-entry to applied-marker span, ms |
| --- | ---: | ---: | ---: |
| Compact warm | 1 | 39.323 | 45 |
| Compact measured | 6 | 21.691–32.836 | 16–20 |
| Full warm | 1 | 23.872 | 13 |
| Full measured | 3 | 25.045–31.319 | 17–20 |

Raw before/after interval snapshots establish that these are new executions,
not startup or previously cached PASS lines. Each capture has exactly one
later `setBlurEffectOnBitmap : QUICK_PANEL` and one later `applied bitmap non
blurinfo`, all on the same main thread. For example, raw log lines
25517/25518/25523 contain compact warm capture/filter/application;
39394/39395/39406 contain full warm evidence.

The unchanged `SecCapturedBlurBitmapGenerator` calls
`SemGfxImageFilter.applyToBitmap` at source line 454, constructs a BitmapDrawable
and returns it at 458–460. The unchanged binder coroutine calls that generator,
accepts a non-null drawable, calls `setBackgroundDrawable` at line 160 and logs
the applied marker at 164. Together, this establishes that the stock filter
call returned and the background setter completed on this path. It does not
independently verify the filtered pixels, visibility of the underlying scene,
or a bitmap from every frame/open. The initial visual review's entry-only
statement is superseded by this later application-marker evidence; its
immutable receipt is retained.

The donor generator skips when view alpha is nonpositive, background already
exists, or QUICK_PANEL popover is active; `requestCaptureBlur` also logs on
skip paths. Zero fraction with no mirror clears the background. Six full
measured opens produced only three captures. No per-open bitmap identity or
skip reason was recorded, so cache reuse and the reason for missing recaptures
remain unproven. No valid-cache or per-frame recapture claim follows.

## Actual appearance and tint path

The three actual 1080×2340 PNGs were inspected on the host. Home shows the
stars, mountains, lake, clock and icons clearly. Compact/full obscure that
scene with mostly flat beige; white headers, the compact empty-notification
label and the full footer have weak contrast. This is an appearance failure
for the requested drawer, despite successful capture/application.

Trial PID 9188's BarController resource dump reports both relevant colors
`#ffe9dfcd`; its DIM log reports RGB 233/223/205. Fully expanded compact/full
logs show `setAlpha = 0.95` at 25560/25691 and 39930/40091 respectively.
This verifies color evidence in this trial process. It does not establish
equivalence with the earlier shell/original-process configuration or every
resource context; the shell/process uiMode-type difference remains.

`SecPanelBackgroundBinder.updateBackgroundColor` extracts the resource RGB,
uses `Color.rgb` and sets an opaque background color. Its maxAlpha collector
writes `SecPanelBackground.mMaxAlpha`; that view's `setAlpha` multiplies the
current expansion alpha by mMaxAlpha before calling the platform View setter.
The custom opaque comparison therefore applies a 0.95 tint at full expansion,
where the donor non-custom branch uses 0.3. In ordinary source-over composition,
0.95 leaves only 5% of the backdrop contribution, versus 70% at 0.3. This is
a composition model, not a reconstruction of the captured/filter pixels.
The observed RGB/alpha and flat screenshots support tint dominance; changing
the tint still requires a reviewed candidate and actual visual verification.

Shared common-panel and bouncer appearance, secure scenes and persistence
remain unaccepted. Accessibility, minimal-battery, night/tablet, bouncer
visibility/authentication, exclusions and filter paths were not changed by
this trial or host analysis.

## Frame statistics and measurement limits

The top graphics summaries include multiple process windows. They are not
shade-only or owner-gesture statistics.

| Scope | Compact frames / janky | Compact p90 | Full frames / janky | Full p90 |
| --- | --- | ---: | --- | ---: |
| V4f process summary | 434 / 190 (43.78%) | 97 ms | 132 / 89 (67.42%) | 200 ms |
| V4f NotificationShade window | 202 / 80 (39.60%) | 97 ms | 47 / 45 (95.74%) | 250 ms |
| Earlier original NotificationShade API baseline | 113 / 98 (86.73%) | 150 ms | 49 / 43 (87.76%) | 300 ms |

The retained baseline used the same statusbar expand/collapse commands, six
pairs and 500 ms pauses. It ran earlier under original PID 6091 with different
startup, cache and uncontrolled load/thermal state. It is stimulus-matched
historical context, not a contemporaneous causal control. Neither a percentage
change nor a smoothness/improvement claim is supported.

Unflagged raw NotificationShade frame rows number 117 compact and 44 full for
v4f, versus 108/45 earlier. Compact's retained frame ring has 120 rows while
its summary covers 202 frames; flags and ring truncation matter. Zero-frame
windows' sentinel percentiles are excluded from interpretation.

| Median raw component, ms | V4f compact | Earlier compact | V4f full | Earlier full |
| --- | ---: | ---: | ---: | ---: |
| IntendedVsync → HandleInputStart | 11.41 | 49.75 | 47.62 | 40.80 |
| HandleInputStart → SyncQueued | 10.20 | 44.21 | 56.54 | 64.97 |
| SyncQueued → IssueDrawCommandsStart | 1.19 | 1.35 | 2.01 | 1.55 |
| IssueDrawCommandsStart → FrameCompleted | 9.50 | 11.46 | 25.69 | 25.16 |

These named timestamp differences are descriptive, not exact input latency,
isolated filter time or exclusive CPU/GPU time. Captures take 21.691–39.323 ms
(median 25.063) on the main thread. `SceneCapture` dispatches the service call
to a worker but synchronously awaits its ticket and copies/validates the bitmap
on the caller. The later filter-entry/application log span is 13–45 ms
(median 19), including filter setup, filter, drawable creation, setter and
logging. Those main-thread operations support targeted profiling; they do
not establish the cause of every long frame. Millisecond wall-clock log
timestamps lack a retained anchor to the frame table's monotonic clock, so no
frame-by-frame attribution is claimed.

Screenshots and raw dumps bracket the six-pair reset windows rather than run
inside their loops. API/Binder command latency, earlier warm captures, polling,
log retrieval, instrumentation and startup state can still affect the workload.
The measured loop does not admit each open as fully expanded; full expansion
may outlast its 500 ms stimulus. It contains no owner gestures. Appearance,
gesture smoothness, cache validity and persistence are separate acceptance
requirements. The next action remains host-only correction/profiling design
for independent review, with no live retry released.
