# libstagefright fread bound (HAG-11 VIDEO crash)

**Symptom:** VIDEO `prepare 1920x1080/30` kills mediaserver: `FORTIFY: fread: prevented 512-byte write into 255-byte buffer`, backtrace `__fread_chk+72` ← `ACodec::reconfigEncoder4OtherApps+188` (`libstagefright.so` BuildId `97fbba86…`, logs `fresh-crash.log`).

**Disassembly (capstone, donor `libstagefright.orig.so`, function `0xf2c68`, 736 bytes):**
- `char buf[255]` at `sp+0x10`, zeroed (`stur q0,[buf+0xef]` ends at `buf[254]`).
- `snprintf(buf, 255, "/proc/%d/cmdline", getpid())` (`0xf2f48`), `fopen(buf, "r")`.
- `0xf2d14 mov w2,#0x200 ; 0xf2d1c mov w4,#0xff ; 0xf2d24 bl __fread_chk` = `fread(buf, 1, 512, fp)` with objsize 255.
- `0xf2d28 cbz x0` (read 0), `0xf2d2c strb wzr,[buf,x0]` (terminator), then base64 `Y29tLmt0Lm5hcmxl` ("com.kt.narle") `memcmp` against the process name.
- Only `__fread_chk` caller in the library.

**Safe size:** the terminator is stored at `buf[n]`, so `n <= 254`. Count = **254 (0xfe)**.

**Patch:** `tools/oneui/patch_stagefright_fread.py IN OUT`: one instruction at file offset (= vaddr) `0xf2d14`, `02 40 80 52` → `c2 1f 80 52` (`mov w2,#0x200` → `mov w2,#0xfe`). Two bytes differ; file length, headers, symbols, relocations unchanged. `__fread_chk` and objsize 0xff stay. Refuses any input except sha256 `f8ad6ae2…f517`; refuses the patched result (`0718b67a…40b8`) and any instruction-shape mismatch at `0xf2d0c..0xf2d2c`.

**Tests:** `/Users/manvindar.singh/Aistuff/android-aosp/work/venv/bin/python tools/oneui/test_patch_stagefright_fread.py [--donor PATH]`, runs on the real donor (missing donor fails).

**Runtime trial (parent):** `python3 tools/oneui/patch_stagefright_fread.py <donor system>/lib64/libstagefright.so out.so`, install as `/system/lib64/libstagefright.so` (same mode/context), reboot or restart mediaserver, open camera → VIDEO. Pass = no `FORTIFY: fread` in logcat/crash log. Note: the pinned digest is the on-device file the crash logs came from; a different build is rejected by design.
