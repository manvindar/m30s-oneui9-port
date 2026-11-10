# Tint dispatcher and admission trace

Existing attachment ownership supports bounded cleanup, but does not establish
coherent normal-tint admission. The source and packet at `24a9e72` remain frozen;
this checkpoint adds only a host trace and coroutine diagnostic. No new tint
mechanism, donor DEX/APK, phone call or profiling operation is implemented.

## Exact dispatcher and consumer paths

The pinned trace packet is
`fw-oneui9/work/oneui-shade-20261110/normal-tint-admission-trace-20261110/`.
It records original file hashes and raw numbered anchors, with all 20 input
field assignments/getter roots. The matrix identifies first publication roots;
it is not an exhaustive writer-thread or ordering proof for every input.

Application scope is built from the Dagger mainCoroutineContext provider.
`GlobalCoroutinesModule.mainCoroutineContext` returns HandlerContext.immediate;
applicationScope adds an empty trace context and constructs CoroutineScope.
The declarations mentioning Dispatchers.Default in these methods are overwritten
by the main dispatcher load; they do not select the Default scheduler.

Binder repeatWhenAttached uses MAIN_DISPATCHER_SINGLETON, the non-immediate main
Handler dispatcher, plus the default empty caller context. Lifecycle CoroutineScope
starts with a SupervisorJob and Main.immediate; createLifecycleOwnerAndRun launches
its block with the explicit attachment context. Binder$1 calls repeatOnLifecycle
at CREATED, and Binder$1$1 launches its five consumers in that supplied scope.
HandlerContext.isDispatchNeeded distinguishes immediate same-looper execution
from queued dispatch. Sharing a looper is not a cross-producer transaction.

The alpha collector Binder$1$1$1 reads model.maxAlpha's StateFlow delegate.
Binder$1$1$1$1.emit writes view.mMaxAlpha and immediately calls view.setAlpha using
mCurrentAlpha. It has no fresh guard/resource/producer-owner validation at that
application boundary. Thus even a correctly generated value may be cached or
queued before application; an attachment lease alone does not certify it.

Common maxAlpha combines reduced/custom/configuration using application scope and
WhileSubscribed. Custom classification uses an eager stateIn in the same injected
application scope. Settings flags use separate conflated callbackFlow/stateIn
pipelines. Power/unlocked/captured inputs include repository StateFlow aliases.
Keyguard transition/current/finished states are separate eager collectors; current
state derives to for FINISHED and from otherwise, while finished state filters
FINISHED events. None of these declarations exports a shared 20-input generation.
Source references for every bound input are retained, including alias roots and
explicit remaining writer-thread unknowns.

## Producer ownership and publication order

KeyguardTransitionRepositoryImpl owns a volatile currentTransitionInfo and a
non-volatile lastStep. startTransition stores currentTransitionInfo before taking
its mutex and running the transition operation on mainDispatcher. emitTransition
calls SharedFlow.tryEmit **before** assigning lastStep. The raw stream has replay
2, extra buffer20 and DROP_OLDEST; it then uses distinctUntilChanged. These are
separate writes and derived consumers, not a transaction with the tint binder.

TransitionStep carries ownerName, from, to, state and value. Its ownerName is a
name, not a unique generation. updateTransitionId is a UUID for manual transition
updates and is cleared on FINISHED/CANCELED; it is not a universal settled-scene
generation. Neither a null UUID nor matching state names proves admission.
The current tint source still omits ownerName/from checks and raw repository
provenance. It remains held.

The binder provider is wrapped in Dagger DoubleCheck, so repeated provider reads
reuse its instance within that exact component. Its model factory is not itself
a singleton model factory. Component replacement/direct construction and old-view
retirement remain outside this scoped cache proof. Existing repeatWhenAttached's
returned DisposableHandle has dispose(), which destroys the lifecycle and removes
the attach listener; the donor binder discards that handle. Detach/re-attach,
ViewLifecycleOwner.onDestroy and repeatOnLifecycle cancellation are traced. No
unrelated disposal/listener/log-provider code is rewritten.

## Real coroutine diagnostic

TestCoroutineAdmission.java is test-only. It runs a pinned real desktop Kotlin
coroutine engine with an explicitly queued CoroutineDispatcher. Its complete Step
fixture carries the donor's five ownership/state fields. It models the transition
stream buffer and separate derived-state pipelines; it does not run donor classes,
the full optimized donor graph, Android Handler or the production tint selector.

It checks delayed eager startup fallback, delivered exclusion/configuration
fallback, changed-and-restored guard/configuration histories, published keyguard
STARTED while derived snapshots remain old, cancellation and fresh reattachment.
A guard true-to-false pair and a themeSeq 1-to-2-to-1 pair before collection each
produce zero new evaluations. After keyguard STARTED publication, old cached
FINISHED/GONE/GONE remains readable until delivery; current/finished GONE also
remain true after STARTED delivery because from is GONE. Standalone stateIn keeps
its last normal value after cancellation, so the explicit owner reset in24a9e72
remains necessary. These are admission counterexamples under a controlled valid
schedule, not observed Android phone failures or a performance measurement.

## Concrete next proposal; not implemented

Prefer an application-boundary guard owned by the existing attachment lease.
Add a single reviewed hook to Binder$1$1$1$1.emit immediately before mMaxAlpha is
written, and move final eligibility validation there. Retain the exact common
value as fallback. Revalidate actual view configuration/colors and exact active
attachment lease at that boundary. For keyguard, inject the existing repository
through KeyguardTransitionInteractor.repository and require coherent raw
TransitionInfo/lastStep/derived Step ownerName/from/to/terminal state, rejecting
unknown/STARTED/mismatched ownership. This is additional provenance, not a claim
that repeated reads supply a generation.

This would add one donor consumer method body beyond the three-body24a9e72 set,
plus factory/helper references for repository provenance. No changes to the
producer/classifier/auth/capture/filter/settings/resources are proposed. It is
not assembly-ready: before implementing, root must review the hook and require
exact remaining authoritative guard read paths, write-thread confinement and
publication ordering. The 20-input raw ownership closure has not been established.
Where a StateFlow alias lacks recoverable event history, a consumer hook cannot
invent it; any epoch mechanism would need a separately pinned inventory of
lossless source event hooks and lifecycle disposal, not a global framework or a
counter added downstream of conflation. No such mechanism is implemented here.

Missing producer ownership, lifecycle, configuration or ordering evidence keeps
common fallback and assembly/publication acceptance held. There is no numeric
0.95-only admission, forced visibility, delay or retry workaround. Shared/common/
bouncer appearance, pixels/cache, translucent legibility, gestures and persistence
remain unaccepted. No new live decision is inferred from the diagnostic.
