/* The interpreter keeps both possible results, eax and xmm0. */
#ifndef PORT_CPU_H
#define PORT_CPU_H
#define PORT_READ_FR0(value) __asm__ volatile("movss %%xmm0, %0" : "=m"(value))
#define PORT_RETURN_FR0(value) __asm__ volatile("movss %0, %%xmm0" :: "m"(value) : "xmm0")
#endif
