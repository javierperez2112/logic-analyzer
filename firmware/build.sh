#!/bin/sh
# Builds build/instrumento.uf2 with the Pico SDK installed by the VS Code extension (~/.pico-sdk).
set -e
cd "$(dirname "$0")"
P="$HOME/.pico-sdk"
to_win() { if command -v cygpath >/dev/null; then cygpath -m "$1"; else echo "$1"; fi; }
export PICO_SDK_PATH="$(to_win "$P/sdk/2.3.0")"
CMAKE="$(ls -d "$P"/cmake/v*/bin | head -1)/cmake"
"$CMAKE" -S . -B build -G Ninja \
  -DCMAKE_MAKE_PROGRAM="$(to_win "$P/ninja/v1.13.2/ninja")" \
  -DPICO_TOOLCHAIN_PATH="$(to_win "$P/toolchain/15_2_Rel1")" \
  -Dpioasm_DIR="$(to_win "$P/tools/2.3.0/pioasm")" \
  -Dpicotool_DIR="$(to_win "$P/picotool/2.3.0/picotool")" \
  -DCMAKE_BUILD_TYPE=Release
"$CMAKE" --build build
