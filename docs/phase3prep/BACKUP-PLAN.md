# Pre-flash backup plan (written 2026-11-06; nothing here has been run)

What the firmware does **not** contain, where each item can be read from, what the user must copy, and the order. Facts below were read from the stock phone as the `shell` user (no root, locked bootloader).

## 0. Standing user rules (2026-11-06)
- **Never delete, overwrite, move or format anything under `/sdcard`, `/storage/*` or on the SD card**, from any agent, device or script (no `rm`, no cleanup of temp files, no wipe or format in a flash plan). Reads and `adb pull` are fine. Scratch files go to `/data/local/tmp` (phone: ask god first).
- **The SD card is taken out by the user** (unmounted first: Settings > Storage) **and stays out from Gate A to Gate C**; it goes back in only after Android has booted. Checked read-only today: `sm list-volumes all` shows `public:179,1 ... 0000-0000` = a **portable** exFAT card (not adopted). If a `private:` volume ever shows for the card, tell god. Optional `adb pull` of the card's contents only on the user's go, from the card reader or the phone, copy only.
- **Card removal confirmed 2026-11-06 (read-only):** after the user took the card out, `adb -s RZ8M9187SXD shell sm list-volumes all` lists only `private mounted` and `emulated;0 mounted`; `public:179,1` is gone and no `private:` volume appeared for the card. Nothing was written.
- **OEM unlocking toggle ON, confirmed 2026-11-06 (read-only):** `sys.oem_unlock_allowed=1` after the user switched it on (was 0); still `ro.boot.flash.locked=1`, `vbmeta.device_state=locked`, `warranty_bit=0`.
- **Internal `/sdcard` copied 2026-11-06** (`adb pull -a`, read-only on the phone, nothing deleted) to `work/phone-sdcard-backup/sdcard/` on the Mac (gitignored; the suggested `~/Aistuff/...` path is not writable from the agent sandbox, move it there from a normal shell). Phone: 6558 files, 10.05 GB; Mac: 6378 files + the one missing file re-pulled. The 180 files not copied (177 MB) are all app caches under `Android/data/` (YouTube Music, Media provider, VLC, Play Store, Maps ...; adb cannot read some of them or they changed during the pull), except `Samsung/Music/Over_the_Horizon.mp3`, which was re-pulled and matches. Everything the user created (DCIM, Download, Documents, Pictures, Telegram, ...) matches by name and size.
- The unlock does not touch the card; **it does wipe the phone's internal `/sdcard`** (it is part of `userdata`), so the internal user files (about 10 GB) must be copied first. That is the phone's reset, not a deletion we perform.

## 1. The hard fact: nothing in the table is readable without root
Checked on the phone: `dd` of `/dev/block/by-name/{efs,sec_efs,cpefs,persistent}` gives **Permission denied**; `/efs` and `/mnt/vendor/{efs,cpefs}` cannot be listed; there is no `su`; `ro.build.type=user`; `run-as` only works for debuggable apps (none); `adb backup` is not a way to read partitions. So **every partition in the table needs root, and root on this phone means TWRP (or Magisk) after the bootloader unlock.** A locked Samsung bootloader refuses unsigned recovery images ("custom binary blocked by OEM lock", strings in `sboot.bin`), so there is no root route before the unlock.

Consequence for the order: the unlock wipes `userdata` (and trips Knox) but is **expected not to touch** `efs`, `sec_efs`, `cpefs`, `persistent` or the other small partitions (standard Samsung behaviour, widely reported; not verified on this unit, which is one more reason to dump them straight after TWRP boots). So the sequence is: user backs up their data first, then unlock, then TWRP, then the agent dumps the partitions from TWRP **before any `system` flash**. The partition dump is safe to do after the unlock; the user-data backup is not.

