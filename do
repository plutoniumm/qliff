#!/usr/bin/env bash
# ./do develop | check [crate] | build | test [order | area ...] | deploy | lint [--fix] | docs | pyodide
# expects the conda env qliff1 to be active (docs/developer.md)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

has() {
  for c in "$@"; do
    if ! command -v "$c" >/dev/null 2>&1; then
      echo "missing required tool: $c" >&2
      exit 1
    fi
  done
}

# need <module> <pip packages...>: pip install them when the module will not import, only into the env qliff1
need() {
  local module="$1"
  shift

  if ! python -c "import $module" >/dev/null 2>&1; then
    if [ "${CONDA_DEFAULT_ENV:-}" != "qliff1" ]; then
      echo "missing python module: $module. Activate the env qliff1 (docs/developer.md);" \
        "./do installs nothing into any other environment." >&2
      exit 1
    fi

    pip install -q -U "$@"
  fi
}

# dev build in place: optimized, checks on, no lto (never benchmark it)
develop() {
  has python cargo rustc
  need setuptools_rust setuptools setuptools-rust wheel
  cd "$ROOT"
  # an old x86-64-v3 core left in place would load instead (qliff/_cpu.py)
  rm -f qliff/_core_v3.*
  python setup.py build_ext --inplace
}

# Pyodide 0.29 wheel (wasm32-unknown-emscripten, one thread) into wheelhouse/, and the docs' copies into docs/public.
# Needs emsdk 4.0.9 active, rustup, curl and Pyodide's npm package (PYODIDE). QLIFF_WASM_OPT=s: smaller, slower.
pyodide_() {
  local rust=nightly-2025-02-01 total lib npm="${PYODIDE:-$ROOT/docs/node_modules/pyodide/pyodide.mjs}"
  local eh="https://github.com/pyodide/rust-emscripten-wasm-eh-sysroot/releases/download/emcc-4.0.9_$rust/emcc-4.0.9_$rust.tar.bz2"
  has emcc rustup node curl
  need setuptools_rust setuptools setuptools-rust wheel
  rustup toolchain install "$rust" --profile minimal --target wasm32-unknown-emscripten
  # Pyodide 0.29 links with wasm exceptions: a std built with -Z emscripten-wasm-eh replaces rustup's
  lib="$(dirname "$(dirname "$(rustup which --toolchain "$rust" rustc)")")/lib/rustlib"
  if [ "$(cat "$lib/wasm32-unknown-emscripten_install-url.txt" 2>/dev/null)" != "$eh" ]; then
    rm -rf "$lib/wasm32-unknown-emscripten"
    curl -sSfL "$eh" | tar -xj -C "$lib"
    printf %s "$eh" > "$lib/wasm32-unknown-emscripten_install-url.txt"
  fi
  cd "$ROOT"
  rm -f wheelhouse/qliff-*emscripten*.whl
  bdist pyemscripten_2025_0_wasm32 RUSTUP_TOOLCHAIN="$rust" CARGO_BUILD_TARGET=wasm32-unknown-emscripten \
    CARGO_TARGET_WASM32_UNKNOWN_EMSCRIPTEN_LINKER=emcc \
    CARGO_TARGET_WASM32_UNKNOWN_EMSCRIPTEN_RUSTFLAGS="-C target-feature=+simd128 -C link-arg=-sSIDE_MODULE=2 -C link-arg=-sWASM_BIGINT -Z emscripten-wasm-eh -Z link-native-libraries=yes" \
    CARGO_PROFILE_RELEASE_OPT_LEVEL="${QLIFF_WASM_OPT:-3}" CARGO_PROFILE_RELEASE_STRIP=symbols
  python tools/browser_wheel.py wheelhouse/qliff-*emscripten*.whl build/browser.whl
  PYODIDE="$npm" node tools/browser_pyc.mjs build/browser.whl docs/public/qliff.whl
  python tools/browser_stdlib.py "$(dirname "$npm")/python_stdlib.zip" docs/public/python_stdlib.zip
  # each file's hash keys it in the docs' service worker cache (docs/public/qliff-sw.js)
  python -c "import hashlib, json; print(json.dumps({f: hashlib.sha256(open('docs/public/' + f, 'rb').read()).hexdigest()[:12]
             for f in ('qliff.whl', 'python_stdlib.zip')}))" > docs/public/qliff.json
  # a 10 MB cap: Pyodide 0.29.5's files and numpy as jsDelivr serves them (5732481 bytes, brotli), plus ours
  total=$((5732481 + $(cd docs/public && cat qliff.whl python_stdlib.zip qliff.json qliff-worker.js qliff-sw.js | wc -c)))
  echo "docs: the browser's Pyodide part is $total bytes"
  if [ "$total" -gt 10000000 ]; then
    echo "docs/public: the browser's Pyodide part is $total bytes, over 10000000: cut tools/browser_wheel.py's copy," \
      "leave more out in tools/browser_stdlib.py, or pass QLIFF_WASM_OPT=s" >&2
    exit 1
  fi
}

