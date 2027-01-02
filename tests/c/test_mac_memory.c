/* A console pointer must fit in one word even when two windows share
   storage above page zero. A collision must leave the first owner intact. */
#include "check.h"
#include "mac_memory.h"
#include <errno.h>
#include <unistd.h>

int main(void)
{
    size_t page = (size_t)getpagesize();
    uint32_t low = 0x40000000u, high = low | 0x80000000u;
    uintptr_t a = guest_addr(low), b = guest_addr(high);
    CHECK(guest_addr(0) == UINT64_C(0x100000000), "low bank starts above page zero");
    CHECK(guest_addr(0x7fffffffu) + 1 == UINT64_C(0x180000000), "low bank ends at the split");
    CHECK(guest_addr(0x80000000u) == UINT64_C(0x380000000), "high bank skips the shared cache");
    CHECK(guest_addr(UINT32_MAX) == UINT64_C(0x3ffffffff), "last guest byte is representable");
    CHECK((uint32_t)a == low && (uint32_t)b == high, "both pointers round trip through a word");
    CHECK(mac_map_guest(1, page, -1) == MAP_FAILED && errno == EINVAL, "reject unaligned base");
    CHECK(mac_map_guest(low, 0, -1) == MAP_FAILED && errno == EINVAL, "reject empty range");
    CHECK(mac_map_guest(low, page - 1, -1) == MAP_FAILED && errno == EINVAL, "reject partial pages");
    CHECK(mac_map_guest(0x80000000u - page, 2 * page, -1) == MAP_FAILED && errno == EINVAL,
          "reject a range spanning both banks");
    CHECK(mac_map_guest(0u - page, 2 * page, -1) == MAP_FAILED && errno == EINVAL,
          "reject wrap past the last byte");

    FILE *ram = tmpfile();
    if (!ram || ftruncate(fileno(ram), page)) {
        perror("prepare shared page");
        return 2;
    }
    volatile uint32_t *p = mac_map_guest(low, page, fileno(ram));
    volatile uint32_t *q = mac_map_guest(high, page, fileno(ram));
    fclose(ram);
    if ((uintptr_t)p != a || (uintptr_t)q != b) {
        fprintf(stderr, "expected exact addresses for both mappings\n");
        return 1;
    }
    *p = 123;
    CHECK(*q == 123, "a write through the low mirror reaches the high mirror");
    *q = 456;
    CHECK(*p == 456, "a write through the high mirror reaches the low mirror");
    CHECK(mac_map_guest(low, page, -1) == MAP_FAILED && errno == EEXIST, "reject a collision");
    CHECK(*p == 456, "a failed reservation preserves the contents");
    munmap((void *)a, page);
    munmap((void *)b, page);

    CHECK(mac_map_guest(low, page, -2) == MAP_FAILED && errno == EBADF, "report a bad descriptor");
    p = mac_map_guest(low, page, -1);
    CHECK((uintptr_t)p == a, "a failed file mapping releases the reservation");
    if ((uintptr_t)p == a) {
        CHECK(*p == 0, "fresh anonymous memory is zero filled");
        munmap((void *)a, page);
    }
    return check_done("mac_memory");
}
