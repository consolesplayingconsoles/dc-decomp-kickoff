# macOS on Apple silicon

This folder provides guest memory, floating-point hooks and interpreter support. The game compiler, entry point and display are still to come.

## Console addresses

A normal 64-bit Mac executable reserves the lowest 4 GiB. Keep a console pointer as a 32-bit word in game memory. The shared runtime uses `guest_addr` from [mac_memory.h](mac_memory.h) through [port.h](../runtime/port.h). Adding a multiple of 4 GiB preserves the low word. The upper half of the console address space uses a separate bank to avoid the shared cache. Both the runtime and any compiler pass that rewrites loads and stores must use the same mapping. This conversion applies only to guest addresses. A native function pointer needs a separate dispatch table.

## Mapping RAM

Call `mac_map_guest(address, size, fd)` from [mac_memory.c](mac_memory.c) during single-threaded startup. Use page-aligned guest addresses and sizes within one bank. Get the page size with `getpagesize()`. The function reserves the exact host range with Mach before using a fixed file mapping. On a collision it returns `MAP_FAILED` with `errno` set to `EEXIST`. Stop startup if a required range cannot be reserved.

For shared RAM, create a temporary file, size it with `ftruncate`, then pass the same descriptor for every mirror. Each view starts at file offset zero. Close the file after mapping. Pass -1 for independent zero-filled windows. Release successful mappings with `munmap`.

## Interpreter and floating-point rules

Put this folder on the compiler's include path and link `mac_memory.c` and `mac_fp.c` with the runtime.
The interpreter can call a function whose result type is unknown. [port_cpu.h](port_cpu.h) transfers the float
result between the host's `s0` and the guest's `fr0` while the integer result travels through `w0`.
The same mapping used by the interpreter lets ahead-of-time translations check the original code bytes in guest RAM.

[mac_fp.c](mac_fp.c) saves the floating-point control register (FPCR) on entry to a game interrupt.
It follows the runtime's interrupt convention of rounding toward zero and flushing subnormals to zero.
Host calls use round-to-nearest with subnormals enabled. The outermost host call restores the previous
FPCR before delivering pending interrupts. These tests establish the hook behavior only. The runner's
startup settings still need validation with games.

## Check on Apple silicon

From the kickoff checkout, with Xcode Command Line Tools installed, run

```sh
make -C tests/c TESTS=build/test_mac_memory
```

The test uses the normal page-zero size. It checks bank boundaries, pointer round trips, shared writes, collisions and cleanup after a failed mapping. It needs no game files.

Check the interpreter, native calls, floating-point control and interrupt handling with synthetic inputs.

```sh
make -C tests/c TESTS="build/test_mac_fp build/test_sh4 build/test_sh4_interrupt build/test_hw_fp"
python3 -m unittest tests.test_port_xlate
```

The full C suite also builds the two Linux platform tests, which require x86.
