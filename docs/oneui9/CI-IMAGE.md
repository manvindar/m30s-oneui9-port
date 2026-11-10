# One UI 9 verified image checkpoint

The dedicated `oneui-image.yml` GitHub Actions workflow reproduces and publishes
the verified M30s system image from the immutable private input release
`oneui-inputs-2c8bd3d`. This is checkpoint packaging, not a clean donor rebuild.
It checks the full 5,033,164,800-byte image hash, runs read-only filesystem checks,
and verifies every pinned component before publishing split compressed images,
checksums, a source archive and a build receipt. It performs no device operations.

Raw system image SHA-256:
`2c8bd3d67a376282ce6654f3945f307f1db7256ac227696d8326d54f9cb01d0f`

Includes boot compatibility, fingerprint provider, SystemUI face null guard,
opaque shade, camera XML profiles, bounded video fread, legacy Bluetooth support,
Weather/DressRoom, and original ClockPack/ThemeStore preloads and grants.
The image was previously verified with 19 readbacks, 40 component hashes and
300.344 seconds of stable runtime. That historical result is not a new CI phone test.

The unverified wallpaper object-wait workaround and optional lens APK patch are
excluded. The scoped wallpaper helper is in the source archive for the ongoing
trial; it is not installed in the image. Browser, Notes, Google, Home placement
and Weather location live in user data and are not copied into a system image.

Download all image parts and `SHA256SUMS` from the same private release. Verify
and reconstruct with:

```sh
sha256sum -c SHA256SUMS
cat system-oneui9.img.zst.part-* | zstd -d -c > system-oneui9.img
printf '%s  %s\n' 2c8bd3d67a376282ce6654f3945f307f1db7256ac227696d8326d54f9cb01d0f system-oneui9.img | sha256sum -c -
```

This release contains the system partition only. Keep the existing verified boot,
vendor and rollback images. Flashing is a separate device operation; use the
identity, recovery, partition and all-19-readback procedure in FACE-REFLASH.md.
