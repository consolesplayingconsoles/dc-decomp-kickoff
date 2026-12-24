/* Intrinsics take console addresses. Their buffers may be in different host banks. */
#include "check.h"
#include "shim.c"

int port_sr;
void port_imask_lowered(void) {}
unsigned int interp_get_gbr(void) { return 0; }
void interp_set_gbr(unsigned int v) {}
void hw_sq_flush(uint32_t a) {}
float *interp_xf(void) { static float m[16]; return m; }
void port_unimplemented(const char *name, uint32_t addr) { abort(); }

int main(void)
{
    uint32_t a = 0x20001000, b = 0x8c001000;
    console_map(a, 64);
    console_map(b, 64);
    CHECK(port_tas(a) && !port_tas(a), "test and set touches the same guest byte");
    strcpy((char *)guest_addr(a), "abc");
    CHECK(port_strcpy(b, a) == b && !strcmp((char *)guest_addr(b), "abc"), "copy returns the guest address");
    float *m = (float *)guest_addr(a), *out = (float *)guest_addr(b);
    for (int i = 0; i < 16; i++) m[i] = i % 5 == 0;
    port_ld_ext(a);
    port_st_ext(b);
    CHECK(!memcmp(m, out, 64), "matrix crosses banks unchanged");
    port_fast_fpu = 1;
    port_ftrv(a, b + 16);
    CHECK(port_fipr(a, b + 16) == 1, "identity transform and dot product read guest vectors");
    port_fsca(0, b, b + 4);
    CHECK(out[0] == 0 && out[1] == 1, "sine and cosine written to guest memory");
    return check_done("test_shim");
}

/* Only the fast arithmetic path runs in this test. */
float sa_fipr(const float a[4], const float b[4]) { abort(); }
void sa_ftrv(const float m[16], const float v[4], float out[4]) { abort(); }
void sa_fsca(uint32_t angle, float out[2]) { abort(); }
