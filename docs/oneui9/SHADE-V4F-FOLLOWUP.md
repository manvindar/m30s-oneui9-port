# V4f follow-up: normal-panel tint and bounded profiling proposal

This is a host-only design for independent review. No correction source, APK,
live operator or phone operation is released. The consumed outcome and frozen
evidence are in [SHADE-V4F-OUTCOME.md](SHADE-V4F-OUTCOME.md). The existing
`d2e1ef7e…a9e1c4` APK and all old source/packets remain unchanged.

## Tint correction

V4f establishes real capture and stock filter/background application, but its
0.95 beige tint obscures the scene. The donor uses 0.3 for non-custom normal
panels. The proposed comparison uses that same 0.3 value for **only a fully
opaque custom tint in an admitted normal quick panel**, preserving its RGB.
It leaves all partial resource alpha values exact, including alpha 254.
This is a comparison hypothesis, not a final style or legibility claim.

Changing the existing shared opaque-custom scalar from 0.95 to 0.3 would be
the smallest instruction edit, but would also change its other consumers.
The proposed scope therefore separates the tint consumer from capture entry:

| Consumer | Proposed value/path |
| --- | --- |
| `SecPanelBackgroundCommonInteractor.maxAlpha` | Keep the reviewed 0.95 comparison flow exact. |
| `SecCapturedBlurContainerViewModel.shouldBeGone` | Keep its common flow and entire donor method exact. |
| `SecPanelBackgroundViewModel.maxAlpha` used by the tint binder | Supply a separate guarded tint flow; return existing common alpha outside the eligible normal-panel case. |
| `SecPanelBackgroundBinder.updateBackgroundColor` | Keep resource lookup, RGB conversion and background-color code exact. |
| Capture helper, generator, binder background/cache behavior | Keep secure/own-layer exclusions, real scene capture, stock filter, null/failure behavior and cache clearing exact. |

The tint selector's proposed rule is:

```text
eligible = all required state known and coherent
           AND normal unlocked awake shade, not popover
           AND not bouncer, keyguard, full-screen blur or mirror
           AND not tablet, reduced transparency, minimal battery or night mode
           AND exact donor custom classifier is true
           AND resource background alpha == 255

tintMaxAlpha = eligible ? donor normal value 0.3 : existing common maxAlpha
viewAlpha    = tintMaxAlpha * existing expansion alpha
```

Night/minimal/tablet/reduced/bouncer/secure exclusions are deliberate bounds
on this first normal-panel comparison. Their current colors, alpha and source
paths remain the fallback, even when the theme-designer flag would otherwise
keep the donor custom classification true. No setting, theme/resource value,
custom classifier or visibility condition is rewritten. Missing state never
defaults to eligibility. Changing from normal to any excluded state must
restore the common tint value through the same observed flow; resource or
configuration changes must invalidate and recompute the eligibility snapshot.

The donor model currently aliases common.maxAlpha directly in its constructor;
the collector writes that value into `SecPanelBackground.mMaxAlpha`, then
reapplies the current expansion. The proposed source work is confined to
`SecPanelBackgroundViewModel`'s tint-flow wiring, a new selector/flow lambda
and its existing generated dependency-provider factory. The binder and shared
capture model stay exact. Additional scene/guard dependencies must come from
the existing app-scoped interactors, not reflection, global properties or
shell resource lookup. The actual DEX patch footprint must be independently
measured before assembly; this design does not claim a one-method patch.

Existing sources identify the required app flows: settings provide
`blurReduced`/`minimalBatteryUse`; the custom interactor provides classifier,
configuration/resource context; display mode provides tablet/popover;
`PrimaryBouncerInteractor.isShowing` and `SecCapturedBlurInteractor` provide
bouncer/full-screen/mirror state. Keyguard and awake admission need their
existing owning app flow and exact injection trace before source completion.
The normal-panel model factory is
`DaggerReferenceGlobalRootComponent$ReferenceSysUIComponentImpl$SwitchingProvider$35.create`.
No inference from a numeric 0.95 alone can replace those guard inputs: reduced
transparency and tablet branches legitimately produce the same number.

Before any assembled candidate, actual donor execution tests must cover all
256 resource alphas with custom/reduced/tablet branches and RGB unchanged;
night/minimal/designer/default and overlay-equality classifier cases; bouncer,
keyguard, full-screen, mirror, asleep and popover exclusions; unknown or
incoherent state; transitions into and out of eligibility; and configuration
changes. The source comparison must prove common alpha, `shouldBeGone`,
filter/capture/cache, auth and resource bytes exact. Model truth tables alone
cannot establish the reactive wiring or Android runtime behavior.

