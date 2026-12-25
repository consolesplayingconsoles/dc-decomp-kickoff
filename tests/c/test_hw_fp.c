/* test_hw_fp.c: template/port/runtime/hw.c, the float rules an interrupt handler runs under.
   Run with the other C tests: make -C tests/c.

   The game's handlers run with the game's float rules (round toward zero, small values flushed to zero), whatever the code
   they interrupt was using, and that code gets its own rules back afterwards. How a host sets them is the port's to say
   (port_game_fp_enter, port_game_fp_leave): the runtime the ports share names no processor.

    around     the handler runs after the rules are set and before they are put back
    during     the rules are the game's while the handler runs
    restored   what was there before is what is put back */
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

#define BEFORE 0x1234u           /* what the interrupted code was using: any value the port's own code would hand back */

static char order[8];
static int game_rules, during, handled;
static unsigned put_back;

static void note(char c) { size_t n = strlen(order); if (n + 1 < sizeof order) order[n] = c; }

/* the port's side */
unsigned port_game_fp_enter(void) { note('E'); game_rules = 1; return BEFORE; }
void port_game_fp_leave(unsigned was) { note('L'); game_rules = 0; put_back = was; }

/* what hw.c takes from the rest of the runtime */
int port_sr, port_fr15;
void interp_save(void) {}
void interp_restore(void) {}
const struct port_entry *port_lookup(uint32_t addr) { (void)addr; return 0; }
void pvr_ta_write(const void *data, uint32_t bytes) { (void)data; (void)bytes; }
void pvr_ta_list_init(void) {}
void pvr_ta_list_cont(void) {}
void pvr_start_render(void) {}
void pvr_vram_write(uint32_t addr, const void *src, uint32_t bytes, int path32) { (void)addr; (void)src; (void)bytes; (void)path32; }

void port_game_irq(int evt)                              /* the game's handler: it answers the interrupt, as the game's does */
{
    note('H');
    during = game_rules;
    handled = evt;
    REG(0xA05F6930u) = 0;
}

int main(void)
{
    console_map(0x8C000000u, 0x10000);                   /* the vectors and the game's copy of INTEVT */
    console_map(0xA05F6900u, 0x100);                     /* the interrupt masks */
    console_map(0xFF000000u, 0x100);                     /* INTEVT */
    console_map(0xFFD00000u, 0x100);                     /* the timers' priorities: none asks */
    console_map(0xFFD80000u, 0x100);

    REG(0xA05F6930u) = 1u << 3;                          /* level 6 lets bit 3 through */
    port_sr = 0;
    hw_raise(3);
    hw_deliver();

    CHECK(handled == 0x320, "the handler ran for the level 6 interrupt, got %03X", (unsigned)handled);
    CHECK(strcmp(order, "EHL") == 0, "around: rules set, handler, rules put back, got \"%s\"", order);
    CHECK(during == 1, "during: the game's rules while the handler runs");
    CHECK(put_back == BEFORE, "restored: what was there before is put back, got %X", put_back);
    return check_done("test_hw_fp");
}