## 2. Partitions not in the firmware (read from TWRP after the unlock)
Sizes from the PIT / Phase 0. All are tiny; the whole set is about 200 MiB.
| Partition | Size | Why it matters | Read without root? |
|---|---|---|---|
| `efs` (sda3), `sec_efs` (sda7) | 20 MiB each | IMEI, Wi-Fi/BT MACs, radio calibration, Samsung account/FRP-related data | **No** (verified) |
| `cpefs` (sdd1) | 6 MiB | modem calibration | No (verified path unreadable) |
| `persistent` | 0.5 MiB | FRP / OEM unlock state | No (verified) |
| `keyrefuge`, `keydata` | 16 MiB each | key material for the Samsung key stack | No |
| `steady`, `uhcfg` | 4 MiB each | Samsung security (UH/RKP) config | No |
| `nad_refer` 1 MiB, `nad_fw` 20 MiB, `dqmdbg` 16 MiB | | modem/self-test data, debug | No |
| `misc` | 1 MiB | recovery/boot control | No |
| `bota0` 4.5, `bota1` 7.5, `bota2` 8, `bota3` 1.4 MiB | | bootloader-side areas (not in BL tar except `sboot.bin`) | No |
| `param`, `up_param`, `keystorage`, `cm`, `uh` | in the BL tar, but the phone's own copies may differ (logos, per-device data) | restore reference | No |
| `userdata` | 113 GB f2fs, FBE-encrypted | **cannot be imaged usefully**: encryption keys live in the TEE and the wipe on unlock destroys them; the image is useless on another ROM. User-level backup only (section 3) | n/a |
Also dump, for a bit-exact restore check: `boot`, `recovery`, `dtb`, `dtbo`, `vbmeta`, and optionally `system`, `vendor`, `product` (about 5.7 GB; compare their SHA-256 with the firmware's: that would also prove the phone is bit-for-bit this firmware).
Procedure (TWRP, root over adb): `dd if=/dev/block/by-name/<p> bs=4m | gzip` to `/data/media` or stream with `adb exec-out`, to the Mac; dump each **twice** and compare SHA-256; keep three copies (Mac, a second disk, cloud/USB). Never `format` or `wipe` any of them; never flash `efs`, `sec_efs`, `cpefs`, `persistent`. Time: the small set takes seconds to a few minutes; `system`+`vendor`+`product` about 5 to 10 minutes at 20 to 40 MB/s over USB 2.
Before the unlock, with no tools: the user notes the IMEI(s) (`*#06#`), the serial and the Wi-Fi MAC, so a restored `efs` can be checked against the label.

## 3. User data: what the user must copy off (no root route)
Measured (read-only): `dumpsys diskstats`: App size 31.2 GB (reinstallable APKs/libs), App data 16.7 GB, photos 0.34 GB, videos 2.86 GB, audio 0.02 GB, "Other" 6.2 GB, System 16.2 GB. Internal `/sdcard` top level adds up to about 10 GB: Download 3.8 GB, Android 2.3 GB, Telegram 1.4 GB, Videoder Downloads 0.6 GB, DualApp 0.5 GB, wondershare 0.2 GB, Pictures 0.09 GB, DCIM 0.04 GB. SD card (`/storage/0000-0000`, exFAT): 28 GB used, **untouched by an unlock or a `system` flash**, but copy anything irreplaceable anyway. The "91 GB used" is mostly system and app code/data, which are not worth copying.
- **Can be copied by the agent with no root** (adb pull of `/sdcard`, about 10 GB, roughly 10 to 30 minutes depending on small files): all user-visible files; `Android/data` is also readable by `shell` on this build (the listing worked). The user can do the same from Windows/Mac file transfer. Copy the DualApp user's files too (`/sdcard/DualApp`, user 95 data is not reachable).
- **Partial, not reliable:** `adb backup`: flagged `ALLOW_BACKUP` for WhatsApp only among the apps checked; **Microsoft Authenticator, PingID, Bank of Baroda mPay and PhonePe do not allow it**; apps targeting Android 12+ are excluded anyway. Treat it as no-go for the important apps. Samsung Smart Switch (PC) backs up contacts, messages, calls, settings and some app data; use it as an extra, not the only copy.
- **Must be done by the user inside each app (no tool can read them):** WhatsApp chat backup (Google Drive or the local backup file) plus keeping the phone number; Telegram (cloud, nothing to do); authenticators: Microsoft Authenticator cloud backup, PingID and any TOTP codes moved to a new device or the recovery codes written down; banking/UPI apps (BoB, ICICI, Kotak, PhonePe, Paytm, Google Pay) re-register with the SIM after the wipe, check each bank's device-binding rules; Aadhaar/mAadhaar, DigiLocker (cloud accounts); trading apps (Zerodha, ICICI Direct, CoinDCX) re-login; password manager/SSH/Termux/Linux data (Termux, UserLAnd `tech.ula`, ServerAuditor): export keys and files; contacts and calendar: Google/Samsung account sync check; photos: Google Photos backup completion check, or copy `DCIM`/`Pictures`; app lists (`pm list packages -3` can be saved by the agent).
- **Lost for good after the wipe:** Samsung Pay (`spaymini`) cards, Secure Folder/Knox container (`com.samsung.android.container`, `com.samsung.knox`-class) and Dual Messenger's user 95 app data, system settings and Wi-Fi passwords (Smart Switch/Google backup restore the latter), app data of apps that offer no backup, **banking apps tied to the device identity**, and the Samsung warranty (Knox fuse; `ro.boot.warranty_bit` flips to 1 and stays).
- Amount and time: pull of `/sdcard` about 10 GB (agent, USB 2 cable, 10 to 30 minutes); the SD card copy 28 GB (user, 15 to 40 minutes on a card reader); in-app exports a few minutes each; the Google backup completion depends on the account (check Settings > Google > Backup).

## 4. Order of operations (each gate is a written OK from the user, relayed by god)
1. **User data first (no gate):** user copies/exports as in section 3; agent can run `adb pull /sdcard` on request. Record IMEI/serial. Confirm battery above 50%.
2. **Gate A: Download mode / Heimdall transport test** (reboot into Download mode, one read-only command, reboot back): only to prove the Mac can talk to the phone before the point of no return. No data change.
3. **Gate B: unlock** (written OK; wipes `userdata`, trips Knox permanently; first the user's data is verified copied).
4. Flash vbmeta-disabled + TWRP (+ boot as decided): **Gate B covers this only if the user agrees**; `recovery` is replaced; keep `recovery(Stock).img` (hash in `STOCK-IMAGES.md`).
5. **From TWRP: partition dump** (section 2), twice, hashes, three copies, before anything else is written.
6. Only then flash `system` (Gate C: written OK for the specific image) and format `userdata`.

## 5. What this plan does not solve
- A phone without a working IMEI after a bad `efs` write cannot be fixed from the firmware; the dump is the only recovery. Do not skip step 5.
- If TWRP will not boot (this TWRP build is `buildvariant=eng`, untested on this unit), the partition dump cannot happen; a Magisk-free root alternative does not exist on a locked or freshly unlocked unit. Keep Download mode and the stock `recovery.img` ready (Heimdall/Odin) to go back. That is why Gate A comes before Gate B.