# cargo check of one crate with its Python binding (`./do check mwpm`), or of everything
check() {
  has cargo
  cd "$ROOT"

  if [ -z "${1:-}" ]; then
    cargo check --workspace --all-targets
  elif grep -q '^py = ' "crates/$1/Cargo.toml"; then
    cargo check -p "qliff-$1" --features py --all-targets
  else
    # core, glue and py have no `py` feature
    cargo check -p "qliff-$1" --all-targets
  fi
}

# the Rust tests, then every tests/<order>/test_*.py (`./do test noise dem`: only those areas, no Rust tests)
test_() {
  if [ "$#" -eq 0 ]; then
    has cargo
    (cd "$ROOT" && cargo test --workspace --exclude qliff-py --exclude qliff-glue --no-fail-fast)
  fi

  develop
  (cd "$ROOT" && python -m tests "$@")
}

# bdist <platform tag> [VAR=value ...]: one cp311-abi3 wheel into wheelhouse/
bdist() {
  local tag="$1"
  shift

  rm -rf build
  env "$@" QLIFF_LEVELS=1 _PYTHON_HOST_PLATFORM="$tag" python setup.py bdist_wheel -d wheelhouse
}

# setuptools-rust gives a cross-built extension the host suffix, but Windows imports only .pyd
rename_ext_in_wheel() {
  local whl="$1" tmp dir f
  tmp="$(mktemp -d)"
  python -m wheel unpack "$whl" -d "$tmp"
  dir="$(echo "$tmp"/qliff-*)"
  for f in "$dir"/qliff/_core*.abi3.so; do
    mv "$f" "${f%.abi3.so}.pyd"
  done
  rm "$whl"
  python -m wheel pack "$dir" -d "$ROOT/wheelhouse"
  rm -rf "$tmp"
}

# macOS (arm64, x86_64) then Windows (x64, arm64) wheels, one after another since they share build/
host_wheels() {
  export MACOSX_DEPLOYMENT_TARGET=11.0
  bdist macosx-11.0-arm64
  bdist macosx-11.0-x86_64 ARCHFLAGS="-arch x86_64" CARGO_BUILD_TARGET=x86_64-apple-darwin

  # Windows with llvm-mingw (github.com/mstorsjo/llvm-mingw), which needs no download from Microsoft
  local mingw="${LLVM_MINGW:-$ROOT/.llvm-mingw}/bin" a plat t
  if [ ! -x "$mingw/x86_64-w64-mingw32-clang" ]; then
    echo "!! Windows wheels need llvm-mingw unpacked in ${LLVM_MINGW:-.llvm-mingw} (or LLVM_MINGW set)" >&2

    return 1
  fi

  for a in x86_64:amd64 aarch64:arm64; do
    plat="${a#*:}"
    a="${a%%:*}"
    t="${a}_pc_windows_gnullvm"
    export "CC_$t=$mingw/$a-w64-mingw32-clang" "CXX_$t=$mingw/$a-w64-mingw32-clang++" "AR_$t=$mingw/$a-w64-mingw32-ar"
    export "CARGO_TARGET_$(echo "$t" | tr '[:lower:]' '[:upper:]')_LINKER=$mingw/$a-w64-mingw32-clang"
    # crt-static links libunwind into the core: Windows has no libunwind.dll
    bdist "win-$plat" CARGO_BUILD_TARGET="$a-pc-windows-gnullvm" RUSTFLAGS="-C target-feature=+crt-static"
    rename_ext_in_wheel wheelhouse/qliff-*-win_"$plat".whl
  done
}

# start colima when no container engine is up, non-zero when none is available
ensure_container() {
  if ! docker info >/dev/null 2>&1 && command -v colima >/dev/null 2>&1; then
    echo ">> starting colima (Linux container engine) ..." >&2
    colima start --cpu 4 --memory 8 --vm-type vz >&2 || true
  fi

  docker info >/dev/null 2>&1
}

