# Normal-panel tint source proposal

The host source now separates normal quick-panel tint from the reviewed shared
capture-entry alpha. It emits four changed donor source files and one Java
helper source. No donor DEX, APK, live operator or phone operation was produced.
Candidate assembly remains held for independent source review.

## Exact source and behavior

`tools/oneui/patch_systemui_normal_panel_tint.py` requires 37 exact donor ABI
and source pins and a new output directory. Private output is
`fw-oneui9/work/oneui-shade-20261110/normal-tint-source-v3-20261110/`.

| Artifact | SHA-256 |
| --- | --- |
| Source receipt | `de2e3aff21dc6c7ca291a60e444fc3a57b41c223ceddc53c333744c25015f271` |
| Source producer | `78119d3da916d80ea9a34d36277cb0a1afa85e7787f75fcf4ac04d3ebfba7f19` |
| `NormalPanelTint.java` | `78aa2fd7d35b50c32db89978a4b4f3084bbc58bdd4fe31a471be03a03d95b0b7` |

The producer changes three method bodies and one interface signature:

- The tint model constructor receives a separate ReadonlyStateFlow instead of
  aliasing common.maxAlpha. Its other fields/methods stay exact.
- The model factory interface accepts the tint view's Context.
- The tint binder constructor passes that actual view Context. Its RGB,
  visibility, fraction, background and other methods stay exact.
- Generated factory 35 obtains existing app-scoped guard flows and constructs
  the separate tint flow. Other factory methods/fields stay exact.

The Java helper uses only combine/stateIn overloads present in this optimized
donor. Four groups of five inputs trigger a final selector. It seeds the result
with current common alpha and uses the donor Eagerly policy for this new tint
flow. Keeping guard collection active avoids retaining an unobserved normal
0.3 tint merely because the consumer detached. The common producer and its
original sharing policy stay exact, although the new subscriber can keep that
producer collecting while the app scope is alive. It never writes the common flow, resources, settings or authentication
state, and never captures or substitutes a bitmap.

The selector returns 0.3 only for reviewed common alpha exactly 0.95, donor
custom classification true, reduced/minimal/night disabled, and opaque matching
resource colors in both the custom interactor Context and actual tint view
Context. It additionally requires normal display mode, settled AWAKE and
interactive power, device-unlocked status, current/finished keyguard GONE,
and a FINISHED transition into GONE at fraction 1. Bouncer, alternate bouncer,
occlusion, full-screen blur, mirror, dozing and secure camera must be false.
Tablet/popover and other display modes retain common alpha.

Unknown, wrongly typed, inconsistent or delayed guard snapshots return current
common alpha. Resource/configuration failures do the same. The selector
rechecks live StateFlows and both resource contexts after color reads. Every
partial resource alpha and excluded scene uses the unmodified shared value.
RGB/resource bytes, custom classification, stock accessibility, shared 0.95,
`shouldBeGone`, secure capture, stock filter/cache and auth code stay outside
the changed source set. The shared scalar is not lowered globally.

## Configuration correction

The exact configuration mapper reads `uiMode`, **themeSeq**, then `assetsSeq`.
The earlier custom-alpha document incorrectly called the second member
orientation. Source tests distinguish theme sequence from orientation. This
label correction does not alter the accepted classifier result: that donor
classifier only reads the tuple's first member. Old source/outcome receipts
remain immutable; this source checks the actual tuple against both contexts.

`WakefulnessModel.isAwake()` also accepts STARTING_TO_WAKE. The new gate checks
the exact AWAKE enum instead. Transition admission uses the live TransitionStep
StateFlow, not a delayed mapped transition boolean.

## Host verification and limits

All 11 new tests pass with zero skips. They verify all 37 donor pins, 20 input
field/getter descriptors, original fields/unrelated methods, bounded factory
registers, new-directory/repatch rejection and available optimized flow ABIs.
The production Java source compiles on the host against test-only boundary
declarations; eleven compiled app/Kotlin field references match their owning
donor declarations. No DEX or APK assembly occurs in these tests.

The same production selector/callback runs through 1,056,872 assertions:
all boolean guard combinations and 256 alphas, typed/unknown/stale states,
transition and wake/display exclusions, resource/context/theme changes,
resource failures and guard changes during reads. Included are 4,096 numeric
inputs executed from the exact reviewed donor alpha instructions. Deterministic
flow tests cover guard entry/exit and partial-alpha restoration. Mutations
that keep normal tint opaque, force low alpha everywhere or stop guard
collection all fail. The Eagerly command source is pinned and its START-only
policy is verified statically.

The Android resource/value types and coroutine collection are JVM test
boundaries. This is not execution of the donor's coroutine scheduler. Android
flow activation, dependency initialization, coalescing, subscription/replay,
same-frame fallback and actual appearance remain unverified. Continuous guard
collection reduces a stopped-flow replay risk; the deterministic host model
does not prove bouncer appearance after Android reattachment. The extra
subscribers may keep common/guard producers active and add initialization or
collection cost, which has not been profiled.

The Java helper produces new class/method references and the donor constructors
and factory prototypes change. No claim of unchanged DEX encoding, member
offsets, signing-block layout or runtime linkage follows from these source
tests. Exact donor compilation, actual class/method/member comparison,
integrity/alignment/signature checks and a separately frozen operator would
require later authorization. No assembly or new live release is inferred here.

The v4f outcome remains capture/filter return/background application evidence;
pixel identity, cache reuse, actual translucent/legible appearance, common/
bouncer appearance, gestures and persistence remain held. The separate
unchanged-APK performance profiling design is in
[SHADE-V4F-FOLLOWUP.md](SHADE-V4F-FOLLOWUP.md); no blanket performance tuning
is bundled with this source proposal.
