/* sh4_exec.h: what one SH-4 instruction does, as C that the compiler can fold. Included by sh4.c (the interpreter: exec called with the pc and
   word it read) and by xlate_N.c, written by tools/A-port/xlate.py (the functions with no C, each instruction a call of exec with its pc and
   word as constants). The CPU's state and the functions that are not inlined are sh4.c's. */
#ifndef SH4_EXEC_H
#define SH4_EXEC_H
#include "interp.h"
#include <stdio.h>
extern int printf(const char *, ...);
extern double sin(double), cos(double);
extern float sqrtf(float);
typedef unsigned int u32;
typedef int s32;

struct sh4cpu {
    u32 r[16];
    u32 t, s, q, mq, srx, gbr, mach, macl, pr, pc, vbr, fpul, spc, ssr;
    u32 rbank[8];                  /* R0_BANK..R7_BANK: the bank the code does not run on (some games keep values there) */
    u32 fr[16], xf[16];
    u32 sz, prec, frbit, fpscr_rest;
};
extern struct sh4cpu c;
extern unsigned char sh4_page0[16];
extern unsigned sh4_safe_n;
void sh4_safe_point(void);
void sh4_stop(const char *why, u32 pc, u32 op);
u32 sh4_sr(void);
void sh4_set_sr(u32 x);
u32 sh4_get_fpscr(void);
void sh4_set_fpscr(u32 v);
void sh4_swap_banks(void);
void sh4_go(u32 target, int kind);

/* a register that acts (hw.c models it): not plain memory */
static inline int mmio(u32 a)
{
    u32 p = a & 0x1FFFFFFFu;
    if (a >> 24 == 0xFF) return (a >> 16) == 0xFFD8 || (a >> 16) == 0xFFA0;
    if (a >> 29 == 7) return 0;
    return (p >= 0x005F6800u && p < 0x005F9000u) || (p >= 0x00710000u && p < 0x00710010u);
}
static inline u32 rd(u32 a, int sz)
{
    if (mmio(a)) return sz == 1 ? port_mmio_r8(a) : sz == 2 ? port_mmio_r16(a) : port_mmio_r32(a);
    const void *p = GA(a); if (!p) p = sh4_page0;
    return sz == 1 ? *(const unsigned char *)p : sz == 2 ? *(const unsigned short *)p : *(const u32 *)p;
}
static inline void wr(u32 a, int sz, u32 v)
{
    if (mmio(a)) { if (sz == 1) port_mmio_w8(a, (uint8_t)v); else if (sz == 2) port_mmio_w16(a, (uint16_t)v); else port_mmio_w32(a, v); return; }
    void *p = GA(a); if (!p) p = sh4_page0;
    if (sz == 1) *(unsigned char *)p = (unsigned char)v; else if (sz == 2) *(unsigned short *)p = (unsigned short)v; else *(u32 *)p = v;
}
static inline s32 s8(u32 x) { return (s32)(signed char)x; }
static inline s32 s16(u32 x) { return (s32)(short)x; }
static inline s32 s12(u32 x) { x &= 0xFFF; return x & 0x800 ? (s32)x - 0x1000 : (s32)x; }
static inline float bf(u32 b) { union { u32 u; float f; } x; x.u = b; return x.f; }
static inline u32 fb(float f) { union { u32 u; float f; } x; x.f = f; return x.u; }
#define FR(n) bf(c.fr[n])
#define SETF(n, v) (c.fr[n] = fb((float)(v)))

