/* The build selects the port for both runtime access and test setup.
   A synthetic port on the same host detects host-specific shortcuts. */
#include <stdint.h>
#include <stddef.h>
static uint32_t mapped_page;
static size_t mapped_size;
#include "check.h"

int main(void)
{
    size_t page = (size_t)getpagesize();
    CHECK(guest_addr(0x20000000u) == 0x20010000u, "use the selected port's address translation");
    console_map(0x20000001u, page);
    CHECK(mapped_page == 0x20000000u, "give the selected mapper the aligned console address");
    CHECK(mapped_size == 2 * page, "include the partial second page");
    return check_done("port_memory");
}