Independent review must then approve the exact changed methods/classes, donor
tests, assembled integrity/alignment/member offsets and expected signature
failure before a new operator can be frozen. Runtime acceptance would still
require new normal-process interval captures and actual compact/full PNG
review for background, tint and white-text contrast. Bouncer/common-surface
appearance remains explicit and unverified, despite the proposed fallback;
no keyguard/secure scene extension belongs to this normal-panel packet.

## Performance investigation

V4f's eleven main-thread capture calls take 21.691–39.323 ms. Although service
dispatch uses a worker, the main caller awaits the ticket, copies the bitmap
and validates the scene. The stock filter/application path then adds a
13–45 ms wall-clock log span. These are specific blocking operations to
profile; they do not explain every frame. Full-panel frame tables also show
large pre-input/UI-work intervals, and the original API baseline had high
costs without this capture helper. Moving one operation cannot be assumed to
fix the entire drawer.

The next performance packet proposed for review collects a bounded system
trace with the **unchanged** 0.95 APK and matching original API baseline. It
changes neither capture/cache policy nor tint, so measurement has one target.
The tint comparison is a separate candidate/packet.

| Packet element | Concrete proposed bound |
| --- | --- |
| Trace | One 30-second trace per compact/full scene in each original/candidate condition; 4 MiB buffer, exact app-process selection, no continuous tracing. |
| Existing trace sources | Scheduler, Binder, graphics/view/window/activity and frame timeline; require availability and exact clock mapping before attributing calls to frames. No new app probe or permission change. |
| Stimulus | Existing six statusbar API pairs and 500 ms pauses unchanged. Record each command's monotonic start/end and exact result. No gestures or per-open expansion claim. |
| Baseline | Original APK verified; same device/boot/display dimensions/refresh/configuration/theme/stay-awake/scene and warm-up steps. Retain startup-age, thermal/load and cache differences; do not call them controlled if not matched. |
| Scene evidence | Exact normal process identity and raw bounded power/own-controller/window/Home before and after each block; unchanged sleep/wake epochs, normal helper warm PASS for candidate. |
| Quiet measured loop | Reset/read frame statistics outside the loop; no screenshots, full service dumps, log retrieval or scene polling inside the six pairs. |
| Analysis | Separate NotificationShade from navigation/status/process summaries; keep frame flags/ring coverage and command latency. Correlate main-thread runnable/waiting/Binder intervals and filter/application markers only with an established clock anchor. |
| Completion | Stop tracing after each bounded block, transfer/hash trace to host and restore exact owned APK/stay-awake/protected/settings/raw mount inventory with inherited cleanup and independent postflight. |

No trace configuration is assumed supported on the phone from host files.
The eventual preflight must stop on missing trace source/permission, clock
anchor, identity drift or scene failure; it must not install a probe, relax
policy, repeat wakes or silently substitute a different workload. Tracing and
logging have overhead; original/candidate must use the same collection and
that overhead must be reported. An observer-effect bound may require another
separately reviewed measurement design, not an automatic extra run.

If trace resolution cannot separate the service wait, bitmap copy and stock
filter, a separately reviewed app-only timing candidate may add monotonic
begin/end markers at those exact boundaries. That is a new APK and review,
not part of the unchanged-APK trace proposal. Millisecond log spans alone
cannot be renamed filter timings.

Only after evidence localizes the cost should an asynchronous capture/filter
implementation be considered. It would need one in-flight request, main-thread
surface snapshot/revalidation, scene generation and cancellation across
collapse/display/keyguard changes, secure policy checks, exact resource
ownership, rejection of stale results, and stock filter ownership/thread
review. Applying a captured bitmap after its scene changes is unacceptable;
raising timeouts, reducing blur blindly or keeping a static wallpaper is not
an evidence-backed substitute. No performance implementation or improvement
claim is included in this proposal.

## Review boundary

This proposal is concrete design only. Guard injection/flow source, donor
regressions, final trace capabilities and separately pinned operators are
unfinished prerequisites for a new release. Review may approve the host source
direction; it cannot authorize replaying consumed v4f. Original app state is
restored. Public Pixel, phone settings/theme, framework/native/global Java
Native Interface (JNI), image and reboot work remain outside scope.
