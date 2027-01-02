/* A peripheral record lives in mapped RAM but its address stays a console word. */
#include "check.h"
#define GAME_H
#define GAME_SYINTINIT_ARG1 0x8cff1010u
#define GAME_SYINTINIT_ARG2 0x8cff1014u
#include "game.c"

void syIntInit(int a, int b) { CHECK(a == 7 && b == 9, "interrupt arguments read from RAM"); }
int hw_mmu_add(uint32_t phys, uint32_t virt, int size) { (void)phys; (void)virt; (void)size; return 0; }
int hw_mmu_delete(int entry) { (void)entry; return 0; }
int sySqInit(void) { return 0; }
void syTmrInit(void) {}
int syChainInit(void) { return 0; }

int main(void)
{
    console_map(0x8cff1000u, 256);
    CHECK(kdGetDeviceInfo(1) == 0x0cff1040, "return the console mirror");
    CHECK(*(uint32_t *)guest_addr(0x8cff1040) == 0x01000000, "write the controller type in RAM");
    *(uint32_t *)guest_addr(GAME_SYINTINIT_ARG1) = 7;
    *(uint32_t *)guest_addr(GAME_SYINTINIT_ARG2) = 9;
    syHwInit();
    return check_done("test_game");
}
