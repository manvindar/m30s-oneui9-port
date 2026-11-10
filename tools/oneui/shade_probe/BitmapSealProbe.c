/* Diagnostic control only: no app/library/kernel/policy changes.
 * Mirrors the pinned Bitmap JNI's fresh-FD allocation/write/seal sequence.
 * Mask 0x6 deliberately omits future-write protection; it is NOT a fix.
 */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/syscall.h>
#include <unistd.h>

static int probe(int mask) {
    unsigned char pixels[404352];
    for (size_t i = 0; i < sizeof(pixels); ++i) pixels[i] = (unsigned char)(i % 251);
    errno = 0;
    int fd = (int)syscall(SYS_memfd_create, "bitmap-seal-control", 3);
    int create_errno = errno;
    printf("mask=0x%x memfd_flags=3 create_fd=%d errno=%d\n", mask, fd, create_errno);
    if (fd < 0) return 1;
    errno = 0;
    ssize_t written = write(fd, pixels, sizeof(pixels));
    int write_errno = errno;
    printf("mask=0x%x write_bytes=%zd expected_bytes=%zu errno=%d\n", mask, written, sizeof(pixels), write_errno);
    if (written != (ssize_t)sizeof(pixels)) { close(fd); return 1; }
    errno = 0;
    int sealed = fcntl(fd, F_ADD_SEALS, mask);
    int seal_errno = errno;
    printf("mask=0x%x add_seals=%d errno=%d description=%s\n", mask, sealed, seal_errno, strerror(seal_errno));
    errno = 0;
    int actual = fcntl(fd, F_GET_SEALS);
    int get_errno = errno;
    printf("mask=0x%x get_seals=0x%x errno=%d\n", mask, actual, get_errno);
    errno = 0;
    int closed = close(fd);
    int close_errno = errno;
    printf("mask=0x%x close=%d errno=%d\n", mask, closed, close_errno);
    return closed != 0;
}

int main(void) {
    int immutable_future = probe(0x16);
    int diagnostic_control = probe(0x6);
    puts("DIAGNOSTIC_ONLY: exit zero means observations completed, not both seal masks supported");
    return immutable_future || diagnostic_control;
}
