# SystemUI Face Null Guard Implementation Plan

> Execute locally using the executing-plans workflow. No temps, delegated fixes or delegated flashing.

**Goal:** Stop the donor SystemUI crash when the M30s has no face service, without changing framework factories or authentication services.

**Architecture:** A default-off image-builder option patches only `KeyguardUpdateMonitor.isFaceClass3()Z` in the original donor SystemUI APK. A null face manager returns false; the existing non-null calls, logging and boolean result remain equivalent. Preserve the original framework and boot-framework preoptimization.

**Tech Stack:** Python standard library, Android SDK `dexdump`/`apksigner`, `debugfs`, existing image builder.

**Spec:** Recorded rollback capture `18_rollback_receipt.txt`, the withdrawn factory-patch failure, and the coordinator's explicit unblock `2026-11-09T17-31-14-940Z-09c2c7`.

## Constraints

- No access to `/sdcard`, SD card, `/storage/*` or `/data/media`; no data reset.
- Preserve fingerprint, SamsungDeviceHealthManagerService, kernel, normal lock/account handling and recovery safeguards.
- The owner directly requested Pam continue and flash on 2026-11-09. Pam prepares the candidate; an authorized device session is still required. No temps.
- Keep original base, known-good no-KG image and Pixel rollback. Do not publish donor artifacts.
- APK contents change, so ordinary full signature verification must fail. Preserve certificate metadata only for the existing trusted-system-directory scan; do not modify verification policy, invent a Samsung signature or sideload the APK.
- A missing, changed or ambiguous target stops processing before output publication.
- Source edits and host tests are not a phone-runtime pass.

## Task 1: Establish the exact target

Files: original private SystemUI APK and saved `face-classes.dexdump.txt`.

- [x] Confirm original APK SHA-256 `4b15669568ff1675aacb1651c0bb4bcff8ced69b1ab252d78b082b937518a9c4`.
- [x] Confirm five stored DEX 039 members, not the framework's DEX 041 format.
- [x] Confirm public `isFaceClass3()Z`: five registers, one incoming register, two outgoing registers, no catches, 37 code units.
- [x] Retain original framework: the previous factory change prevented boot and did not reach the feature-gated SystemUI provider.

## Task 2: Test-first bounded patcher

Create `tools/oneui/test_patch_systemui_face.py` and `tools/oneui/patch_systemui_face.py`.

- [ ] Run the initial tests and observe the missing-patcher failure.
- [x] Identify the declaring class/method from DEX metadata, not an unowned byte-pattern match.
- [x] Validate all original instructions, field/method/string references and code-item dimensions.
- [x] Insert a two-unit null branch. Replace the redundant support-result branch with a direct return of its declared boolean, retaining 37 units.
- [x] Regenerate only the changed DEX SHA-1 and Adler-32 fields.
- [x] Edit the stored ZIP payload and its two CRC fields in place; preserve APK size, alignment, other members and signing block.
- [x] Check null behavior and non-null equivalence with bounded instruction replay; reject corrupted, changed, repeated and ambiguous inputs.
- [x] Run private-donor regression and independent SDK disassembly/signature checks.

## Task 3: Opt-in builder and documentation

Modify `tools/oneui/build_oneui_port.py`; update `docs/oneui9/RESULTS.md` and replace the withdrawn `FACE-REFLASH.md` instructions.

- [x] Add default-off `--systemui-face-nullguard`.
- [x] Verify the original donor digest and full signature before mutation.
- [x] Replace only SystemUI, retaining image file attributes. Remove only its stale application preoptimization, not boot-framework files.
- [x] Test the disabled branch does no work and the enabled branch cannot touch framework/authentication services.
- [x] Record all host results and runtime limitations accurately.

## Task 4: Build and device gates

- [x] Build a uniquely named SystemUI-only candidate from the exact verified no-KG baseline, preserving its original framework and audio/Google/fingerprint fixes. APFS clone plus only SystemUI changes avoids unrelated full-rebuild drift and respects the space floor.
- [x] Verify filesystem, candidate method, original framework hash and protected components before any flash.
- [x] Flash system only after direct device access works; no wipe.
- [ ] Verify boot completion, stable SystemUI/normal keyguard, safe-mode state, fingerprint service and a sustained foreground camera preview. Do not bypass camera privacy checks.
- [ ] Commit a verified fix locally if Git metadata is writable. Do not claim a commit or runtime success when access prevents it.

Identity restoration and the cosmetic thermal warning remain separate changes. Do not bundle them into the first SystemUI candidate or suppress recovery because of a repeated crash.

Earlier ADB blocker resolved externally; flash and five-minute SystemUI gate completed. Candidate and host receipt: `FACE-REFLASH.md`. Initial missing-patcher test history has not been reconstructed or claimed.

Rollout completed: all19 windows match; boot and >=300 seconds stable SystemUI/system_server verified, fingerprint/SDHMS retained. Camera preview FAILS on unsupported donor photo size, so the combined camera runtime gate stays open. Owner expressly delegates camera repair to one temp and requests parent apps/home restoration. No data reset.
