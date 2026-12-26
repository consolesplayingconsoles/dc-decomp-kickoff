/* shift.h: the SH-4 shift by a register (shad, shld), for the shifts by a variable in the game C. The count is signed: 0 or
   more shifts left by its low five bits, a negative one shifts right, and a negative one whose low five bits are 0 shifts
   everything out. tools/A-port/shifts.py turns each such shift into a call to one of these. */
static __inline__ int port_shad(int y, int n)
{
    if (n >= 0)
        return (int)((unsigned int)y << (n & 31));
    return y >> ((n & 31) ? 32 - (n & 31) : 31);
}

static __inline__ unsigned int port_shld(unsigned int y, int n)
{
    if (n >= 0)
        return y << (n & 31);
    return (n & 31) ? y >> (32 - (n & 31)) : 0;
}
