/* Use the same reservations for anonymous test pages and the runner's RAM. */
#ifndef PORT_GUEST_MEMORY_H
#define PORT_GUEST_MEMORY_H
#include "mac_memory.h"

static inline void *guest_map_zero(uint32_t address, size_t size)
{
    return mac_map_guest(address, size, -1);
}
#endif
