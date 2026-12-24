/* test_hw.c: template/port/runtime/hw.c, the hardware registers the game's C reads: the sound driver's ready word.
   Run with the other C tests: make -C tests/c.

   nlsndInit starts the sound CPU, then reads the driver's ready word (0xA080005C) in a counted loop. The sound CPU runs
   on its own thread in real time and the loop at the PC's speed: answered at once, the count ran out before the driver
   was up and Crazy Taxi stopped at boot with "AICADRV ERR".

    ready      a word the driver has already written reads at once
    waits      a word still 0 is read when the driver writes it (here 200 ms later), not as 0 at once
    gives_up   a driver that never writes: the read gives 0 after about two seconds, and the game's own count ends its
               loop as on the console; it does not hang

   And the store queues (hw_sq_flush): a flush sends the queue's 32 bytes, and the queue keeps them for the next flush.
    sent       the words stored are sent to the destination QACR names
    kept       a flush of each queue with nothing stored since (the NAOMI library's shadow volume close) sends that
               queue's last block again, not what the memory under it held
    partial    one word stored: that word is new, the other seven are the queue's kept ones
    page       the first block of the next page, flushed with nothing stored, sends the kept block too

   A game that turns the MMU on maps the store-queue windows with TLB entries (the SDK's syMmuAddEntry), and QACR does not name
   the destination then:
    mapped     a flush inside a mapped window goes where the entry says
    unmapped   a window with no entry, or one deleted again, goes where QACR says

   And an interrupt handler's clear of a status bit (hw_deliver):
    cleared    a handler that clears its bit through an address it computes (a store into the plain register file, not
               through the hardware model) is delivered once, not until the guard ends */
#include <pthread.h>
#include <string.h>
#include <signal.h>
#include <time.h>
#ifndef SIGRTMIN                 /* Linux's real-time signals: hw.c's timers use them; macOS has none (not called here) */
#define SIGRTMIN SIGUSR2
#endif

#include "check.h"
#include "test_hw_game.h"
#include "hw.c"

/* what hw.c takes from the rest of the runtime: nothing of it runs in these reads */
int port_sr, port_fr15;
void interp_save(void) {}
void interp_restore(void) {}
static void (*irq_hook)(int);
static int irq_calls;
void port_game_irq(int evt) { irq_calls++; if (irq_hook) irq_hook(evt); }
unsigned port_game_fp_enter(void) { return 0; }
void port_game_fp_leave(unsigned was) { (void)was; }
const struct port_entry *port_lookup(uint32_t addr) { (void)addr; return 0; }
void pvr_ta_write(const void *data, uint32_t bytes) { (void)data; (void)bytes; }
void pvr_ta_list_init(void) {}
void pvr_ta_list_cont(void) {}
void pvr_start_render(void) {}
void pvr_vram_write(uint32_t addr, const void *src, uint32_t bytes, int path32) { (void)addr; (void)src; (void)bytes; (void)path32; }

#define READY 0xA080005Cu
#define SQ(a) ((volatile uint32_t *)guest_addr(a))
#define DST(a) ((volatile uint32_t *)guest_addr(0x8C000000u | ((a) & 0x00FFFFE0u)))

static void store(uint32_t a, uint32_t first)            /* eight words first, first+1 ... at a store-queue address */
{
    for (int i = 0; i < 8; i++)
        SQ(a)[i] = first + i;
}

static int sent(uint32_t a, uint32_t first)              /* the destination of a holds first, first+1 ... */
{
    for (int i = 0; i < 8; i++)
        if (DST(a)[i] != first + i)
            return 0;
    return 1;
}

static void store_queues(void)
{
    console_map(0xFF000038u, 8);
    REG(0xFF000038u) = REG(0xFF00003Cu) = 0x0C;          /* both queues to RAM at 0x0C000000 */
    console_map(0xE0010000u, 0x4000);              /* the runtime maps the whole area: a flush marks the next page too */
    console_map(0x8C010000u, 0x2000);
    memset((void *)guest_addr(0xE0010000u), 0x55, 0x2000); /* what the memory held before: never sent but where stored */

    store(0xE0010040u, 0x100);                           /* SQ0 */
    hw_sq_flush(0xE0010040u);
    store(0xE0010060u, 0x200);                           /* SQ1 */
    hw_sq_flush(0xE0010060u);
    CHECK(sent(0xE0010040u, 0x100) && sent(0xE0010060u, 0x200), "sent: both blocks at their destinations");

    hw_sq_flush(0xE0010080u);                            /* SQ0 again, nothing stored */
    hw_sq_flush(0xE00100A0u);                            /* SQ1 again */
    CHECK(sent(0xE0010080u, 0x100), "kept: SQ0's last block again, got %08X %08X", DST(0xE0010080u)[0], DST(0xE0010080u)[7]);
    CHECK(sent(0xE00100A0u, 0x200), "kept: SQ1's last block again, got %08X %08X", DST(0xE00100A0u)[0], DST(0xE00100A0u)[7]);

    SQ(0xE00100C0u)[0] = 0x900;                          /* SQ0, one word */
    hw_sq_flush(0xE00100C0u);
    CHECK(DST(0xE00100C0u)[0] == 0x900, "partial: the stored word, got %08X", DST(0xE00100C0u)[0]);
    int rest = 1;
    for (int i = 1; i < 8; i++)
        rest &= DST(0xE00100C0u)[i] == 0x100u + i;
    CHECK(rest, "partial: the other seven kept, got %08X .. %08X", DST(0xE00100C0u)[1], DST(0xE00100C0u)[7]);

    hw_sq_flush(0xE0011000u);                            /* SQ0, first block of the next page, nothing stored */
    CHECK(DST(0xE0011000u)[0] == 0x900 && DST(0xE0011000u)[1] == 0x101, "page: SQ0's kept block, got %08X %08X",
          DST(0xE0011000u)[0], DST(0xE0011000u)[1]);
}

