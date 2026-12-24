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
    page       the first block of the next page, flushed with nothing stored, sends the kept block too */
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
void port_game_irq(int evt) { (void)evt; }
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
    console_map(0xE0010000u, 0x3000);              /* the runtime maps the whole area: a flush marks the next page too */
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
    return check_done("test_hw");
}