static inline __attribute__((always_inline)) void fmov(u32 op, int n, int m, int lo4)
{
    u32 *R = c.r; u32 *bank;
    if (!c.sz) {
        if (lo4 == 0xc) { c.fr[n] = c.fr[m]; return; }
        if (lo4 == 8) { c.fr[n] = rd(R[m], 4); return; }
        if (lo4 == 6) { c.fr[n] = rd(R[m] + R[0], 4); return; }
        if (lo4 == 9) { c.fr[n] = rd(R[m], 4); R[m] += 4; return; }
        if (lo4 == 0xa) { wr(R[n], 4, c.fr[m]); return; }
        if (lo4 == 7) { wr(R[n] + R[0], 4, c.fr[m]); return; }
        if (lo4 == 0xb) { R[n] -= 4; wr(R[n], 4, c.fr[m]); return; }
    }
    /* SZ = 1: register pairs (an odd number names the other bank) */
#define PAIR(k, hi, lo) do { bank = ((k) & 1) ? c.xf : c.fr; hi = bank[(k) & 14]; lo = bank[((k) & 14) + 1]; } while (0)
#define PUT(k, hi, lo) do { bank = ((k) & 1) ? c.xf : c.fr; bank[(k) & 14] = hi; bank[((k) & 14) + 1] = lo; } while (0)
    {
        u32 h, l;
        if (lo4 == 0xc) { PAIR(m, h, l); PUT(n, h, l); return; }
        /* a pair move keeps the singles' order, as the repo's simulator (tools/sim/sh4sim.py) has it: the first register of the pair goes
           to and from the lower address */
        if (lo4 == 8) { h = rd(R[m], 4); l = rd(R[m] + 4, 4); PUT(n, h, l); return; }
        if (lo4 == 6) { h = rd(R[m] + R[0], 4); l = rd(R[m] + R[0] + 4, 4); PUT(n, h, l); return; }
        if (lo4 == 9) { h = rd(R[m], 4); l = rd(R[m] + 4, 4); PUT(n, h, l); R[m] += 8; return; }
        if (lo4 == 0xa) { PAIR(m, h, l); wr(R[n], 4, h); wr(R[n] + 4, 4, l); return; }
        if (lo4 == 7) { PAIR(m, h, l); wr(R[n] + R[0], 4, h); wr(R[n] + R[0] + 4, 4, l); return; }
        if (lo4 == 0xb) { R[n] -= 8; PAIR(m, h, l); wr(R[n], 4, h); wr(R[n] + 4, 4, l); return; }
    }
    sh4_stop("fmov form not implemented", c.pc, op);
}

static inline __attribute__((always_inline)) void fpu(u32 op, int n, int m, int lo4)
{
    if (op == 0xF3FD) { c.sz ^= 1; return; }                                  /* fschg */
    if (op == 0xFBFD) { sh4_swap_banks(); c.frbit ^= 1; return; }                  /* frchg */
    if (lo4 == 0xd) {
        int k = m;
        if (k == 0) { c.fr[n] = c.fpul; return; }
        if (k == 1) { c.fpul = c.fr[n]; return; }
        if (k == 2) { SETF(n, (double)(s32)c.fpul); return; }
        if (k == 3) {
            float x = FR(n); u32 v;
            if (x != x) v = 0x80000000u;
            else if (x >= 2147483648.0f) v = 0x7FFFFFFFu;
            else if (x <= -2147483648.0f) v = 0x80000000u;
            else v = (u32)(s32)x;
            c.fpul = v; return;
        }
        if (k == 4) { c.fr[n] ^= 0x80000000u; return; }
        if (k == 5) { c.fr[n] &= 0x7FFFFFFFu; return; }
        if (k == 6) { float x = FR(n); c.fr[n] = x >= 0 ? fb(sqrtf(x)) : 0x7FC00000u; return; }
        if (k == 8) { c.fr[n] = 0; return; }
        if (k == 9) { c.fr[n] = 0x3F800000u; return; }
        if (k == 7) { float x = FR(n); SETF(n, x > 0 ? 1.0 / (double)sqrtf(x) : 1e300); return; }
        if (k == 0xf && (n & 1) == 0) {
            double a = 2.0 * 3.14159265358979323846 * (double)(c.fpul & 0xFFFF) / 65536.0;
            SETF(n, sin(a)); SETF(n + 1, cos(a)); return;
        }
        if (k == 0xe) {
            int vn = (n >> 2) * 4, vm = (n & 3) * 4, i; double s = 0;
            for (i = 0; i < 4; i++) s += (double)FR(vm + i) * (double)FR(vn + i);
            SETF(vn + 3, s); return;
        }
        if (k == 0xf && (n & 3) == 1) {
            int vn = (n >> 2) * 4, i, j; double v[4];
            for (i = 0; i < 4; i++) v[i] = FR(vn + i);
            for (i = 0; i < 4; i++) { double s = 0; for (j = 0; j < 4; j++) s += (double)bf(c.xf[i + 4 * j]) * v[j]; SETF(vn + i, s); }
            return;
        }
        sh4_stop("FPU instruction not implemented", c.pc, op);
    }
    if (lo4 >= 6 && lo4 <= 0xc) { fmov(op, n, m, lo4); return; }
    {
        float a = FR(n), b = FR(m);
        if (lo4 == 0) { SETF(n, a + b); return; }
        if (lo4 == 1) { SETF(n, a - b); return; }
        if (lo4 == 2) { SETF(n, a * b); return; }
        if (lo4 == 3) { SETF(n, a / b); return; }
        if (lo4 == 4) { c.t = a == b; return; }
        if (lo4 == 5) { c.t = a > b; return; }
        if (lo4 == 0xe) { SETF(n, (double)FR(0) * (double)b + (double)a); return; }
    }
    sh4_stop("FPU instruction not implemented", c.pc, op);
}

