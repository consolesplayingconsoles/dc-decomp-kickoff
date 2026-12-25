/* The player reports time through console pointers, including optional null outputs. */
#include "check.h"
#include "adx.c"

void sound_lock(void) {}
void sound_unlock(void) {}
struct voice *sound_voice_alloc(void) { return NULL; }
int port_data_path(const char *name, char *out, size_t size) { return 0; }
int port_afs_entry(int id, int file, const char **path, uint32_t *offset, uint32_t *size) { return 0; }

int main(void)
{
    uint32_t addr = 0x8c010000;
    console_map(addr, 8);
    int32_t *time = (int32_t *)guest_addr(addr);
    time[0] = time[1] = -1;
    adxt_get_time(0, addr, addr + 4);
    CHECK(time[0] == 0 && time[1] == 44100, "default count and time scale in RAM");
    adxt_get_time(0, 0, 0);
    return check_done("test_adx");
}
