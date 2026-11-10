# Normal-panel tint source proposal

The latest host source gives normal tint collection an explicit attachment owner.
It supersedes the unbounded application-scope owner in proposal `468d9fe`.
The old `normal-tint-source-v3-20261110` packet remains immutable. Revised output
is `fw-oneui9/work/oneui-shade-20261110/normal-tint-lifetime-v4-20261110/`.
No donor DEX, APK, live operator or phone operation is produced. Assembly and
publication acceptance require root review; cross-producer coherence remains open.

## Tint behavior retained

Normal tint selects donor 0.3 only for reviewed common alpha exactly 0.95,
custom classification true, reduced/minimal/night disabled, and opaque matching
resource colors/configurations in both custom-interactor and actual view Contexts.
Normal display, exact AWAKE, interactive, unlocked, current/finished keyguard GONE,
and FINISHED transition into GONE at fraction 1 are required. Bouncer, alternate
bouncer, occlusion, full-screen blur, mirror, dozing and secure camera are excluded.
Tablet/popover, partial alpha, unknown/inconsistent/delayed values and resource
failures retain the current common value. The configuration tuple is
`uiMode, themeSeq, assetsSeq`; the older orientation label was incorrect.

Common 0.95, classifier, resources/RGB, accessibility, shouldBeGone, secure capture,
stock filter/cache and authentication source remain outside the changed donor set.
The shared common/bouncer appearance is still unaccepted at runtime.

## Bounded attachment owner

Factory35 now creates an inactive owner. It obtains no application scope and
retains no actual tint-view Context. The model stores that owner and exposes its
stable read-only output, initialized with the exact common value.

One new hook in `SecPanelBackgroundBinder$1$1.invokeSuspend` calls `Owner.begin`
using the existing CREATED attachment CoroutineScope and current view Context,
before the donor alpha consumer launches. An owned child Job collects eagerly
only for that attachment. Retirement clears the Context, resets fallback, cancels
the child and rejects callbacks from old attachment leases. Rebind first retires
any old lease and resets the current fallback. A cancelled parent does not start
collection. Cancellation during resource reads is rechecked before publication.
Collector faults retire tint work without cancelling the donor parent Job.

The factory interface and binder constructor are unchanged from donor. Exactly
three donor bodies change: model constructor, factory35.create, and the attachment
lambda invokeSuspend. One model field `tintOwner` is added. Two helper Java files
produce additional nested/anonymous classes; host class inventory is recorded
in the packet. Donor DEX/reference/member/signing footprint remains unmeasured.
See [SHADE-NORMAL-TINT-LIFETIME.md](SHADE-NORMAL-TINT-LIFETIME.md) for lifecycle
source anchors, tests, and the explicit new hook justification.

## What the tests establish

The production selector still runs its donor alpha/truth-table/guard/resource
checks against typed host boundaries. Its actual create/begin wiring additionally
runs 100 attachment retire/rebind cycles, asserting one active subscription per
guard, zero subscriptions after retirement, fresh fallback, old callback isolation,
and no low-tint publication after retirement during resource access. This is a
deterministic flow boundary, not the Android coroutine scheduler.

The separate production `TintLifetime.java` runs unchanged against pinned real
Kotlin/JVM coroutine Jobs. It exercises 250 recreate/retire cycles, child and
parent cancellation, idempotence, cleared contexts, stale leases, already cancelled
parents and tint-fault isolation. Missing cancellation, retained Context and fault
propagation mutations must fail. Source generation checks original donor pins,
constructor call descriptors, lifecycle API availability and unrelated methods.
Neither suite assembles donor DEX/APK or invokes a device.

## Remaining admission limits

Attachment lease identity protects owner replacement. It does **not** establish
a shared generation among the 20 independent guard producers. Sequential
StateFlow reads cannot prove an atomic snapshot or detect a change and return
between reads. The selector does not yet verify TransitionStep ownerName/from.
Actual coroutine dispatcher ordering/coalescing, lifecycle cancellation timing,
initialization cost, same-frame fallback and Android reattachment remain unproved.
Eager collection alone does not resolve these conditions. Assembly stays held
pending source QA and a reviewed solution or sufficient donor evidence.

A recreated binder on an old still-attached view relies on the donor retiring
its old lifecycle; no singleton/reuse guarantee is asserted. The new owner adds
no application-wide registry and does not dispose unrelated donor listeners.
The old donor log provider/view listener lifetime is not rewritten here.

V4f established normal-process capture, stock filter return and background
application. Pixel identity, cache reuse, translucent/legible appearance,
gestures and persistence remain unaccepted. The separate bounded unchanged-APK
profiling design remains in [SHADE-V4F-FOLLOWUP.md](SHADE-V4F-FOLLOWUP.md);
no performance change or profiling operation accompanies this source proposal.
