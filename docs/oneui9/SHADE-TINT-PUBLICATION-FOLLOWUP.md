# Normal tint publication follow-up

The `24a9e72` attachment owner remains bounded host source evidence. It is not
assembly-ready. This follow-up extends `14f0a01` with original producer references;
it changes no production source, method, resource, collector or phone state.

The frozen host packet is
`fw-oneui9/work/oneui-shade-20261110/normal-tint-publication-followup-20261110/`.
Its completion SHA-256 is
`f6722e385282054e93d23724d084b5bbccbb52918e1282b4310abb3b5bb50306`.
It searches 64,501 decoded smali files, retains hashes and numbered excerpts for
389 relevant files, and indexes all 20 original factory inputs. The references
are lexical evidence, **not** an exhaustive register-alias, caller-thread or
external-plugin closure. Earlier lifetime/admission packet pins were checked;
their source/tests/artifacts remain unchanged. Accepted suites were not rerun.

## Producer to consumer map

Names below identify original classes. Full paths, method declarations, numbered
raw excerpts and original SHA-256 values are in `publication-anchors.json`;
direct backing-field references are in `backing-field-references.json`.
Collection in an injected scope does not establish the publisher's thread.

| Slot | Input | Original publication/derivation | Ordering evidence and remaining gap |
| --- | --- | --- | --- |
| 0 | Common alpha | `SecPanelBackgroundCommonInteractor.maxAlpha`, `stateIn(WhileSubscribed)` over reduced/custom/configuration | Application collection was traced in `14f0a01`; independent upstream events carry no shared revision. |
| 1 | Reduced transparency | `SecBlurSettingsRepositoryImpl` callback flow to `stateIn`; `blurReduced` settings callback sends the sampled setting | Registration/`awaitClose` and callback send are retained. SettingsHelper dispatch/caller closure is not established. |
| 2 | Minimal battery | Separate settings callback flow to `stateIn` | Same limitation as slot 1; shared helper does not make the two callbacks atomic. |
| 3 | Custom color | `SecBlurCustomColorInteractor` combines configuration and minimal-battery, eager `stateIn` at lines 100–124 | Classifier/resource code remains exact. Derived delivery has no upstream event revision. |
| 4 | Configuration | `ConfigurationRepositoryImpl.configurationValues` conflated callback flow, aliased by `ConfigurationInteractorImpl` at lines 101–103; custom map/distinct | Callback sends Configuration at line 40; initial resources sample and registration are separate operations. Tuple equality cannot recover a changed-and-restored configuration event. |
| 5 | Primary bouncer | `PrimaryBouncerInteractor.isShowing` aliases `KeyguardBouncerRepositoryImpl.primaryBouncerShow` at lines 195–197; readonly wrapper over `_primaryBouncerShow` | Backing-field references are enumerated; all show/hide callers and authentication producer ownership are not proved. |
| 6 | Full-screen blur | `_fullScreenBlurShowing` wrapped by repository/interactor; `PluginFaceWidgetManager.applyBlur` updates it at line 621, then calls `doBlur` at line 633 | Direct original writer identified. Plugin entry thread/external call closure remains unknown. Capture completion is not the publication revision. |
| 7 | Mirror | `_mirrorShowing` wrapper; `SecQpBlurController.setBrightnessMirrorVisible` updates it at line 538 after writing `isMirrorVisible` | Controller property and flow publication are separate writes. All callback callers/threads remain unclosed. |
| 8 | Keyguard showing | Direct repository StateFlow alias; `KeyguardRepositoryImpl$callback$1` copies controller `mShowing`, `updateState` line 47 | Showing publishes before occlusion in the same callback. Main-loop consumption is not an atomic controller/repository transaction. |
| 9 | Keyguard occluded | Same callback copies `mOccluded`, `updateState` line 61 | Separate write from slot 8; no pair generation. Callback registration alone does not prove all controller writers' confinement. |
| 10 | Wakefulness | `PowerInteractor.detailedWakefulness` aliases repository readonly wakefulness at lines 88–90; mutable source from lazy `_wakefulness` | `PowerRepository.updateWakefulness$default` accesses the mutable source. All caller contexts and pairing with interactive are not proved. |
| 11 | Interactive | `PowerRepositoryImpl$isInteractive$3` registers receiver, samples PowerManager, then eager `stateIn`; receiver sends current `isInteractive()` | Broadcast publication differs from wakefulness publication. Receiver executor/default and all upstream transitions are not a shared epoch. |
| 12 | Device unlocked | `DeviceUnlockedInteractor` lines 202–210 wraps `DeviceEntryRepositoryImpl.deviceUnlockStatus`; lock, unlock and activation paths access mutable source | Existing authentication flow remains exact. Activation/cancellation and full writer/dispatcher closure are not established by readonly wrapping. |
| 13 | Current keyguard | Separate eager derivation of repository transition stream | Cached current GONE can coexist with newly published STARTED. `14f0a01` diagnostic is desktop scheduling evidence, not Android execution. |
| 14 | Finished keyguard | Separate FINISHED-filtered eager derivation | Terminal cached value is not current transition ownership. |
| 15 | Alternate bouncer | `KeyguardInteractor` lines 425–427 aliases `KeyguardBouncerRepositoryImpl.alternateBouncerVisible` | Mutable backing-field references retained; complete show/hide publisher closure remains open. |
| 16 | Secure camera | `KeyguardInteractor` lines 449–525 merges separately filtered/mapped sources, distinct, onEach, `stateIn(WhileSubscribed)` | Derived exclusion history can be delayed/conflated. The latest Boolean cannot certify that upstream sources did not change. |
| 17 | Dozing | Repository readonly alias of `_isDozing`; `DozeServiceHost.updateDozing` directly accesses backing flow | Concrete writer identified; full caller/thread closure and atomic pairing with awake remain unknown. |
| 18 | Display mode | Constructor registers device callback with `newSingleThreadExecutor`, lines 169–173; callback publishes fold at line 140 and invokes display-mode update at line 142; `_uiDisplayMode.setValue` line 298 | This is an explicit off-main publication path. `launchIn` of fold observations does not move the callback's direct display-mode write to main. |
| 19 | Transition step | Repository `tryEmit` before `lastStep`; `currentTransitionInfo` before mutex/main operation; eager downstream `transitionState` | `ownerName/from/to/state/value` are data, not a unique shared generation. Manual update UUID is not universal ownership. |

