/* test_shift.c: template/port/runtime/shift.h, the SH-4 shift by a register for the C the port compiles.
   Run with the other C tests: make -C tests/c.

   The SH-4 takes the direction from the sign of the count and the distance from its low five bits; a negative count whose
   low five bits are 0 shifts everything out. The game C was written for that (0x8000 << -n picks a bit from the left).

    left      a count of 0 or more shifts left by its low five bits
    right     a negative count shifts right: port_shad brings the sign in, port_shld zeros
    all out   -32: port_shad leaves the sign, port_shld leaves 0 */
#include "check.h"
#include "shift.h"

int main(void)
{
    volatile int n;     /* a count the compiler does not know */
    int i;

    n = 3;
    CHECK(port_shad(5, n) == 40, "shad 5 by 3: 40, not %d", port_shad(5, n));
    CHECK(port_shld(5, n) == 40, "shld 5 by 3: 40, not %u", port_shld(5, n));
    n = 0;
    CHECK(port_shad(-5, n) == -5, "shad by 0 changes nothing");
    CHECK(port_shld(0x80000001u, n) == 0x80000001u, "shld by 0 changes nothing");
    n = 32;
    CHECK(port_shad(5, n) == 5, "shad by 32: the low five bits are 0, nothing changes");
    CHECK(port_shld(5, n) == 5, "shld by 32: the low five bits are 0, nothing changes");
    n = 31;
    CHECK(port_shld(1, n) == 0x80000000u, "shld 1 by 31: the top bit");
    n = -3;
    CHECK(port_shad(-40, n) == -5, "shad -40 by -3: -5, not %d", port_shad(-40, n));
    CHECK(port_shld(0x80000000u, n) == 0x10000000u, "shld by -3 brings zeros in");
    n = -32;
    CHECK(port_shad(-40, n) == -1, "shad of a negative by -32: the sign, -1");
    CHECK(port_shad(40, n) == 0, "shad of a positive by -32: 0");
    CHECK(port_shld(0x80000000u, n) == 0, "shld by -32: 0");
    n = -35;
    CHECK(port_shad(40, n) == 5, "shad by -35: the low five bits say 3");
    for (i = 0; i < 16; i++) {
        n = -i;
        CHECK(port_shad(0x8000, n) == 0x8000 >> i, "0x8000 by -%d: bit %d", i, 15 - i);
    }
    return check_done("test_shift");
}
