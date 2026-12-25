/* check.h: what the C tests share. CHECK(condition, "what was wanted ...") prints the file, the line and the message when
   the condition is false, and the test goes on; check_done(name) prints the test's result and is its exit code (0 every
   check passed, 1 one failed). console_map(address, size) maps memory at a console address the runtime's C reads and
   writes (RAM at 0x8C000000, the registers at 0xA05F8000 ...): Apple silicon uses the same translated windows as the port. */
#ifndef CHECK_H
#define CHECK_H
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <unistd.h>
#include "port.h"

static int check_failures;

#define CHECK(cond, ...)                                                                                               \
    do {                                                                                                               \
        if (!(cond)) {                                                                                                 \
            check_failures++;                                                                                          \
            printf("FAIL %s:%d: ", __FILE__, __LINE__);                                                                \
            printf(__VA_ARGS__);                                                                                       \
            printf("\n");                                                                                              \
        }                                                                                                              \
    } while (0)

static inline int check_done(const char *name)
{
    printf("%s: %s\n", name, check_failures ? "FAILED" : "OK");
    return check_failures ? 1 : 0;
}

/* maps [address, address + size) zero-filled; exits with 2 (the test could not run) when it cannot */
static inline void console_map(uintptr_t address, size_t size)
{
    size_t mask = (size_t)getpagesize() - 1;
    uintptr_t page = address & ~mask;
    size_t len = (size + (address - page) + mask) & ~mask;
#if defined(__APPLE__) && defined(__aarch64__)
    if (mac_map_guest(page, len, -1) == MAP_FAILED) {
#else
    if (mmap((void *)page, len, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANON | MAP_FIXED, -1, 0) == MAP_FAILED) {
#endif
        perror("console_map");
        _Exit(2);
    }
}

#endif
