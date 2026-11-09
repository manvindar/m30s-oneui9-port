#!/usr/bin/env python3
"""patch_stagefright_fread.py IN OUT: donor /system/lib64/libstagefright.so (BuildId 97fbba865b3c8c9f50b21bed7bebc2e4).
ACodec::reconfigEncoder4OtherApps (0xf2c68) does `char buf[255] = {}; snprintf(buf, 255, "/proc/%d/cmdline", getpid()); fp = fopen(buf, "r");
n = fread(buf, 1, 512, fp); buf[n] = 0;`. FORTIFY (__fread_chk, objsize 255 in w4) aborts mediaserver on the 512 request at 0xf2d24 as soon as an
encoder is configured (VIDEO prepare 1920x1080/30). It is the only __fread_chk caller in the library.
Fix: the element count at 0xf2d14, `mov w2,#0x200` -> `mov w2,#0xfe`. 254 is the largest count whose terminator store `strb wzr,[buf,x0]` (0xf2d2c) still lands in
buf[0..254]. Same length, one instruction; __fread_chk call, objsize 0xff, the fopen/null/zero-read checks and the cmdline compare are untouched
(the only value compared is the process name, far below 254 bytes)."""
import hashlib, struct, sys
ORIG_SHA256 = 'f8ad6ae22b71d6ba4c7f5ba58e4d1223dfbfaf16e95435a195a9cd0dd886f517'
PATCHED_SHA256 = '0718b67ac662a3b9f49913a664d16cdbebcf13f4b1e51af71efaac1b7e1740b8'
OFF = 0xf2d14                       # file offset == vaddr in this PT_LOAD
OLD, NEW = 0x52804002, 0x52801fc2   # mov w2,#0x200 ; mov w2,#0xfe
# shape of the fread call site, 0xf2d0c..0xf2d2c: mov x0,sp+0x10 ; mov w1,#1 ; <count> ; mov x3,x20 ; mov w4,#0xff ; add x22,sp,#0x10 ; bl __fread_chk ; cbz x0 ; strb wzr,[x22,x0]
SHAPE = {0xf2d0c: 0x910043e0, 0xf2d10: 0x52800021, 0xf2d18: 0xaa1403e3, 0xf2d1c: 0x52801fe4, 0xf2d20: 0x910043f6, 0xf2d24: 0x9405e201, 0xf2d28: 0xb4000c00, 0xf2d2c: 0x38206adf}


def patch(d):
    h = hashlib.sha256(d).hexdigest()
    if h == PATCHED_SHA256: raise ValueError('already patched')
    if h != ORIG_SHA256: raise ValueError(f'not the pinned donor libstagefright.so (sha256 {h})')
    for o, w in {**SHAPE, OFF: OLD}.items():
        got, = struct.unpack_from('<I', d, o)
        if got != w: raise ValueError(f'instruction shape mismatch at {o:#x}: {got:#010x} != {w:#010x}')
    out = bytearray(d); struct.pack_into('<I', out, OFF, NEW)
    assert len(out) == len(d) and [i for i in range(len(d)) if d[i] != out[i]] == [OFF, OFF + 1]    # 02 40 80 52 -> c2 1f 80 52: two bytes differ
    return bytes(out)


if __name__ == '__main__':
    out = patch(open(sys.argv[1], 'rb').read())
    open(sys.argv[2], 'wb').write(out); print(f'reconfigEncoder4OtherApps fread count 0x200 -> 0xfe at {OFF:#x}; sha256 {hashlib.sha256(out).hexdigest()}; {sys.argv[2]}')
