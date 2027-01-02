/* A file handle fits in a console word even when the host table lives above 4 GiB.
   File names, sector data and output words are in guest memory. */
#include "files.c"
#include "check.h"

int main(void)
{
    uint32_t name = 0x8c000020, buf = name + 64, pos = buf + 2048;
    console_map(name, 4096);
    char path[] = "build/sector.XXXXXX";
    int fd = mkstemp(path);
    if (fd < 0) return 2;
    int ready = write(fd, "abc", 3) == 3;
    close(fd);
    if (!ready) {
        unlink(path);
        return 2;
    }
    port_data_dir = "build";
    strcpy((char *)guest_addr(name), path);
    uint32_t h = adxf_open(name, 0);
    unlink(path);
    CHECK(h && adxf_get_fsize_byte(h) == 3, "the returned handle identifies the open file");
    memset((void *)guest_addr(buf), 1, 2048);
    CHECK(adxf_read_nw32(h, 1, buf) == 1, "read one sector");
    CHECK(!memcmp((void *)guest_addr(buf), "abc", 4) && !*(uint8_t *)guest_addr(buf + 2047),
          "the short sector reaches guest RAM with zero padding");
    *(int *)guest_addr(pos) = -1;
    CHECK(adxf_get_num_req_sct(h, pos) == 1 && !*(int *)guest_addr(pos), "first requested sector was zero");
    CHECK(!handle(0) && !handle(h + 1), "null and unaligned handles are invalid");
    adxf_close(h);
    CHECK(!handle(h), "a closed handle is invalid");
    return check_done("test_files");
}
