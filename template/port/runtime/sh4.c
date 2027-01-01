#include "sh4_exec.h"
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
/* An SH-4 interpreter for the guest functions that have no C (the SDK's assembly-only functions): a C port of the decomp's own simulator
   (tools/sim/sh4sim.py, which is the specification for every instruction here). It runs the original code from guest RAM. A call to an address
   that has host C (the build's function table) is made as a host call; anything else keeps interpreting. Single precision only (FPSCR.PR = 0). */
extern int printf(const char *, ...);
extern void abort(void);
extern double sin(double), cos(double);
extern float sqrtf(float);
typedef unsigned int u32;
typedef int s32;

#define SENTINEL 0x0EADBEE0u
#define STACK_TOP 0x0CFEFF00u

/* the build's table (fn_table.c): guest address -> host function; flags bit 0 = a stub that comes back here, bit 1 = returns a float */
static const void *host_lookup(u32 addr, int *flags)
{
    const struct port_entry *e = port_lookup(0x8C000000u | (addr & 0x00FFFFFFu));
    if (!e) return 0;
    *flags = e->interp;
    return e->fn;
}

struct sh4cpu c = { {0}, 0, 0, 0, 0, 0x40000000u, 0, 0, 0, 0, 0, 0, 0, 0, 0, {0}, {0}, 0, 0, 0, 0x00040001u };
static int depth, trace;
extern char *getenv(const char *);
static u32 skip[16]; static int nskip, skip_read;
extern long strtol(const char *, char **, int);
static int skipped(u32 a) { int i; if (!skip_read) { char *t = getenv("SH4_SKIP"); skip_read = 1; while (t && *t && nskip < 16) { skip[nskip++] = (u32)strtol(t, &t, 16); if (*t == ',') t++; } } for (i = 0; i < nskip; i++) if (skip[i] == (a & 0xFFFFFF)) return 1; return 0; }
int sh4_gate;                                    /* set by host/gdrom.c after the directory reads: SH4_TRACE=late traces only from then on */

static u32 hist[32]; static unsigned hn; static u32 last_entry[8];
/* 1 when the functions with no C run translated ahead of time (xlate.inc), 0 when they do not (PORT_XLATE=0, or the code in memory is not the
   code the build read), -1 before the first call. Translated code does not add to hist: a crash report says so */
static int xl_ok = -1;
static void xl_note(void) { if (xl_ok > 0) printf("  (functions translated ahead of time do not add to the recent pcs: PORT_XLATE=0 runs them in the interpreter)\n"); }
float interp_f0;                                 /* fr0 after the last interpreted call (a float result) */

unsigned char sh4_page0[16];                 /* guest address 0 (the boot ROM): reads 0, writes land here */

int port_in_interrupt(void);

int backtrace(void **, int); void backtrace_symbols_fd(void *const *, int, int);
static struct { int k; u32 addr; int depth; u32 r15; } ring[48]; static unsigned rn;
static void static_ring_add(int k, u32 addr, int d, u32 r15) { ring[rn & 47].k = k; ring[rn & 47].addr = addr; ring[rn & 47].depth = d; ring[rn & 47].r15 = r15; rn++; }
void sh4_stop(const char *why, u32 pc, u32 op)
{
    { int k; printf("  recent calls (1 = enter, 2 = leave):"); for (k = 0; k < 48; k++) { unsigned i = (rn + k) & 47; if (ring[i].k) printf(" [%d d%d %X sp %X]", ring[i].k, ring[i].depth, ring[i].addr, ring[i].r15); } printf("\n"); }
    { void *bt[40]; int n = backtrace(bt, 40); printf("  host stack:\n"); fflush(stdout); backtrace_symbols_fd(bt, n, 1); }
    { int k; printf("  recent pcs:"); for (k = 0; k < 32; k++) printf(" %X", hist[(hn + k) & 31]); xl_note(); printf("\n  entries by depth: %X %X %X %X %X", last_entry[0], last_entry[1], last_entry[2], last_entry[3], last_entry[4]); printf("\n  depth %d in_irq %d pr %08X r0-r15:", depth, port_in_interrupt(), c.pr); for (k = 0; k < 16; k++) printf(" %X", c.r[k]); printf("\n"); }
    printf("  sh4: %s at %08X (opcode %04X)\n", why, pc, op);
    abort();
}

