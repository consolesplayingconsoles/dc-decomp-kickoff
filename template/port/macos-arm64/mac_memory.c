/* Reserve the translated range before installing any shared RAM view.
   An mmap hint may relocate the view and MAP_FIXED alone can evict a
   mapping that belongs to the host. */
#include "mac_memory.h"
#include <errno.h>
#include <mach/mach.h>
#include <mach/mach_vm.h>
#include <sys/mman.h>
#include <unistd.h>

void *mac_map_guest(uint32_t addr, size_t size, int fd)
{
    size_t page = (size_t)getpagesize();
    size_t remaining = 0x80000000u - (addr & 0x7fffffffu);
    if (!size || size > remaining || addr % page || size % page) {
        errno = EINVAL;
        return MAP_FAILED;
    }
    mach_vm_address_t base = guest_addr(addr);
    kern_return_t kr = mach_vm_allocate(mach_task_self(), &base, size, VM_FLAGS_FIXED);
    if (kr != KERN_SUCCESS) {
        errno = kr == KERN_NO_SPACE ? EEXIST : ENOMEM;
        return MAP_FAILED;
    }
    if (fd == -1) return (void *)base;
    void *view = mmap((void *)base, size, PROT_READ | PROT_WRITE, MAP_FIXED | MAP_SHARED, fd, 0);
    if (view == MAP_FAILED) {
        int error = errno;
        mach_vm_deallocate(mach_task_self(), base, size);
        errno = error;
    }
    return view;
}
