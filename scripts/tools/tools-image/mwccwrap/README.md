# mwccwrap

Runs a CodeWarrior compiler plugin from the command line. The tools use it for a unit compiled with the CodeWarrior of
Katana R9, whose compiler is a plugin of the CodeWarrior program (`MW C-C++ SH.dll`), found in the SDK you supply. The tools
image builds it (`../Dockerfile`).

It is not this repository's work, and this folder is under its own terms, not the repository's:

- `mwccwrap` is by Luke Street (encounter): <https://github.com/encounter/mwccwrap>. Its notice is [`LICENSE`](LICENSE).
- The support for the SuperH plugin is by reshaped, from <https://github.com/reshaped/jet-set-radio> (`tools/mwccwrap`).
  The notice of that repository's tools is [`LICENSE.reshaped`](LICENSE.reshaped).

The source files are copied unchanged from `tools/mwccwrap` of reshaped's repository at commit
`fed6789237bde7be45fdf471760ac552bcdef5f0`. Both notices go into the image beside the built program.
