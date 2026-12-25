# macOS on Apple silicon

This is the memory layer of a native port. The game compiler, entry point and display are still to come. The Linux build's directory listing can see this folder, but its compiler cannot build a Mac program.

## Console addresses

A normal 64-bit Mac executable reserves the lowest 4 GiB. Keep a console pointer as a 32-bit word in game memory. At each host access, use `guest_addr` from [mac_memory.h](mac_memory.h). Adding a multiple of 4 GiB preserves the low word. The upper half of the console address space uses a separate bank to avoid the shared cache. Both the runtime and any compiler pass that rewrites loads and stores must use the same mapping. This conversion applies only to guest addresses. A native function pointer needs a separate dispatch table.

## Mapping RAM

Call `mac_map_guest(address, size, fd)` from [mac_memory.c](mac_memory.c) during single-threaded startup. Use page-aligned guest addresses and sizes within one bank. Get the page size with `getpagesize()`. The function reserves the exact host range with Mach before using a fixed file mapping. On a collision it returns `MAP_FAILED` with `errno` set to `EEXIST`. Stop startup if a required range cannot be reserved.

For shared RAM, create a temporary file, size it with `ftruncate`, then pass the same descriptor for every mirror. Each view starts at file offset zero. Close the file after mapping. Pass -1 for independent zero-filled windows. Release successful mappings with `munmap`.

## Check on Apple silicon

From the kickoff checkout, with Xcode Command Line Tools installed, run

```sh
make -C tests/c TESTS=build/test_mac_memory
```

The test uses the normal page-zero size. It checks bank boundaries, pointer round trips, shared writes, collisions and cleanup after a failed mapping. It needs no game files.
