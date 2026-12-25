/* The interpreter folds console mirrors before translating data pointers.
   Unmapped areas must still reach the interpreter's scratch path. */
#include "check.h"
#include "interp.h"

int main(void)
{
    CHECK((uintptr_t)GA(0x20000004) == guest_addr(0x20000004), "stack in low bank");
    CHECK((uintptr_t)GA(0x0d000008) == guest_addr(0x8c000008), "RAM mirror in high bank");
    CHECK((uintptr_t)GA(0x005f8000) == guest_addr(0xa05f8000), "bus registers");
    CHECK((uintptr_t)GA(0x04000010) == guest_addr(0xa4000010), "64-bit video path");
    CHECK((uintptr_t)GA(0x05000010) == guest_addr(0xa5000010), "32-bit video path");
    CHECK((uintptr_t)GA(0xe0000020) == guest_addr(0xe0000020), "store queue");
    CHECK(GA(0xe4000000) == NULL, "unmapped stays unmapped");
    return check_done("test_interp");
}