## Collection, application and cancellation

Application Main.immediate and attachment Handler Main queued contexts were
already established at `14f0a01`. The proposed owner's child Job borrows the
existing CREATED attachment scope. That bounds active collections and clears
the view context on retirement; it does not move original off-main publishers
onto that scope or recover upstream events lost to conflation.

The original `SecPanelBackgroundBinder$1$1$1$1.emit` writes `mMaxAlpha` and calls
`setAlpha` at lines 45/49 and 67/71 without a source-generation check. Old collected
values can reach this boundary after their guards changed. Synchronous bitmap
capture/main-thread waits can delay delivery, but do not establish ordering or
invalidate a cached eligible value. Retirement resets output to common fallback;
already collected donor consumer values still require application admission.

## Narrow admission design for review, not implemented

The extra consumer hook proposed at `14f0a01` is necessary but insufficient.
Repository `lastStep`/TransitionInfo reads and repeated state/resource reads
cannot supply lossless producer ownership. A downstream revision counter or a
fixed delay would leave the same gap.

A generation-aware design would need the following exact boundaries before any
implementation:

1. An attachment-owned admission record, retired by the existing lease. It starts
   and reattaches in exact common fallback; it stores source identity/revision
   evidence separately from the alpha number. No application-global owner.
2. Invalidation **before** authoritative guard/configuration publication and
   restoration only after that producer's terminal state. Each direct and aliased
   writer must be covered. A collector after StateFlow/callback conflation is
   insufficient. Keyguard ownership includes exact source transition identity
   and from/to/state, not the owner-name string alone.
3. Final admission in the alpha consumer immediately before view application,
   using the same live lease and matching producer evidence. Original common
   alpha is the fallback, preserving partial alpha/exclusions. Cancellation and
   configuration replacement revoke eligibility before old values can apply.
4. A demonstrated ordering relation between invalidation and view application.
   For off-main writers, two version reads are insufficient: a writer may begin
   after the last read and before `setAlpha`. Any lock/serialization design must
   cover actual source writes and the unsuspended application boundary; neither
   shared main scope nor an atomic downstream counter supplies that relation.

No such source-boundary mechanism has been implemented. Its footprint cannot
honestly be called a fourth donor consumer method alone: the concrete source
inventory includes plugin full-screen, mirror, off-main display, settings,
configuration, power, keyguard, bouncer and unlock boundaries. Several touch
existing authentication producers whose code is explicitly held unchanged.
Resource mutation/refresh ordering is also outside the current tuple proof.

Review decision needed before widening mechanism scope: continue a bounded
caller/alias trace to prove an existing usable owner, or authorize a separately
enumerated app-local observer design at original producer boundaries. The latter
must first specify every hook/method, publisher/apply ordering, disposal and
failure fallback; it is not permission to patch authentication or settings.
If those boundaries cannot be covered under preserved-source constraints,
normal admission remains fallback rather than making a coherence claim.

Future regressions must exercise changed-and-restored histories before
collection, concurrent publication between validation/application, callback
ordering, cancellation/recreate/reattach, config replacement and raw keyguard
STARTED versus cached terminal state. Desktop Kotlin Jobs/coroutines do not
validate optimized donor ABI, Android Handler behavior, resource synchronization
or real attachment scheduling. No new appearance/performance/live result follows
from this trace; common/bouncer behavior and translucent legibility remain held.
