/* Apple silicon floating-point rules for guest interrupts and host calls. */
extern volatile int port_host_depth;
void hw_deliver(void);

static unsigned read_fpcr(void)
{
    unsigned long value;
    __asm__ volatile("mrs %0, fpcr" : "=r"(value));
    return (unsigned)value;
}

static void write_fpcr(unsigned value)
{
    __asm__ volatile("msr fpcr, %0" :: "r"((unsigned long)value) : "memory");
}

unsigned port_game_fp_enter(void)
{
    unsigned was = read_fpcr();
    /* RMode = 11 (toward zero), FZ = 1. Keep the other control bits. */
    write_fpcr(was | (3u << 22) | (1u << 24));
    return was;
}

void port_game_fp_leave(unsigned was)
{
    write_fpcr(was);
}

unsigned port_host_fp_enter(void)
{
    unsigned game = read_fpcr();
    port_host_depth++;
    write_fpcr(0);
    return game;
}

void port_host_fp_leave(unsigned game)
{
    write_fpcr(game);
    if (--port_host_depth == 0)
        hw_deliver();
}