static inline __attribute__((always_inline)) void div1(int n, int m)
{
    u32 *R = c.r; u32 oldq = c.q, tmp0, tmp1, tmp2 = R[m];
    c.q = R[n] >> 31;
    R[n] = (R[n] << 1) | c.t;
    tmp0 = R[n];
    if (oldq == 0) {
        if (c.mq == 0) { R[n] -= tmp2; tmp1 = R[n] > tmp0; c.q = c.q == 0 ? tmp1 : tmp1 == 0; }
        else { R[n] += tmp2; tmp1 = R[n] < tmp0; c.q = c.q == 0 ? tmp1 == 0 : tmp1; }
    } else {
        if (c.mq == 0) { R[n] += tmp2; tmp1 = R[n] < tmp0; c.q = c.q == 0 ? tmp1 : tmp1 == 0; }
        else { R[n] -= tmp2; tmp1 = R[n] > tmp0; c.q = c.q == 0 ? tmp1 == 0 : tmp1; }
    }
    c.t = c.q == c.mq;
}


/* a branch with a delay slot is not run here: exec returns 1 and says where it goes (pend), and the caller runs the slot, then finishes the
   branch (finish): the target is taken before the slot runs (the slot may change the register it came from: braf r0 / mov.l @r3,r0). k: the
   kind of sh4_go() below, -1 no branch (a conditional one not taken), 4 rte */
struct pend { u32 t; int k; };
#define SLOT(target, kind) do { u32 slot_t_ = (target); if (in_slot) sh4_stop("branch in a delay slot", pc, op); pd->t = slot_t_; pd->k = (kind); return 1; } while (0)
static inline void finish(const struct pend *pd)
{
    if (pd->k == 4) { sh4_set_sr(c.ssr); sh4_go(c.spc, 3); }
    else if (pd->k >= 0) sh4_go(pd->t, pd->k);
}

/* one instruction at pc, whose word is op. Inlined with a constant pc and op (xlate.inc, from tools/A-port/xlate.py), the compiler leaves of this only
   what that instruction does */
