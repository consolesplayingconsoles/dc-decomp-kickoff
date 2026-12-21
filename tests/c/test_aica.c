/* test_aica.c: template/port/runtime/aica.c, the sound chip's channels. Run with the other C tests: make -C tests/c.

    loop       a looping 16-bit PCM channel goes back to the loop start when it reaches the loop end: the sample at the
               loop end is not played. Played, it is one sample of whatever follows the sound in sound RAM, heard as a click
               on every pass, and the loop is one sample longer than the game set it
    one-shot   a channel that does not loop still plays up to its end and stops */
#include <string.h>

#include "check.h"
#include "aica.c"

#define SOUND 0x1000u /* where the test's samples sit in sound RAM */

static void start(int looping, uint16_t loop_start, uint16_t loop_end)
{
    memset(ch, 0, sizeof ch);
    set_reg16(0 * 4, (uint16_t)((looping ? 1u << 9 : 0) | 0)); /* 16-bit PCM, sound address bits 16-22 = 0 */
    set_reg16(1 * 4, SOUND);
    set_reg16(2 * 4, loop_start);
    set_reg16(3 * 4, loop_end);
    set_reg16(6 * 4, 0); /* octave 0, no fine pitch: one sample a call */
    key_on(0);
}

int main(void)
{
    console_map(0xA0700000u, 0x10000);
    console_map(0xA0800000u, 0x200000);
    int16_t *pcm = (int16_t *)(RAM + SOUND);
    pcm[0] = 100; pcm[1] = 200; pcm[2] = 300; pcm[3] = 400;
    pcm[4] = 9999; /* the sample at the loop end: not part of the sound */
    int32_t l = 0, r = 0;

    start(1, 0, 4);
    int played_end = 0;
    uint32_t at[8];
    for (int i = 0; i < 8; i++) {
        render_channel(0, &l, &r);
        at[i] = ch[0].cur;
        if (ch[0].sample == 9999)
            played_end = 1;
    }
    CHECK(!played_end, "loop: the sample at the loop end is not played");
    CHECK(at[0] == 1 && at[1] == 2 && at[2] == 3 && at[3] == 0 && at[4] == 1,
          "loop: after sample 3 the channel is back at the loop start, got %u %u %u %u %u", at[0], at[1], at[2], at[3], at[4]);
    CHECK(at[7] == 0, "loop: every pass is four samples long, got sample %u after 8", at[7]);
    CHECK(ch[0].playing, "loop: the channel goes on playing");

    start(0, 0, 4);
    for (int i = 0; i < 4; i++)
        render_channel(0, &l, &r);
    CHECK(ch[0].playing && ch[0].cur == 4, "one-shot: still playing at its end, at sample %u", ch[0].cur);
    render_channel(0, &l, &r);
    CHECK(!ch[0].playing, "one-shot: stopped once past its end");
    return check_done("test_aica");
}
