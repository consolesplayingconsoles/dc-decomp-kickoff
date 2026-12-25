/* Translate guest pointers only at the point of host access. The low
   word of a host address is always the original guest address. */
#ifndef PORT_MAC_MEMORY_H
#define PORT_MAC_MEMORY_H
#include <stddef.h>
#include <stdint.h>

static inline uintptr_t guest_addr(uint32_t addr)
{
    /* Leave the first 4 GiB reserved. Move the upper half past dyld's
       shared cache without changing the address stored by the game. */
    uintptr_t bank = (addr & 0x80000000u) ? UINT64_C(0x300000000) : UINT64_C(0x100000000);
    return bank + addr;
}

/* Return the exact address or MAP_FAILED with errno set. Pass -1 for
   zero-filled memory or a file descriptor for a shared view at offset 0.
   The caller sizes the file before mapping and calls munmap on success. */
void *mac_map_guest(uint32_t addr, size_t size, int fd);
#endif