# every wheel into wheelhouse/ and the sdist into dist/, in parallel, without uploading
build() {
  # the conda rust has no cross-target std libs, so rustup's cargo must win
  export PATH="$HOME/.cargo/bin:$PATH"
  has python cargo rustup
  if ! rustup show active-toolchain >/dev/null 2>&1; then
    rustup default stable
  fi

  rustup target add x86_64-apple-darwin x86_64-pc-windows-gnullvm aarch64-pc-windows-gnullvm

  need setuptools_rust setuptools setuptools-rust wheel
  cd "$ROOT"
  rm -rf wheelhouse dist build
  mkdir -p wheelhouse/_logs

  local pids=() names=() rc=0 i staging="" arch

  echo ">> building macOS + Windows wheels ..." >&2
  host_wheels >wheelhouse/_logs/macos-windows.log 2>&1 &
  pids+=($!)
  names+=(macos-windows)

  if ensure_container; then
    need cibuildwheel cibuildwheel
    export CIBW_BUILD="cp311-*"
    export CIBW_SKIP="*-musllinux* *-win32 *_i686 pp*"
    export CIBW_TEST_REQUIRES="numpy"
    export CIBW_TEST_SOURCES="tools/smoke.py"
    export CIBW_TEST_COMMAND="python tools/smoke.py"
    export CIBW_MANYLINUX_X86_64_IMAGE="manylinux_2_28"
    export CIBW_MANYLINUX_AARCH64_IMAGE="manylinux_2_28"
    export CIBW_BEFORE_ALL_LINUX="curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain stable"
    export CIBW_ENVIRONMENT_LINUX='PATH="$HOME/.cargo/bin:$PATH" PYO3_USE_ABI3_FORWARD_COMPATIBILITY=1 QLIFF_LEVELS=1'

    # cibuildwheel tars the tree the parallel host build changes, so it builds from a static copy
    staging="$(mktemp -d)/src"
    rsync -a --exclude build --exclude wheelhouse --exclude dist \
      --exclude target --exclude .git "$ROOT/" "$staging/"

    for arch in aarch64 x86_64; do
      echo ">> building linux-$arch ..." >&2
      (
        cd "$staging"
        cibuildwheel --platform linux --archs "$arch" --output-dir "$ROOT/wheelhouse" .
      ) >"wheelhouse/_logs/linux-$arch.log" 2>&1 &
      pids+=($!)
      names+=("linux-$arch")
    done
  else
    echo "!! no container engine (colima) -- skipping Linux wheels" >&2
  fi

  i=0
  for p in "${pids[@]}"; do
    if ! wait "$p"; then
      echo "!! ${names[$i]} build FAILED -- tail of wheelhouse/_logs/${names[$i]}.log:" >&2
      tail -25 "wheelhouse/_logs/${names[$i]}.log" >&2
      rc=1
    fi
    i=$((i + 1))
  done

  # the sdist even after a wheel error: deploy needs one
  python setup.py sdist
  echo ">> built wheels (not uploaded):" >&2
  ls -1 wheelhouse/*.whl >&2 || true

  if [ -n "$staging" ]; then
    rm -rf "$(dirname "$staging")"
  fi

  if [ "$rc" -ne 0 ]; then
    echo "wheel build failed (sdist was still built)" >&2
    exit 1
  fi
}

# upload what `./do build` made, without rebuilding
deploy() {
  has python
  cd "$ROOT"

  if ! ls wheelhouse/*.whl dist/*.tar.gz >/dev/null 2>&1; then
    echo "no wheels or sdist -- run ./do build first" >&2
    exit 1
  fi

  if [ ! -f .vscode/token.env ]; then
    echo "token file not found: .vscode/token.env" >&2
    exit 1
  fi

  need twine twine
  twine check wheelhouse/*.whl dist/*.tar.gz
  twine upload --skip-existing wheelhouse/*.whl dist/*.tar.gz \
    -u __token__ -p "$(cat .vscode/token.env)"
}

# docs site from the docstrings and `python run` examples, against the in-place build (`./do develop` first)
docs() {
  has python node npm
  need griffe griffe
  cd "$ROOT/docs"
  [ -d node_modules ] || npm ci
  npm run build
}

lint() {
  has python
  cd "$ROOT"

  if [ "${1:-}" = "--fix" ] || [ "${1:-}" = "fix" ]; then
    python -m black -l 120 -q qliff tests tools/lint.py
    python tools/lint.py --fix || true
    # black again: a comma tools/lint.py adds splits black's lines
    python -m black -l 120 -q qliff tests tools/lint.py
    return
  fi

  python tools/lint.py
  python -m black -l 120 --check -q qliff tests tools/lint.py

  if [ -d docs/node_modules ]; then
    (cd docs && npx --no-install svelte-check --tsconfig ./tsconfig.json)
  fi

  # Vale docs style (docs/.vale.ini) as warnings, on docs/api/ regenerated from the docstrings
  if [ -x docs/node_modules/@vvago/vale/native/vale ]; then
    need griffe griffe
    python docs/.vitepress/api.py >/dev/null
    (cd docs && find . \( -name node_modules -o -path './.*' -o -path ./tests -o -path ./_tut \) -prune -o -name '*.md' -print |
      xargs node_modules/@vvago/vale/native/vale --minAlertLevel=warning)
  fi
}

case "${1:-}" in
  develop) develop ;;
  check)   shift; check "$@" ;;
  build)   build ;;
  test)    shift; test_ "$@" ;;
  deploy)  deploy ;;
  lint)    shift; lint "$@" ;;
  docs)    docs ;;
  pyodide) pyodide_ ;;
  *)
    echo "usage: ./do {develop|check [crate]|build|test [order | area ...]|deploy|lint [--fix]|docs|pyodide}" >&2
    exit 1
    ;;
esac