int hw_mmu_add(uint32_t phys, uint32_t virt, int size);   /* hw.c */
int hw_mmu_delete(int entry);

static void store_queues_mmu(void)
{
    console_map(0x8C004000u, 0x1000);
    console_map(0x8C012000u, 0x1000);                       /* where QACR points for the window */
    memset((void *)(uintptr_t)0x8C004000u, 0, 0x1000);
    REG(0xFF000038u) = REG(0xFF00003Cu) = 0x0C;
    int e = hw_mmu_add(0x0C004000u, 0xE0012000u, 2);       /* a 4 KB window: virtual 0xE0012000 is RAM 0x0C004000 */
    store(0xE0012040u, 0x300);
    hw_sq_flush(0xE0012040u);
    uint32_t *at = (uint32_t *)(uintptr_t)0x8C004040u;
    CHECK(at[0] == 0x300 && at[7] == 0x307, "mapped: the block at the entry's physical address, got %08X", at[0]);
    CHECK(DST(0xE0012040u)[0] != 0x300, "mapped: and not where QACR points, got %08X", DST(0xE0012040u)[0]);

    hw_mmu_delete(e);
    store(0xE0012060u, 0x400);
    hw_sq_flush(0xE0012060u);
    CHECK(sent(0xE0012060u, 0x400), "unmapped: a deleted entry sends where QACR says, got %08X", DST(0xE0012060u)[0]);
}

static void clear_hook(int evt)                          /* a handler clearing bit 7 of ISTNRM through a computed address */
{
    (void)evt;
    REG(0xA05F6900u) = 1u << 7;
}

static void interrupt_clear(void)
{
    console_map(0xA05F6000u, 0x1000);
    console_map(0xFFD00000u, 0x100000);                    /* the timer unit: nothing running, nothing asking */
    console_map(0x8C000000u, 0x1000);
    console_map(0x8C00F000u, 0x1000);                      /* the INTEVT copy and the default handler word (test_hw_game.h) */
    REG(0x8C000000u + 0x200u + ((0x320u - 0x200u) >> 3)) = GAME_DEFAULT_HANDLER;
    REG(0xA05F6930u) = 1u << 7;                          /* IML6NRM: bit 7 asks for level 6 */
    irq_hook = clear_hook;
    irq_calls = 0;
    port_sr = 0;
    hw_raise(7);
    hw_deliver();
    CHECK(irq_calls == 1, "cleared: the handler ran once, ran %d times", irq_calls);
    CHECK(!(ist_nrm & (1u << 7)), "cleared: the bit its handler cleared is not pending, ISTNRM %08X", (unsigned)ist_nrm);
    irq_hook = 0;
}

static double ms(void)
{
    struct timespec t;
    clock_gettime(CLOCK_MONOTONIC, &t);
    return t.tv_sec * 1e3 + t.tv_nsec / 1e6;
}

static void sleep_ms(int n)
{
    struct timespec t = {n / 1000, (long)(n % 1000) * 1000000};
    nanosleep(&t, 0);
}

static void *driver(void *arg)          /* the sound driver: writes its ready word 200 ms after it starts */
{
    (void)arg;
    sleep_ms(200);
    *(volatile uint32_t *)guest_addr(READY) = 1;
    return 0;
}

int main(void)
{
    console_map(READY, 4);

    *(volatile uint32_t *)guest_addr(READY) = 1;
    double t0 = ms();
    uint32_t v = port_mmio_r32(0x0080005Cu);
    CHECK(v == 1 && ms() - t0 < 50, "ready: 1 at once, got %u after %.0f ms", v, ms() - t0);

    *(volatile uint32_t *)guest_addr(READY) = 0;
    sleep_ms(150);                                   /* a new wait: over 100 ms since the last read */
    pthread_t th;
    pthread_create(&th, 0, driver, 0);
    t0 = ms();
    v = port_mmio_r32(0x0080005Cu);
    double took = ms() - t0;
    pthread_join(th, 0);
    CHECK(v == 1, "waits: the read gives the driver's 1, got %u", v);
    CHECK(took > 150 && took < 1000, "waits: it took about the driver's 200 ms, took %.0f ms", took);

    *(volatile uint32_t *)guest_addr(READY) = 0;
    sleep_ms(150);
    t0 = ms();
    v = port_mmio_r32(0x0080005Cu);
    took = ms() - t0;
    CHECK(v == 0, "gives_up: still 0, got %u", v);
    CHECK(took > 1800 && took < 3000, "gives_up: after about two seconds, took %.0f ms", took);
    store_queues();
    store_queues_mmu();
    interrupt_clear();
    return check_done("test_hw");
}
