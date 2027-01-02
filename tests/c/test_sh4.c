/* test_sh4.c: template/port/runtime/sh4.c, the interpreter that runs the original code of functions with no C.
   Run with the other C tests: make -C tests/c.

   A tail call reaches a native function and returns through an interpreter stub.
   The integer and floating-point results must both survive the boundary.

   The banked registers. With SR.RB = 0 the code runs on bank 0 of r0-r7; ldc / stc reach the other bank's R0_BANK..R7_BANK.
   Some games keep values there in ordinary code (a loop keeps its state in the other bank between calls). The interpreter
   stopped at the first of these with "unknown instruction".

    ldc_stc     ldc Rm,Rn_BANK then stc Rn_BANK,Rm gives the value back
    other_bank  the value goes to the other bank: the register of the same number the code runs on keeps its own
    each        the eight banked registers are eight places, not one
    memory      stc.l Rm_BANK,@-Rn and ldc.l @Rm+,Rn_BANK move a banked register through memory and move the pointer */
#include <string.h>

#include "check.h"
#include "interp.h"

/* The last integer comes from the console stack, the last float from fr11. */
#define ARGS int a, int b, int c, int d, int e, int f, int g, int h, \
             float f4, float f5, float f6, float f7, float f8, float f9, float f10, float f11
static float float_result(ARGS) { return f4 + f11; }
static int int_result(ARGS) { return b + h; }

int port_sr, port_fr15;
volatile int port_host_depth;
const struct port_entry port_table[] = {
    {0x8C020000u, float_result, "float_result", 0},
    {0x8C020004u, int_result, "int_result", 0}
};
const unsigned port_table_size = 2;
const struct port_entry *port_lookup(uint32_t addr)
{
    for (unsigned i = 0; i < port_table_size; ++i)
        if (addr == port_table[i].addr) return &port_table[i];
    return NULL;
}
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

#define CODE 0x8C010000u

PORT_INTERP(test_entry, CODE)

/* puts the code at CODE and runs it with r4 = a */
static int run(const uint16_t *code, int n, int a)
{
    memcpy((void *)guest_addr(CODE), code, (size_t)n * 2);
    return interp_call(CODE, a, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
}
#define RUN(a, ...) run((const uint16_t[]){__VA_ARGS__}, (int)(sizeof((const uint16_t[]){__VA_ARGS__}) / 2), a)

int main(void)
{
    console_map(0x8C000000u, 0x01000000u);               /* RAM, the interpreter's stack at its top */

    /* ldc r4,r1_bank; stc r1_bank,r0; rts; nop */
    CHECK(RUN(0x1234, 0x449E, 0x0092, 0x000B, 0x0009) == 0x1234, "ldc_stc: stc r1_bank gives what ldc r1_bank was given");

    /* mov #7,r1; ldc r4,r1_bank; rts; mov r1,r0 */
    CHECK(RUN(0x55, 0xE107, 0x449E, 0x000B, 0x6013) == 7, "other_bank: ldc r4,r1_bank leaves r1 (bank 0) as it was");

    /* mov #1,r0; ldc r0,r0_bank ... mov #8,r0; ldc r0,r7_bank; then r0 = r0_bank * 8 + r7_bank: 1 * 8 + 8 = 16 */
    CHECK(RUN(0, 0xE001, 0x408E, 0xE008, 0x40FE, 0x0082, 0x4008, 0x4000, 0x01F2, 0x000B, 0x301C) == 16,
          "each: r0_bank and r7_bank hold their own values");

    /* ldc r4,r2_bank; stc.l r2_bank,@-r15; ldc.l @r15+,r3_bank; stc r3_bank,r0; rts; nop */
    CHECK(RUN(0x4321, 0x44AE, 0x4FA3, 0x4FB7, 0x00B2, 0x000B, 0x0009) == 0x4321,
          "memory: a value stored with stc.l r2_bank and loaded with ldc.l r3_bank comes back");
    /* mov r15,r1; stc.l r2_bank,@-r15; ldc.l @r15+,r3_bank; mov r15,r0; rts; sub r1,r0 */
    CHECK(RUN(0, 0x61F3, 0x4FA3, 0x4FB7, 0x60F3, 0x000B, 0x3018) == 0, "memory: the pair leaves r15 where it was");
    /* mov r15,r1; stc.l r2_bank,@-r15; mov r15,r0; sub r1,r0; rts; add #4,r15 */
    CHECK(RUN(0, 0x61F3, 0x4FA3, 0x60F3, 0x3018, 0x000B, 0x7F04) == -4, "memory: stc.l moves the pointer down by 4");

    /* jmp @r4; nop. Call the stub through the result type the caller expects. */
    const uint16_t jump[] = {0x442B, 0x0009};
    memcpy((void *)guest_addr(CODE), jump, sizeof jump);
    float (*volatile call_float)(ARGS) = (float (*)(ARGS))port_interp_test_entry;
    int (*volatile call_int)(ARGS) = port_interp_test_entry;
    float result = call_float(0x8C020000u, 0, 0, 0, 0, 0, 0, 0, 1.25f, 0, 0, 0, 0, 0, 0, -4.5f);
    CHECK(result == -3.25f, "the native float result returns through fr0 and the stub, got %g", result);
    CHECK(interp_f0 == -3.25f, "the interpreter captured the native float result");
    CHECK(call_int(0x8C020004u, 12, 0, 0, 0, 0, 0, 30, 0, 0, 0, 0, 0, 0, 0, 0) == 42,
          "the integer result survives the float register transfer");
    return check_done("test_sh4");
}
