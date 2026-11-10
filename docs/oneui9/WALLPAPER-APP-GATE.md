# DressRoom ordinary-image capability candidate

The owner frame wallpaper now applies in the reviewed reversible namespace
trial: actual DressRoom support false, no object wait, Done dismissal and shared
Home/Lock ID 24. The original app/library view has been restored. The owner also
reports the result working. This host candidate addresses future edits by
selecting the same existing ordinary-image branch inside DressRoom only.
It is **not installed or runtime verified**.

`tools/oneui/patch_wallpaper_object.py` pins original DressRoom APK
`03a571c1feb335403934845b63536a2ec588278abec0fe12c397cf67b1d1fd11`, primary DEX
`4932865c7ba4aea56e7758add89655baca36993e297384a26bd6b33116816f19`, and
`Lcom/arcsoft/libobjectcapture/ArcObjectCaptureUtil;.isSupportObjectCapture()Z`
(code item 5052864, original method SHA-256
`d8b3bb7bf14de0b648cbae03180d1b2b7ea3e7a29b3b9751c5bb664022d0e972`).

Only its success-path `const/4 v0, 1` becomes `const/4 v0, 0`. Both existing file
checks and branches remain; support returns false for all file-presence cases.
The existing unsupported worker/controller branch saves the ordinary framed
image. Object/depth processing within DressRoom is unavailable with this
candidate. Shared JNI/core libraries stay at their original paths; other apps,
framework, authentication and permissions are unchanged by this host patch.

The patch recomputes the DEX integrity header and appends only `classes.dex`
before the original signing block, updating that member's ZIP entry. Unrelated
members, original offsets, native alignment and signing-block bytes are retained.
The replacement local header preserves the original required ZIP version 10;
the initial candidate's version mismatch was corrected and its warning is absent.
Wrong or already-patched APK/DEX inputs and output overwrites are rejected.

**The modified APK is invalid under normal signature verification.** The original
passes `apksigner verify`; the candidate fails its APK Signature Scheme v3 digest
check. Retaining signing-block bytes does not make the modified APK validly
signed. Do not install it through a normal installer or change signature/installer
policy to deploy. A controlled system-app trial must pass the phone's existing
normal app-loading checks; reject/restore on any loading or identity failure.

## Host verification

Six tests use the actual donor, with zero skips in the parent run:

- Original capability true with both libraries; patched false for all four
  presence combinations. The unmodified baseline first failed the fallback test.
- Only one method instruction byte and DEX checksum/hash header change.
- Wrong and already-patched inputs are rejected.
- Unrelated ZIP member bytes/offsets and signing-block bytes are retained.
- Replacement local/central ZIP required versions match. This regression test
  failed with version 20 versus 10 before correction.

The candidate passes native/page and four-byte archive alignment with no warning.
Its DEX checksum verifies. No phone APK mount, app stop, system-image build,
preoptimization removal or reboot occurred in this host validation.

```sh
ONEUI_DRESSROOM_APK=/absolute/path/to/original/DressRoom.apk \
  PYTHONPATH=tools/oneui python3 -m unittest -v test_patch_wallpaper_object
python3 tools/oneui/patch_wallpaper_object.py \
  /absolute/path/to/original/DressRoom.apk /new/output/DressRoom.ordinary.apk
```

Pinned reviewed-input candidate (v2):

- Absolute APK: `/Users/manvindar.singh/Aistuff/m30s-pixel-port/fw-oneui9/work/wallpaper-object-native-20261109/apk-capability-candidate-20261110/DressRoom.ordinary-v2.apk`
- SHA-256: `947641ce628c8e1281359b0372cb969bea7c66cb85a97a7bcf9ac5854a309439`
- Size: 77,665,817 bytes; original size 68,130,297 bytes.
- Output primary DEX: `c84f0818086e23e308296d4432933d940c5579a993173ca2ca7c50751baf700c`.
- Private receipts: `receipt-v2.json`, `validation-v2.json`, original v1 receipts
  and APK retained beside the candidate. V1 is superseded and must not be used.

## Parent-only runtime packet boundaries

Root host review must precede an APK trial. The last read-only target inspection
finds `/system/priv-app/DressRoom/DressRoom.apk`, with no active data APK or `oat`
directory, UID/GID 0/0, mode 0644, `system_file` label, 68,130,297 bytes,
device/inode 66313/7355. These are historical observations: recheck them, serial,
Android state, foreground ownership and source/candidate hashes before staging.

A later bounded packet may stage the pinned APK in owned private phone scratch,
match the original APK owner/mode/label, bind only that APK target, and restart
only DressRoom without changing its data. Record original/owned mount IDs and
visible source inodes; confirm the newly loaded app uses the candidate and
preserves its package identity/permissions. Existing compiled-code checks must
remain unchanged. If loading rejects it or the original method remains active,
restore the exact original before further diagnosis; no policy bypass.

Acceptance requires the same owner image/frame/target, actual support false,
ordinary save/dismissal/ID change, actual Home/Lock rendering and protected
component/core-process checks. Rollback must verify the target is the owned APK
mount before detaching it, restore the original hash/view, and restore temporary
screen-awake settings. Do not delete app data or general ART/app caches.

Only after app-load and save proof may a persistent image candidate be built.
Remove only DressRoom's stale system preoptimization if present. The later
system-only packet still requires the validated transport, all 19 readbacks
before reboot, protected hashes, five-minute stability and real post-boot save
acceptance. Global JNI relocation remains held; this candidate is not yet in the
firmware builder. See [the scoped trial proof](WALLPAPER-OBJECT-WAIT.md).
