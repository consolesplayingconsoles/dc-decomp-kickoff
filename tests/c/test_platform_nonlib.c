/* test_platform_nonlib.c: template/port/runtime/platform.c in a game without the NAOMI library, so without nlib.c.
   Run with the other C tests: make -C tests/c.

   port/README.md says such a game removes nlib.c. platform.c's frame end called nlib.c's port_models_frame_end and set its
   port_dump_models on F12, so the program no longer linked; and it read the word at GAME_NL_LIST_PTRS every frame, address 0
   in such a game.

    links      platform.c links with no port_models_frame_end and no port_dump_models (this file gives neither)
    frame end  port_frame_end runs a frame with GAME_NL_LIST_PTRS 0: it reads nothing at address 0 and counts the frame */
#include "check.h"
#include "test_platform_nonlib_game.h"
#include "platform.c"

/* what platform.c takes from the rest of the runtime, nlib.c's left out */
volatile int port_host_depth;
void hw_deliver(void) {}
void port_mix(int16_t *out, int frames) { (void)out; (void)frames; }
unsigned long aica_key_ons(void) { return 0; }
uint32_t aica_arm_pc(void) { return 0; }
int aica_arm_running(void) { return 0; }
void port_render_init(void) {}
void port_render_frame(int w, int h) { (void)w; (void)h; }
void port_boot_step(void) {}
int port_dump_polys;
void port_vmu_deliver(void) {}

int main(void)
{
    unsigned long before = port_frames;
    port_frame_end();
    CHECK(port_frames == before + 1, "frame end: one frame counted, got %lu after %lu", port_frames, before);
    return check_done("test_platform_nonlib");
}
