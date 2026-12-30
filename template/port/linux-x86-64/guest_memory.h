/* The runner maps console memory at its original addresses. */
#ifndef PORT_GUEST_MEMORY_H
#define PORT_GUEST_MEMORY_H
#include <stdint.h>
#include <sys/mman.h>

static inline uintptr_t guest_addr(uint32_t address)
{
    return address;
}

static inline void *guest_map_zero(uint32_t address, size_t size)
{
    return mmap((void *)guest_addr(address), size, PROT_READ | PROT_WRITE,
                MAP_PRIVATE | MAP_ANON | MAP_FIXED, -1, 0);
}
#endif
