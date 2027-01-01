/* test_sh4_interrupt.c: template/port/runtime/sh4.c, the CPU's state around an interrupt.
   Run with the other C tests: make -C tests/c.

   A handler runs on the same interpreter as the code it interrupts, between interp_save and interp_restore. Whatever it
   leaves in the CPU, the interrupted code goes on with its own state: every register of both float banks, the banked
   integer registers and the float modes, to the last byte.

    whole      every byte of the state is put back
    matrix     the last column of the matrix (the end of the back float bank) is
    modes      the size, precision and bank modes of the float unit are
    nested     a handler's own code reaches a safe point and saves again: each restore returns the state its save took */
#include <string.h>

#include "check.h"
#include "sh4.c"

/* what sh4.c reaches outside itself: no hardware, no host functions */
int port_sr, port_fr15;
volatile int port_host_depth;
const struct port_entry port_table[1];
const unsigned port_table_size = 0;
const struct port_entry *port_lookup(uint32_t addr) { (void)addr; return 0; }
const struct port_entry *port_nearest(uint32_t addr) { (void)addr; return 0; }
uint8_t port_mmio_r8(uint32_t a) { (void)a; return 0; }
uint16_t port_mmio_r16(uint32_t a) { (void)a; return 0; }
uint32_t port_mmio_r32(uint32_t a) { (void)a; return 0; }
void port_mmio_w8(uint32_t a, uint8_t v) { (void)a, (void)v; }
void port_mmio_w16(uint32_t a, uint16_t v) { (void)a, (void)v; }
void port_mmio_w32(uint32_t a, uint32_t v) { (void)a, (void)v; }
void port_prefetch(uint32_t p) { (void)p; }
void hw_deliver(void) { }
void hw_tick(void) { }
int port_in_interrupt(void) { return 0; }

int main(void)
{
    static unsigned char before[sizeof c];
    unsigned i;

    for (i = 0; i < sizeof c; i++)
        before[i] = (unsigned char)(i * 7 + 1);
    memcpy(&c, before, sizeof c);
    interp_save();
    memset(&c, 0xEE, sizeof c);                          /* a handler that uses all of it */
    interp_restore();

    CHECK(!memcmp(&c, before, sizeof c), "whole: the interrupted code finds the state it had");
    CHECK(!memcmp(&c.xf[12], before + ((char *)&c.xf[12] - (char *)&c), 16), "matrix: its last column is the interrupted code's");
    CHECK(!memcmp(&c.sz, before + ((char *)&c.sz - (char *)&c), 16), "modes: the float modes are the interrupted code's");

    /* nested: the interrupted code, then the handler's own code interrupted at a safe point, each saving and restoring */
    for (i = 0; i < sizeof c; i++)
        before[i] = (unsigned char)(i * 5 + 3);
    memcpy(&c, before, sizeof c);
    interp_save();                                       /* the interrupt arrives */
    memset(&c, 0x11, sizeof c);                          /* the handler runs with its own registers */
    static unsigned char handler[sizeof c];
    memcpy(handler, &c, sizeof c);
    interp_save();                                       /* a safe point inside the handler's code */
    memset(&c, 0x22, sizeof c);
    interp_restore();
    CHECK(!memcmp(&c, handler, sizeof c), "nested: the handler finds its own registers after the inner restore");
    interp_restore();
    CHECK(!memcmp(&c, before, sizeof c), "nested: the interrupted code finds the state it had, not the handler's");
    return check_done("sh4_interrupt");
}