u32 sh4_sr(void) { return ((u32)port_sr & 0xFFFFFCFCu) | (c.mq << 9) | (c.q << 8) | (c.s << 1) | c.t; }
void sh4_set_sr(u32 x)
{
    c.t = x & 1; c.s = (x >> 1) & 1; c.q = (x >> 8) & 1; c.mq = (x >> 9) & 1;
    port_sr = (int)((x & 0xFFFFFCFCu) | ((u32)port_sr & ~0xFFFFFCFCu & 0));
}
u32 sh4_get_fpscr(void) { return c.fpscr_rest | (c.prec << 19) | (c.sz << 20) | (c.frbit << 21); }
void sh4_swap_banks(void) { int i; for (i = 0; i < 16; i++) { u32 t = c.fr[i]; c.fr[i] = c.xf[i]; c.xf[i] = t; } }
void sh4_set_fpscr(u32 v)
{
    u32 f = (v >> 21) & 1;
    if (f != c.frbit) sh4_swap_banks();
    c.frbit = f; c.sz = (v >> 20) & 1; c.prec = (v >> 19) & 1;
    c.fpscr_rest = v & ~(7u << 19);
    if (c.prec) sh4_stop("double precision (FPSCR.PR = 1) is not implemented", c.pc, 0);
}

int host_depth = -1;                             /* the interpreter depth whose instruction is waiting on a host function, -1 if none */
static void host_call(const void *fn, int flags)
{
    int a0 = (int)c.r[4], a1 = (int)c.r[5], a2 = (int)c.r[6], a3 = (int)c.r[7];
    int a4 = (int)rd(c.r[15], 4), a5 = (int)rd(c.r[15] + 4, 4), a6 = (int)rd(c.r[15] + 8, 4), a7 = (int)rd(c.r[15] + 12, 4);
    float f4 = FR(4), f5 = FR(5), f6 = FR(6), f7 = FR(7), f8 = FR(8), f9 = FR(9), f10 = FR(10), f11 = FR(11);
    u32 pr = c.pr; int old_host = host_depth;
    host_depth = depth;                          /* the interpreter waits on host code here: a display interrupt may run (see hw_tick) */
    {   /* the result goes back in r0 and fr0 both: the host function's type is not known here, and the caller reads the one it expects */
        float fv;
        port_host_depth--;                       /* C code runs here: an interrupt may be delivered (hw_deliver saves the interpreter's state) */
        int v = ((int (*)(int, int, int, int, int, int, int, int, float, float, float, float, float, float, float, float))fn)(a0, a1, a2, a3, a4, a5, a6, a7, f4, f5, f6, f7, f8, f9, f10, f11);
        port_host_depth++;
        __asm__ volatile("movss %%xmm0, %0" : "=m"(fv));
        c.r[0] = (u32)v; c.fr[0] = fb(fv);
    }
    host_depth = old_host;
    c.pr = pr;
}

/* a taken branch; kind: 0 branch, 1 call (jsr/bsr), 2 jump (jmp/braf), 3 return */
void sh4_go(u32 target, int kind)
{
    if (kind == 1 || kind == 2) {
        int flags = 0;
        const void *fn = host_lookup(target, &flags);
        if (trace && !skipped(target)) printf("  [sh4] %s %08X -> %s\n", kind == 1 ? "call" : "jump", target, fn ? ((flags & 1) ? "interpreted stub" : "host") : "interpret");
        if (fn && !(flags & 1)) { host_call(fn, flags); c.pc = c.pr; return; }
    }
    c.pc = target;
}

int hw_safe;                                   /* set while the interpreter is between two instructions: the only time a display interrupt may run inside it */
void hw_tick(void);
unsigned int interp_pc(void) { return c.pc; }
float *interp_xf(void) { return (float *)c.xf; }     /* the back float bank (XMTRX), shared with the C's ld_ext / ftrv (shim.c) */
unsigned int interp_reg(int i) { return c.r[i]; }
void interp_hist_dump(void) { int k; printf("  recent pcs:"); for (k = 0; k < 32; k++) printf(" %X", hist[(hn + k) & 31]); xl_note(); printf("\n  r0-r15:"); for (k = 0; k < 16; k++) printf(" %X", c.r[k]); printf("\n  entries by depth: %X %X %X %X\n", last_entry[0], last_entry[1], last_entry[2], last_entry[3]); }
int interp_depth(void) { return depth; }
static void step(int in_slot);
static void step(int in_slot)
{
    u32 pc = c.pc, op = rd(pc, 2);
    struct pend pd;
    hist[hn++ & 31] = pc;
    if (exec(pc, op, in_slot, &pd)) {
        struct pend p2;
        u32 sp = c.pc;
        hist[hn++ & 31] = sp;
        exec(sp, rd(sp, 2), 1, &p2);
        finish(&pd);
    }
}

/* An interrupt arrives between two instructions of whatever is running (interpreted or not): its handler runs on the same interpreter, so the
   whole CPU state is saved first and put back after, like the hardware does. Interrupts do not nest here. */
/* a stack: the handler's own code reaches safe points too, and each save must keep the state its restore returns */
#define SAVED_MAX 8
static struct sh4cpu saved[SAVED_MAX];
static int saved_depth[SAVED_MAX], saved_n;
unsigned int interp_get_gbr(void) { return c.gbr; }
void interp_set_gbr(unsigned int v) { c.gbr = v; }
unsigned sh4_safe_n;
void interp_save(void);
void interp_restore(void);

