/* The guest and host have different FPCR settings. A nested host call must
   restore its caller before a pending interrupt can run with guest rules. */
#include "check.h"
#include "mac_fp.c"

volatile int port_host_depth;
static int delivered;
static unsigned during;

static unsigned control(void)
{
    unsigned long value;
    __asm__ volatile("mrs %0, fpcr" : "=r"(value));
    return (unsigned)value;
}

void hw_deliver(void)
{
    delivered++;
    during = control();
    CHECK(port_host_depth == 0, "deliver only outside host code");
}

int main(void)
{
    unsigned initial = control();
    /* A non-default rounding mode and the default-NaN bit must survive a round trip. */
    unsigned long before = (1ul << 22) | (1ul << 25);
    __asm__ volatile("msr fpcr, %0" :: "r"(before) : "memory");
    unsigned saved = port_game_fp_enter();
    unsigned guest = control();
    CHECK(saved == before, "save the interrupted FPCR");
    CHECK(guest == (before | (3u << 22) | (1u << 24)), "round toward zero, flush subnormals and keep unrelated bits");
    volatile float one = 1.0f, delta = 0x1.8p-24f, tiny = 0x1p-126f;
    CHECK(one + delta == 1.0f, "guest addition rounds toward zero");
    CHECK(tiny * 0.5f == 0, "guest multiplication flushes subnormal results");
    unsigned outer = port_host_fp_enter();
    CHECK(outer == guest && control() == 0 && port_host_depth == 1, "host enters with default FPCR");
    CHECK(one + delta > 1.0f && tiny * 0.5f > 0, "host rounds to nearest and retains subnormal results");
    unsigned inner = port_host_fp_enter();
    port_host_fp_leave(inner);
    CHECK(!delivered && port_host_depth == 1 && control() == 0, "nested host return keeps interrupts pending");
    port_host_fp_leave(outer);
    CHECK(delivered == 1 && during == guest, "restore guest rules before delivering an interrupt");
    port_game_fp_leave(saved);
    CHECK(control() == before, "restore the interrupted FPCR exactly");
    __asm__ volatile("msr fpcr, %0" :: "r"((unsigned long)initial) : "memory");
    return check_done("mac_fp");
}
