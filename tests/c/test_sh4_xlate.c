/* test_sh4_xlate.c: run by tests/test_port_xlate.py, not by make. sh4.c compiled with an xlate.inc made from a made-up function at CODE;
   runs it with r4 pointing at a word of RAM and prints r0, the word, and whether the translated code ran:  r0=16 mem=15 xlated=1 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "check.h"
#include "interp.h"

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

int interp_call(uint32_t addr, int a0, int a1, int a2, int a3, int a4, int a5, int a6, int a7,
                float f4, float f5, float f6, float f7, float f8, float f9, float f10, float f11);
int interp_xlate_on(void);

#define CODE 0x8C010000u
#define WORD 0x8C020000u

int main(void)
{
    static const uint16_t code[] = {0xE000, 0xE105, 0x301C, 0x4110, 0x8BFC, 0x2402, 0x000B, 0x7001};   /* the same words as the test's */
    int r0;
    console_map(0x8C000000u, 0x01000000u);
    memcpy((void *)guest_addr(CODE), code, sizeof code);
    *(uint32_t *)guest_addr(WORD) = 0;
    r0 = interp_call(CODE, (int)WORD, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
    printf("r0=%d mem=%u xlated=%d\n", r0, *(uint32_t *)guest_addr(WORD), interp_xlate_on());
    return 0;
}