void sh4_safe_point(void)
{
    if (port_host_depth != 1) return;            /* host code the runtime must not interrupt is waiting on this call */
    interp_save(); port_host_depth--; hw_deliver(); port_host_depth++; interp_restore();
}
void interp_save(void) { if (saved_n < SAVED_MAX) { saved[saved_n] = c; saved_depth[saved_n] = depth; } saved_n++; }
void interp_restore(void) { saved_n--; if (saved_n < SAVED_MAX) { c = saved[saved_n]; depth = saved_depth[saved_n]; } }

/* The code of the functions with no C, compiled ahead of time: xlate.inc (written by native_build.py with tools/A-port/xlate.py) has each such
   instruction as a call of exec with its pc and word as constants, so the compiler leaves of exec what that instruction does. xlate_run runs
   translated code from c.pc until it reaches an address that is not translated, and says whether it ran any. The interpreter goes on from there.
   PORT_XLATE=0 turns it off. The code in memory is compared with what the build read once, at the first call: code the game changes or loads
   there later runs in the interpreter as it is now, and the translated functions still run what the build read. */
#if __has_include("xlate.inc")
#include "xlate.inc"
#else
static int xlate_run(void) { return 0; }
#endif
int interp_xlate_on(void) { return xl_ok > 0; }

/* Runs the guest function at addr with the SH-4 calling convention: r4-r7 and fr4-fr11 for the first arguments, the rest on the stack.
   Returns r0; a float result is left in interp_f0. */
int interp_call(u32 addr, int a0, int a1, int a2, int a3, int a4, int a5, int a6, int a7,
                float f4, float f5, float f6, float f7, float f8, float f9, float f10, float f11)
{
    u32 save_pr = c.pr, save_r15 = c.r[15], ret;
    if (!depth) { char *t = getenv("SH4_TRACE"); trace = t != 0 && (t[0] != 'l' || sh4_gate); }
    if (depth == 0) c.r[15] = STACK_TOP;
    c.r[15] -= 16;
    wr(c.r[15], 4, (u32)a4); wr(c.r[15] + 4, 4, (u32)a5); wr(c.r[15] + 8, 4, (u32)a6); wr(c.r[15] + 12, 4, (u32)a7);
    c.r[4] = (u32)a0; c.r[5] = (u32)a1; c.r[6] = (u32)a2; c.r[7] = (u32)a3;
    c.fr[4] = fb(f4); c.fr[5] = fb(f5); c.fr[6] = fb(f6); c.fr[7] = fb(f7);
    c.fr[8] = fb(f8); c.fr[9] = fb(f9); c.fr[10] = fb(f10); c.fr[11] = fb(f11);
    last_entry[depth & 7] = addr;
    if (addr == 0x0C000000u || addr == 0) { void *ra = __builtin_return_address(0); void *ra2 = __builtin_extract_return_addr(__builtin_return_address(0)); printf("  [sh4] interp_call(%08X) at depth %d, host return address %p, a0..a3 = %X %X %X %X\n", addr, depth, ra2, a0, a1, a2, a3); }
    c.pr = SENTINEL; c.pc = addr;
    depth++;
    if (trace && !skipped(addr)) printf("  [sh4] enter %08X (%d, %d, %d, %d)\n", addr, a0, a1, a2, a3);
    port_host_depth++;                           /* the runtime's interrupts wait while guest code runs (they run at the safe points) */
    while (c.pc != SENTINEL) { if (!trace && xlate_run()) continue; if ((++sh4_safe_n & 255) == 0) sh4_safe_point(); step(0); }
    if (--port_host_depth == 0) hw_deliver();
    depth--;
    if (trace && !skipped(addr)) printf("  [sh4] leave %08X = %d\n", addr, (int)c.r[0]);
    ret = c.r[0]; interp_f0 = bf(c.fr[0]);
    { static unsigned int wa; static int nw2, init; static unsigned long calls, errs; if (wa && addr == wa) { calls++; if (ret) errs++; if (calls % 200 == 0) printf("[fn] %lu calls, %lu returned non-zero\n", calls, errs); } if (!init) { init = 1; wa = getenv("CT_FNWATCH") ? (unsigned int)strtoul(getenv("CT_FNWATCH"), 0, 16) : 0; } if (wa && addr == wa && (!getenv("CT_FNWATCH_ERR") || ret != 0) && nw2++ < 30) printf("[fn] %08X (%d, %d, %d, %d) = %d (0x%X)\n", addr, a0, a1, a2, a3, (int)ret, ret); }
    c.pr = save_pr; c.r[15] = save_r15;
    return (int)ret;
}
