/* A synthetic port records the mapping request without touching host memory. */
#ifndef FIXTURE_GUEST_MEMORY_H
#define FIXTURE_GUEST_MEMORY_H
#include <stdint.h>
#include <stddef.h>

static inline uintptr_t guest_addr(uint32_t address)
{
    return (uintptr_t)address + 0x10000u;
}

static inline void *guest_map_zero(uint32_t address, size_t size)
{
    mapped_page = address;
    mapped_size = size;
    return (void *)guest_addr(address);
}
#endif
