/* SHC's built-in functions, for CodeWarrior: each one over CodeWarrior's own, or as the one instruction it stands for.
   The tools that run CodeWarrior give it this file before the source (-prefix), so C that calls SHC's built-ins by
   SHC's names compiles and links under either compiler. A declaration of one that follows in the source is allowed.
   CodeWarrior's own square root, absolute value and reciprocal root work in the register they are given, so each is
   given a copy: on the argument itself it overwrites the value the caller goes on to use. */
#ifndef CW_BUILTINS_H
#define CW_BUILTINS_H
#if __MWERKS__ >= 0x2300
static inline float _builtin_sqrtf(float x) { float t = x; return __sqrtf(t); }
#else
static inline float _builtin_sqrtf(float x) { float t = x; return __fsqrt(t); }
#endif
static inline float _builtin_fabsf(float x) { float t = x; return __fabs(t); }
static inline float _builtin_fsrra(float x) { float t = x; return __fsrra(t); }
static inline float _builtin_fipr(float *a, float *b) { return __fipr(a, b); }
static inline void _builtin_ftrv(float *a, float *b) { __ftrv(a, b); }
/* the sixteen XF registers loaded one by one, in a function of its own compiled without optimization: the R9
   compiler sees no later use of the registers and drops the loads, its own __ld_ext's and these alike */
#pragma optimization_level 0
static void _builtin_ld_ext(float (*m)[4]) { register float *p = (float *)m; asm { FRCHG
 FMOV.S @p+,FR0
 FMOV.S @p+,FR1
 FMOV.S @p+,FR2
 FMOV.S @p+,FR3
 FMOV.S @p+,FR4
 FMOV.S @p+,FR5
 FMOV.S @p+,FR6
 FMOV.S @p+,FR7
 FMOV.S @p+,FR8
 FMOV.S @p+,FR9
 FMOV.S @p+,FR10
 FMOV.S @p+,FR11
 FMOV.S @p+,FR12
 FMOV.S @p+,FR13
 FMOV.S @p+,FR14
 FMOV.S @p+,FR15
 FRCHG }; }
#pragma optimization_level reset
/* the sixteen XF registers stored one by one: the R9 compiler's own __st_ext stores FR3 twice and never FR1 */
static inline void _builtin_st_ext(float (*m)[4]) { register float *p = (float *)m + 16; asm { FRCHG
 FMOV.S FR15,@-p
 FMOV.S FR14,@-p
 FMOV.S FR13,@-p
 FMOV.S FR12,@-p
 FMOV.S FR11,@-p
 FMOV.S FR10,@-p
 FMOV.S FR9,@-p
 FMOV.S FR8,@-p
 FMOV.S FR7,@-p
 FMOV.S FR6,@-p
 FMOV.S FR5,@-p
 FMOV.S FR4,@-p
 FMOV.S FR3,@-p
 FMOV.S FR2,@-p
 FMOV.S FR1,@-p
 FMOV.S FR0,@-p
 FRCHG }; }
static inline void _builtin_fsca(long a, float *s, float *c) { __fsca(a, s, c); }
static inline int _builtin_get_fpscr(void) { return __get_fpscr(); }
static inline void _builtin_set_fpscr(int v) { __set_fpscr(v); }
static inline void _builtin_prefetch(void *p) { register void *q = p; asm { PREF @q }; }
static inline int _builtin_tas(char *p) { register char *q = p; register int r = 0; asm { TAS.B @q
 MOVT r }; return r; }
static inline int _builtin_get_cr(void) { register int s = 0; asm { STC SR, s }; return s; }
static inline void _builtin_set_cr(int v) { register int s = v; asm { LDC s, SR }; }
static inline int _builtin_get_gbr(void) { register int g = 0; asm { STC GBR, g }; return g; }
static inline int _builtin_get_imask(void) { register unsigned int s = 0; asm { STC SR, s }; return (s >> 4) & 0x0f; }
static inline void _builtin_set_imask(int l) { register unsigned int s = 0; asm { STC SR, s }; s = (s & 0xffffff0f) | ((l & 0x0f) << 4); asm { LDC s, SR }; }
#define _builtin_trapa(n) do { asm { TRAPA n }; } while (0)
#endif
