# The C tests: one test_<file>.c per file of the port's runtime (template/port/runtime, shared by every target, and
# template/port/linux-x86-64, that target's own), built against that file and run; a test
# exits nonzero when a check fails. On the Mac, with Xcode's command-line tools and SDL 3 (brew install sdl3):
#
#   make -C tests/c
#
# On Linux (or in the port image, template/port/linux-x86-64/Dockerfile) the same command; Xvfb gives the OpenGL tests a screen there.

MAC_PORT := ../../template/port/macos-arm64
RUNTIME := ../../template/port/runtime
TARGET  := ../../template/port/linux-x86-64
BUILD   := build
SDL     := $(shell pkg-config --cflags --libs sdl3)
MEMORY_PORT := $(TARGET)
BASE    = -O1 -g -I. -I$(RUNTIME) -I$(MEMORY_PORT) -I$(TARGET) -I$(RUNTIME)/../third_party/sa_numeric -DPORT_NAME='"test"' -DPORT_TITLE='"test"'
CFLAGS  = $(BASE) -DPORT_ASPECT_W=4 -DPORT_ASPECT_H=3      # PORT_WIDESCREEN=0: the console's 4:3
WFLAGS  = $(BASE) -DPORT_ASPECT_W=16 -DPORT_ASPECT_H=9     # PORT_WIDESCREEN=1: 16:9

ifeq ($(shell uname -s),Darwin)
CC      := cc
ifeq ($(shell uname -m),arm64)
# Link the mapper with normal page zero, just as in the Mac port.
MEMORY_PORT := $(MAC_PORT)
LDMAP   := $(MAC_PORT)/mac_memory.c
MAPDEPS := $(MAC_PORT)/mac_memory.c $(MAC_PORT)/mac_memory.h
else
LDMAP   := -Wl,-pagezero_size,0x1000
endif
GL      := -framework OpenGL
RUN     :=
else
CC      := clang-16
# The Linux port links without PIE so the pad record fits in a console word.
PLATFORM_LDFLAGS := -no-pie
GL      := -lGL
RUN     := xvfb-run -a -s "-screen 0 1280x960x24"
endif

TESTS := $(BUILD)/test_draw $(BUILD)/test_boot $(BUILD)/test_system $(BUILD)/test_bios $(BUILD)/test_vmu $(BUILD)/test_nlib \
         $(BUILD)/test_hw $(BUILD)/test_platform $(BUILD)/test_platform_nonlib $(BUILD)/test_pvr $(BUILD)/test_wide $(BUILD)/test_nlib_wide $(BUILD)/test_aica \
         $(BUILD)/test_sh4 $(BUILD)/test_sh4_interrupt $(BUILD)/test_shift $(BUILD)/test_hw_fp $(BUILD)/test_interp $(BUILD)/test_files $(BUILD)/test_game \
         $(BUILD)/test_shim $(BUILD)/test_adx $(BUILD)/test_port_memory

ifneq ($(MAPDEPS),)
TESTS += $(BUILD)/test_mac_memory $(BUILD)/test_mac_fp
endif

.PHONY: test clean
test: $(TESTS)
	@status=0; for t in $(TESTS); do $(RUN) ./$$t || status=1; done; exit $$status

$(TESTS): $(RUNTIME)/port.h $(MEMORY_PORT)/guest_memory.h $(MEMORY_PORT)/port_cpu.h $(MAPDEPS)
$(BUILD)/test_port_memory: test_port_memory.c check.h fixture_port/guest_memory.h | $(BUILD)
	$(CC) -Ifixture_port $(CFLAGS) -o $@ $<

$(BUILD)/test_interp: $(RUNTIME)/interp.h
$(BUILD)/test_files: $(RUNTIME)/files.c
$(BUILD)/test_game: $(RUNTIME)/game.c
$(BUILD)/test_shim: $(RUNTIME)/shim.c
$(BUILD)/test_adx: $(RUNTIME)/adx.c $(RUNTIME)/sound.h

$(BUILD)/test_mac_fp: $(MAC_PORT)/mac_fp.c

$(BUILD)/test_mac_memory: test_mac_memory.c check.h $(MAC_PORT)/mac_memory.c $(MAC_PORT)/mac_memory.h | $(BUILD)
	$(CC) $(CFLAGS) -I$(MAC_PORT) -o $@ $< $(MAC_PORT)/mac_memory.c

$(BUILD)/test_draw: test_draw.c test_draw_game.h check.h $(TARGET)/draw.c $(RUNTIME)/render.h | $(BUILD)
	$(CC) $(CFLAGS) -include test_draw_game.h -o $@ test_draw.c $(TARGET)/draw.c $(SDL) $(GL) -lm $(LDMAP)

$(BUILD)/test_sh4: test_sh4.c check.h $(RUNTIME)/sh4.c $(RUNTIME)/sh4_exec.h $(RUNTIME)/interp.h $(RUNTIME)/port.h | $(BUILD)
	$(CC) $(CFLAGS) -o $@ test_sh4.c $(RUNTIME)/sh4.c -lm $(LDMAP)

$(BUILD)/test_sh4_interrupt: test_sh4_interrupt.c check.h $(RUNTIME)/sh4.c $(RUNTIME)/sh4_exec.h $(RUNTIME)/interp.h $(RUNTIME)/port.h | $(BUILD)
	$(CC) $(CFLAGS) -o $@ test_sh4_interrupt.c -lm $(LDMAP)

# the renderer's widescreen rules, built at 16:9; and the NAOMI library's projections at 16:9 (test_nlib.c again)
$(BUILD)/test_wide: test_wide.c test_draw_game.h check.h $(TARGET)/draw.c $(RUNTIME)/render.h | $(BUILD)
	$(CC) $(WFLAGS) -o $@ test_wide.c $(SDL) $(GL) -lm $(LDMAP)

$(BUILD)/test_nlib_wide: test_nlib.c test_nlib_game.h check.h $(RUNTIME)/nlib.c | $(BUILD)
	$(CC) $(WFLAGS) -o $@ test_nlib.c -lm $(LDMAP)

$(BUILD)/test_boot: test_boot.c test_boot_game.h check.h $(RUNTIME)/boot.c | $(BUILD)
	$(CC) $(CFLAGS) -include test_boot_game.h -o $@ test_boot.c $(RUNTIME)/boot.c $(LDMAP)

$(BUILD)/test_platform: test_platform.c test_platform_game.h check.h $(TARGET)/platform.c | $(BUILD)
	$(CC) $(CFLAGS) $(PLATFORM_LDFLAGS) -o $@ test_platform.c $(SDL) $(GL) -lm $(LDMAP)

# platform.c without nlib.c: a game without the NAOMI library
$(BUILD)/test_platform_nonlib: test_platform_nonlib.c test_platform_nonlib_game.h check.h $(TARGET)/platform.c | $(BUILD)
	$(CC) $(CFLAGS) -o $@ test_platform_nonlib.c $(SDL) $(GL) -lm $(LDMAP)

$(BUILD)/test_pvr: test_pvr.c test_platform_game.h check.h $(RUNTIME)/pvr.c | $(BUILD)
	$(CC) $(CFLAGS) -o $@ test_pvr.c $(SDL) $(GL) -lm $(LDMAP)

# the tests that include their runtime file whole (to reach its static functions) build from the test alone
$(BUILD)/test_%: test_%.c check.h | $(BUILD)
	$(CC) $(CFLAGS) -o $@ $< -lm $(LDMAP)

$(BUILD):
	mkdir -p $@

clean:
	rm -rf $(BUILD)
