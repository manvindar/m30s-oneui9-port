# Tint attachment ownership trace

Root rejected `468d9fe` for creating Eagerly stateIn collectors in application
scope for each model while capturing actual view Contexts. This host revision
borrows existing donor attachment lifetime and explicitly owns its tint child.
The old packet is unchanged; no APK assembly or live operation is released.

## Existing donor chain

All paths below are relative to the retained `oneui-shade-20261110` work folder.
The new source producer pins these original files plus its 20 guard bindings.

| Donor source | Evidence |
| --- | --- |
| capture-v4-verified-classes2/smali/com/android/systemui/blur/ui/viewbinder/SecPanelBackgroundBinder.smali:70 | Factory create runs once per binder constructor; model stored at 74. No destroy method or singleton model guarantee. |
| Same binder:116 | repeatWhenAttached called for the actual tint view; returned disposable is not stored. |
| SystemUI.decoded/smali_classes2/com/android/systemui/blur/ui/viewbinder/SecPanelBackgroundBinder$1.smali:120 | repeatOnLifecycle uses CREATED and supplies Binder$1$1. |
| SystemUI.decoded/smali_classes2/com/android/systemui/blur/ui/viewbinder/SecPanelBackgroundBinder$1$1.smali:88 | invokeSuspend reads its own CoroutineScope from L$0. The revised hook is after initial throwOnFailure and before five donor launches. |
| SystemUI.decoded/smali_classes2/com/android/systemui/lifecycle/RepeatWhenAttachedKt$repeatWhenAttached$onAttachListener$1.smali:61 | Reattach destroys an existing lifecycle before creating the next one. |
| Same attachment listener:94 | Detach calls ViewLifecycleOwner.onDestroy then clears the owner reference. |
| SystemUI.decoded/smali_classes2/com/android/systemui/lifecycle/ViewLifecycleOwner.smali:116 | onDestroy moves LifecycleRegistry to DESTROYED. |
| SystemUI.decoded/smali/androidx/lifecycle/RepeatOnLifecycleKt$repeatOnLifecycle$3$1$1$1.smali:109 | Lifecycle observer cancels launched Job on the cancellation event; ON_DESTROY resumes terminal continuation. |
| SystemUI.decoded/smali/androidx/lifecycle/RepeatOnLifecycleKt$repeatOnLifecycle$3$1.smali:347 | Normal cleanup cancels launched Job and removes observer; exception cleanup also cancels at 381. |

This traces a cancellable attachment scope. It does not prove a globally unique
binder or prompt view detach on every future recreation path. If the old view
stays attached, its existing donor scope remains active; no source claim of
forced retirement of an unrelated binder is made.

## Minimal changed footprint

Relative to original donor: three method bodies, one new field, two helper files.
The added donor class is Binder$1$1; that one attachment hook replaces the earlier
factory-interface/binder-constructor context injection. Model ctor adds an Owner
argument and field; factory35 builds that inactive owner. Original factory
create() ABI and binder ctor stay exact. Existing alpha consumers read the
same ReadonlyStateFlow field descriptor; no downstream consumer patch is needed.

TintLifetime owns a child Job with cancellation callback and a nullable Context
lease. Retirement clears the lease before cancelling and restores common fallback.
Each publication checks the exact lease under a lock, including a second check
after resource reads. Child collector failure cancels only the owned tint job,
then retires; it never cancels the donor parent. Synchronization protects
attachment owner publication, not cross-producer snapshot coherence.

Host class filenames/method signatures and artifact hashes are in the packet.
No DEX, encoding, offsets, member layout, signature or Android linkage proof is
claimed. All common/classifier/resources/shouldBeGone/capture/filter/auth donor
files remain exact original inputs. Old V4f trial/outcome/APK/operator are unchanged.

## Verification boundaries

Two distinct checks are kept separate. Production lifetime code uses pinned real
JVM coroutine Jobs; tint-flow wiring uses deterministic test-only flow/resource
boundaries because the optimized donor FlowKt ABI differs from the desktop JAR.
The Job test therefore does not prove actual donor StateFlow subscription counts,
and the flow test does not prove Android scheduler/cancellation latency. Neither
proves Android initialization, rendering, producer ownership/generation or
same-frame bouncer fallback. Those limits continue to block assembly admission.
