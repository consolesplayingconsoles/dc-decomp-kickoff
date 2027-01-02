/* A stub can return an integer in w0 and a float in s0. Transfer the
   float at the call site so another call cannot overwrite it. */
#ifndef PORT_CPU_H
#define PORT_CPU_H
#define PORT_READ_FR0(value) __asm__ volatile("str s0, %0" : "=m"(value))
#define PORT_RETURN_FR0(value) __asm__ volatile("ldr s0, %0" :: "m"(value) : "v0")
#endif
