# Katana SDK releases: what exists, what to search for

Used in step 1 (Decomp project setup): which SDK to ask the user for.

The list of releases, the file names each has been seen under, the compiler each ships, and prototypes and dev kit dumps as
material are in dc-sdk-decomp-guide: [VERSIONS.md](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/VERSIONS.md)
and [COMPILERS.md](https://github.com/consolesplayingconsoles/dc-sdk-decomp-guide/blob/main/COMPILERS.md). Nothing there is a
download, and the sources disclaimer in SKILL.md applies: the user decides what they are entitled to obtain and use.

What this skill's tools get from each release:

| release | in this skill |
|---|---|
| 0.40 Release 4 | first SH-4 libraries (778 signatures) |
| Release 4 (4.01) | 1,035 signatures |
| Set 5.05 | 690 signatures from the demo |
| 1.0B2 | 3,923 signatures |
| 1.00J | InstallShield 3 installer (`is3_extract.py`); 3,985 signatures |
| 1.42J | 2,943 signatures + 2,141 from its 13 prebuilt samples with maps |
| Release 8 (Europe) | 3,419 signatures |
| 1.55J | 3,953 signatures |
| Release 9 (Europe) | 5,883 signatures |
| Release 10.1 | 8,619 signatures; the build SDK of this skill's samples |
| 2.00J | 4,739 signatures |
| Release 11b (11a is the same file) | 8,506 signatures |
| Network SDK 1.04 | 1,533 signatures |
| Shinobi, Kamui library sources | 1,540 + 1,570 signatures |

When `sdk_scan.py` names the release, build with that release's `shc` (step 2's `SDK_PATH`), and say so in the repo's README.