static inline __attribute__((always_inline)) int exec(u32 pc, u32 op, int in_slot, struct pend *pd)
{
    int n = (op >> 8) & 15, m = (op >> 4) & 15, lo4 = op & 15; u32 lo8 = op & 255, hi = op >> 12;
    u32 *R = c.r;
    c.pc = pc + 2;
    switch (hi) {
    case 0:
        if (lo4 == 3 && m == 8) { port_prefetch(R[n]);  return 0; }
        if (op == 0x0009 || (lo4 == 3 && (m == 9 || m == 9 || m == 0xa || m == 0xb)))  return 0;
        if (op == 0x000b) SLOT(c.pr, 3);
        if (op == 0x002b) { if (in_slot) sh4_stop("branch in a delay slot", pc, op); pd->t = 0; pd->k = 4; return 1; }
        if (op == 0x0008) { c.t = 0;  return 0; }
        if (op == 0x0018) { c.t = 1;  return 0; }
        if (op == 0x0028) { c.mach = c.macl = 0;  return 0; }
        if (op == 0x0048) { c.s = 0;  return 0; }
        if (op == 0x0058) { c.s = 1;  return 0; }
        if (op == 0x0019) { c.mq = c.q = c.t = 0;  return 0; }
        if ((lo8 & 0x8F) == 0x82) { R[n] = c.rbank[(lo8 >> 4) & 7];  return 0; }       /* stc Rm_BANK,Rn */
        if (lo8 == 0x02) { R[n] = sh4_sr();  return 0; }
        if (lo8 == 0x12) { R[n] = c.gbr;  return 0; }
        if (lo8 == 0x22) { R[n] = c.vbr;  return 0; }
        if (lo8 == 0x0a) { R[n] = c.mach;  return 0; }
        if (lo8 == 0x1a) { R[n] = c.macl;  return 0; }
        if (lo8 == 0x2a) { R[n] = c.pr;  return 0; }
        if (lo8 == 0x5a) { R[n] = c.fpul;  return 0; }
        if (lo8 == 0x6a) { R[n] = sh4_get_fpscr();  return 0; }
        if (lo8 == 0x29) { R[n] = c.t;  return 0; }
        if (lo8 == 0x03) { c.pr = pc + 4; SLOT(pc + 4 + R[n], 1); }
        if (lo8 == 0x23) SLOT(pc + 4 + R[n], 2);
        if (lo8 == 0xc3) { wr(R[n], 4, R[0]);  return 0; }
        if (lo4 == 4) { wr(R[n] + R[0], 1, R[m]);  return 0; }
        if (lo4 == 5) { wr(R[n] + R[0], 2, R[m]);  return 0; }
        if (lo4 == 6) { wr(R[n] + R[0], 4, R[m]);  return 0; }
        if (lo4 == 7) { c.macl = R[n] * R[m];  return 0; }
        if (lo4 == 0xc) { R[n] = (u32)s8(rd(R[m] + R[0], 1));  return 0; }
        if (lo4 == 0xd) { R[n] = (u32)s16(rd(R[m] + R[0], 2));  return 0; }
        if (lo4 == 0xe) { R[n] = rd(R[m] + R[0], 4);  return 0; }
        if (lo4 == 0xf) {
            long long a = (s32)rd(R[n], 4), b; unsigned long long acc;
            R[n] += 4; b = (s32)rd(R[m], 4); R[m] += 4;
            acc = ((unsigned long long)c.mach << 32 | c.macl) + (unsigned long long)(a * b);
            c.mach = (u32)(acc >> 32); c.macl = (u32)acc;  return 0;
        }
        break;
    case 1: wr(R[n] + lo4 * 4, 4, R[m]);  return 0;
    case 2:
        if (lo4 == 0) { wr(R[n], 1, R[m]);  return 0; }
        if (lo4 == 1) { wr(R[n], 2, R[m]);  return 0; }
        if (lo4 == 2) { wr(R[n], 4, R[m]);  return 0; }
        if (lo4 >= 4 && lo4 <= 6) { int sz = lo4 == 4 ? 1 : lo4 == 5 ? 2 : 4; u32 v = R[m]; R[n] -= sz; wr(R[n], sz, v);  return 0; }
        if (lo4 == 7) { c.q = R[n] >> 31; c.mq = R[m] >> 31; c.t = c.q ^ c.mq;  return 0; }
        if (lo4 == 8) { c.t = (R[n] & R[m]) == 0;  return 0; }
        if (lo4 == 9) { R[n] &= R[m];  return 0; }
        if (lo4 == 0xa) { R[n] ^= R[m];  return 0; }
        if (lo4 == 0xb) { R[n] |= R[m];  return 0; }
        if (lo4 == 0xc) { u32 x = R[n] ^ R[m]; c.t = !(x & 0xFF) || !(x & 0xFF00) || !(x & 0xFF0000) || !(x & 0xFF000000u);  return 0; }
        if (lo4 == 0xd) { R[n] = (R[m] << 16) | (R[n] >> 16);  return 0; }
        if (lo4 == 0xe) { c.macl = (R[n] & 0xFFFF) * (R[m] & 0xFFFF);  return 0; }
        if (lo4 == 0xf) { c.macl = (u32)((s32)s16(R[n]) * (s32)s16(R[m]));  return 0; }
        break;
    case 3: {
        u32 a = R[n], b = R[m]; unsigned long long p; long long v;
        if (lo4 == 0) { c.t = a == b;  return 0; }
        if (lo4 == 2) { c.t = a >= b;  return 0; }
        if (lo4 == 3) { c.t = (s32)a >= (s32)b;  return 0; }
        if (lo4 == 4) { div1(n, m);  return 0; }
        if (lo4 == 5) { p = (unsigned long long)a * b; c.mach = (u32)(p >> 32); c.macl = (u32)p;  return 0; }
        if (lo4 == 6) { c.t = a > b;  return 0; }
        if (lo4 == 7) { c.t = (s32)a > (s32)b;  return 0; }
        if (lo4 == 8) { R[n] = a - b;  return 0; }
        if (lo4 == 0xa) { long long w = (long long)a - b - c.t; R[n] = (u32)w; c.t = w < 0;  return 0; }
        if (lo4 == 0xb) { v = (long long)(s32)a - (s32)b; R[n] = (u32)v; c.t = v < -0x80000000LL || v > 0x7FFFFFFFLL;  return 0; }
        if (lo4 == 0xc) { R[n] = a + b;  return 0; }
        if (lo4 == 0xd) { p = (unsigned long long)((long long)(s32)a * (s32)b); c.mach = (u32)(p >> 32); c.macl = (u32)p;  return 0; }
        if (lo4 == 0xe) { unsigned long long w = (unsigned long long)a + b + c.t; R[n] = (u32)w; c.t = w > 0xFFFFFFFFull;  return 0; }
        if (lo4 == 0xf) { v = (long long)(s32)a + (s32)b; R[n] = (u32)v; c.t = v < -0x80000000LL || v > 0x7FFFFFFFLL;  return 0; }
        break;
    }
    case 4: {
        u32 x = R[n];
        if (lo4 == 0xc) { s32 sh = (s32)R[m]; R[n] = sh >= 0 ? (u32)((s32)x << (sh & 31)) : ((sh & 31) ? (u32)((s32)x >> ((-sh) & 31)) : ((s32)x < 0 ? 0xFFFFFFFFu : 0));  return 0; }
        if (lo4 == 0xd) { s32 sh = (s32)R[m]; R[n] = sh >= 0 ? x << (sh & 31) : ((sh & 31) ? x >> ((-sh) & 31) : 0);  return 0; }
        if (lo4 == 0xf) {
            long long a = s16(rd(R[n], 2)), b; unsigned long long acc;
            R[n] += 2; b = s16(rd(R[m], 2)); R[m] += 2;
            acc = ((unsigned long long)c.mach << 32 | c.macl) + (unsigned long long)(a * b);
            c.mach = (u32)(acc >> 32); c.macl = (u32)acc;  return 0;
        }
        if (lo8 == 0x00 || lo8 == 0x20) { c.t = x >> 31; R[n] = x << 1;  return 0; }
        if (lo8 == 0x01) { c.t = x & 1; R[n] = x >> 1;  return 0; }
        if (lo8 == 0x21) { c.t = x & 1; R[n] = (u32)((s32)x >> 1);  return 0; }
        if (lo8 == 0x04) { c.t = x >> 31; R[n] = (x << 1) | c.t;  return 0; }
        if (lo8 == 0x05) { c.t = x & 1; R[n] = (x >> 1) | (c.t << 31);  return 0; }
        if (lo8 == 0x24) { u32 t = x >> 31; R[n] = (x << 1) | c.t; c.t = t;  return 0; }
        if (lo8 == 0x25) { u32 t = x & 1; R[n] = (x >> 1) | (c.t << 31); c.t = t;  return 0; }
        if (lo8 == 0x08) { R[n] = x << 2;  return 0; }
        if (lo8 == 0x09) { R[n] = x >> 2;  return 0; }
        if (lo8 == 0x18) { R[n] = x << 8;  return 0; }
        if (lo8 == 0x19) { R[n] = x >> 8;  return 0; }
        if (lo8 == 0x28) { R[n] = x << 16;  return 0; }
        if (lo8 == 0x29) { R[n] = x >> 16;  return 0; }
        if (lo8 == 0x10) { R[n] = x - 1; c.t = R[n] == 0;  return 0; }
        if (lo8 == 0x11) { c.t = (s32)x >= 0;  return 0; }
        if (lo8 == 0x15) { c.t = (s32)x > 0;  return 0; }
        if (lo8 == 0x1b) { u32 v = rd(x, 1); c.t = v == 0; wr(x, 1, v | 0x80);  return 0; }
        if (lo8 == 0x0b) { c.pr = pc + 4; SLOT(x, 1); }
        if (lo8 == 0x2b) SLOT(x, 2);
        if (lo8 == 0x0a) { c.mach = x;  return 0; }
        if (lo8 == 0x1a) { c.macl = x;  return 0; }
        if (lo8 == 0x2a) { c.pr = x;  return 0; }
        if (lo8 == 0x5a) { c.fpul = x;  return 0; }
        if (lo8 == 0x6a) { sh4_set_fpscr(x);  return 0; }
        if ((lo8 & 0x8F) == 0x8E) { c.rbank[(lo8 >> 4) & 7] = x;  return 0; }      /* ldc Rm,Rn_BANK */
        if ((lo8 & 0x8F) == 0x83) { R[n] = x - 4; wr(R[n], 4, c.rbank[(lo8 >> 4) & 7]);  return 0; }   /* stc.l Rm_BANK,@-Rn */
        if ((lo8 & 0x8F) == 0x87) { c.rbank[(lo8 >> 4) & 7] = rd(x, 4); R[n] = x + 4;  return 0; }     /* ldc.l @Rm+,Rn_BANK */
        if (lo8 == 0x1e) { c.gbr = x;  return 0; }
        if (lo8 == 0x2e) { c.vbr = x;  return 0; }
        if (lo8 == 0x0e) { sh4_set_sr(x);  return 0; }
        if (lo8 == 0x02 || lo8 == 0x12 || lo8 == 0x22 || lo8 == 0x52 || lo8 == 0x62 || lo8 == 0x13 || lo8 == 0x23) {
            u32 v = lo8 == 0x02 ? c.mach : lo8 == 0x12 ? c.macl : lo8 == 0x22 ? c.pr : lo8 == 0x52 ? c.fpul : lo8 == 0x62 ? sh4_get_fpscr() : lo8 == 0x13 ? c.gbr : c.vbr;
            R[n] = x - 4; wr(R[n], 4, v);  return 0;
        }
        if (lo8 == 0x06 || lo8 == 0x16 || lo8 == 0x26 || lo8 == 0x56 || lo8 == 0x66 || lo8 == 0x17 || lo8 == 0x27) {
            u32 v = rd(x, 4); R[n] = x + 4;
            if (lo8 == 0x06) c.mach = v; else if (lo8 == 0x16) c.macl = v; else if (lo8 == 0x26) c.pr = v;
            else if (lo8 == 0x56) c.fpul = v; else if (lo8 == 0x66) sh4_set_fpscr(v); else if (lo8 == 0x27) c.vbr = v; else c.gbr = v;
             return 0;
        }
        break;
    }
    case 5: R[n] = rd(R[m] + lo4 * 4, 4);  return 0;
    case 6: {
        u32 v = R[m];
        if (lo4 == 0) { R[n] = (u32)s8(rd(v, 1));  return 0; }
        if (lo4 == 1) { R[n] = (u32)s16(rd(v, 2));  return 0; }
        if (lo4 == 2) { R[n] = rd(v, 4);  return 0; }
        if (lo4 == 3) { R[n] = v;  return 0; }
        if (lo4 >= 4 && lo4 <= 6) {
            int sz = lo4 == 4 ? 1 : lo4 == 5 ? 2 : 4; u32 x = rd(v, sz);
            if (n != m) R[m] = v + sz;
            R[n] = sz == 1 ? (u32)s8(x) : sz == 2 ? (u32)s16(x) : x;  return 0;
        }
        if (lo4 == 7) { R[n] = ~v;  return 0; }
        if (lo4 == 8) { R[n] = (v & 0xFFFF0000u) | ((v & 0xFF) << 8) | ((v >> 8) & 0xFF);  return 0; }
        if (lo4 == 9) { R[n] = (v << 16) | (v >> 16);  return 0; }
        if (lo4 == 0xa) { u32 t = v != 0 || c.t != 0; R[n] = -v - c.t; c.t = t;  return 0; }
        if (lo4 == 0xb) { R[n] = -v;  return 0; }
        if (lo4 == 0xc) { R[n] = v & 0xFF;  return 0; }
        if (lo4 == 0xd) { R[n] = v & 0xFFFF;  return 0; }
        if (lo4 == 0xe) { R[n] = (u32)s8(v);  return 0; }
        if (lo4 == 0xf) { R[n] = (u32)s16(v);  return 0; }
        break;
    }
    case 7: R[n] += (u32)s8(lo8);  return 0;
    case 8: {
        u32 d = lo4;
        if (n == 0) { wr(R[m] + d, 1, R[0]);  return 0; }
        if (n == 1) { wr(R[m] + d * 2, 2, R[0]);  return 0; }
        if (n == 4) { R[0] = (u32)s8(rd(R[m] + d, 1));  return 0; }
        if (n == 5) { R[0] = (u32)s16(rd(R[m] + d * 2, 2));  return 0; }
        if (n == 8) { c.t = R[0] == (u32)s8(lo8);  return 0; }
        if (n == 9 || n == 0xb || n == 0xd || n == 0xf) {
            int take = c.t == (u32)((n == 9 || n == 0xd) ? 1 : 0);
            u32 target = pc + 4 + (u32)(s8(lo8) * 2);
            if (in_slot) sh4_stop("branch in a delay slot", pc, op);
            if (n == 0xd || n == 0xf) { pd->t = target; pd->k = take ? 0 : -1; return 1; }
            if (take) sh4_go(target, 0);
            return 0;
        }
        break;
    }
    case 9: R[n] = (u32)s16(rd(pc + 4 + lo8 * 2, 2));  return 0;
    case 0xa: SLOT(pc + 4 + (u32)(s12(op) * 2), 0);
    case 0xb: c.pr = pc + 4; SLOT(pc + 4 + (u32)(s12(op) * 2), 1);
    case 0xc: {
        u32 g = c.gbr, a, v;
        if (n == 0) { wr(g + lo8, 1, R[0]);  return 0; }
        if (n == 1) { wr(g + lo8 * 2, 2, R[0]);  return 0; }
        if (n == 2) { wr(g + lo8 * 4, 4, R[0]);  return 0; }
        if (n == 3) sh4_stop("trapa", pc, op);
        if (n == 4) { R[0] = (u32)s8(rd(g + lo8, 1));  return 0; }
        if (n == 5) { R[0] = (u32)s16(rd(g + lo8 * 2, 2));  return 0; }
        if (n == 6) { R[0] = rd(g + lo8 * 4, 4);  return 0; }
        if (n == 7) { R[0] = (pc & ~3u) + 4 + lo8 * 4;  return 0; }
        if (n == 8) { c.t = (R[0] & lo8) == 0;  return 0; }
        if (n == 9) { R[0] &= lo8;  return 0; }
        if (n == 0xa) { R[0] ^= lo8;  return 0; }
        if (n == 0xb) { R[0] |= lo8;  return 0; }
        a = g + R[0]; v = rd(a, 1);
        if (n == 0xc) { c.t = (v & lo8) == 0;  return 0; }
        if (n == 0xd) { wr(a, 1, v & lo8);  return 0; }
        if (n == 0xe) { wr(a, 1, v ^ lo8);  return 0; }
        if (n == 0xf) { wr(a, 1, v | lo8);  return 0; }
        break;
    }
    case 0xd: R[n] = rd(((pc & ~3u) + 4 + lo8 * 4), 4);  return 0;
    case 0xe: R[n] = (u32)s8(lo8);  return 0;
    case 0xf: fpu(op, n, m, lo4);  return 0;
    }
    sh4_stop("unknown instruction", pc, op);
    return 0;
}



#endif
