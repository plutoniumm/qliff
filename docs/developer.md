# Develop qliff

qliff is a Python package on a Rust core. The core is one extension, `qliff._core`, built with PyO3. Every task
goes through the `./do` script at the repository root.

## Set up the tools

You need Rust (cargo and rustc) and a conda env named `qliff1`. Create the env once:

```sh
conda create -y -n qliff1 python=3.12 numpy scipy pip
conda run -n qliff1 python -m pip install setuptools setuptools-rust wheel \
    stim pymatching ldpc beliefmatching tesseract-decoder
conda activate qliff1
```

stim, PyMatching, ldpc, beliefmatching and tesseract-decoder are the references the tests compare against. `./do` installs a missing build tool only into `qliff1`. In any other env it stops and says so.

## Run the tasks

Each task is one `./do` command:

```sh
./do develop            # build qliff/_core.abi3.so in place
./do check              # cargo check of the whole workspace
./do check mwpm         # one crate with its Python binding
./do test               # Rust unit tests, then the build, then every tests/<order>/test_*.py
./do test noise dem     # only tests/*/test_noise*.py and tests/*/test_dem*.py
./do test algo          # one order: algo, integration or stats
./do lint               # tools/lint.py and black --check; svelte-check and Vale when present
./do lint --fix         # black and tools/lint.py --fix
./do pyodide            # the browser wheel into docs/public/
./do docs               # the docs site
./do build              # every wheel and the sdist, no upload
./do deploy             # upload what ./do build made
```

`./do develop` and `./do test` build the dev profile: optimized (opt-level 3), with assertions and overflow checks
on, and no LTO. Never time that build. Time a release build, as a wheel has it (`[profile.release]` in
`Cargo.toml`). See [Compare the speed](/speed).

`./do check` needs no Python. [Release qliff](#release-qliff) gives the release steps.

## Run one test

The tests come in three orders, one folder each:

- `tests/algo/`: exact results, such as known answers, identities and golden digests of bytes for a fixed seed.
- `tests/integration/`: end-to-end runs, such as a surface code memory sampled and decoded.
- `tests/stats/`: a few laws checked by sampling, with bounds wide enough never to fail by chance.

`./do test` runs the test files `QLIFF_JOBS` at a time, each in its own process. The default is one file per 8 cores.

Name an order, a test file's area, one case or one crate:

```sh
./do test stats                                           # every tests/stats/test_*.py
./do test dem                                             # tests/*/test_dem.py and tests/*/test_dem_*.py
python -m unittest tests.algo.test_dem.<Case>.<test_name> # one test, after ./do develop
cargo test -p qliff-mwpm                                  # one crate's Rust tests, no Python
```

Tests carry markers from `tests/harness.py`:

- `@needs("stim")`: skips without that tool.
- `@slow`: runs only with `QLIFF_SLOW=1`.

`tests/integration/test_examples.py` runs four examples of the 1.0 API as written. Their shot counts stay small
unless `QLIFF_SLOW=1`.

`tests/_stim.py` has `to_stim(program)`: a Pauli program as a stim circuit, for the tests.

## Write the test reports

Set `MDR_OUT` to write one markdown report per test file, named `<order>-<area>.md`:

```sh
MDR_OUT=$PWD/docs/tests ./do test
```

Each report is a table, one row per test, from the test's docstring. The reports go under `docs/tests/` and are not
checked in.

## Find your way around

The Rust workspace:

- `crates/core`: pure Rust, no Python. The tableau engines, `Program`, `Dem`, `BitRows` and `BitMat`, the seed rules
  and `wire` (byte packing).
- `crates/glue`: the Python classes every binding shares.
- `crates/py`: the extension. It calls each crate's `register` and nothing else.
- One crate per package (`frame`, `shot`, `dem`, `mwpm`, `correlated`, `uf`, `bp`, `tesseract`, `trellis`, `tn`,
  `gf2`, `graph`). Each has pure Rust in `lib.rs` and its binding in `py.rs`, behind the `py` feature, exposing
  `register(m)`.

Packages do not depend on each other. The exceptions are `correlated`, which uses `mwpm`, and `frame`, which uses
`shot`.

In `crates/shot`:

- `run.rs`: a program's `Plan`, one `Shot`, and the leakage rules.
- `lib.rs`: batches, replay, estimates and `SimState`.

## Pass arrays to Rust

Arrays cross the boundary as little-endian `bytes` only (`qliff_core::wire`, `qliff._abi`):

- Bit tables are shot-major, packed in little bit order.
- There is no numpy crate and there are no Python lists.
- Bindings release the GIL.

## Build the docs

Build the site from `docs/`:

```sh
cd docs && npm run build
```

Each build does three things first:

1. `docs/.vitepress/api.py` writes the reference under `docs/api/` from the docstrings, with griffe. Nothing is
   imported. A reference page changes when a docstring does.
2. Every ```` ```python run ```` block runs once, standalone, in a fresh folder, with the env's Python. Its output and
   any image it saves show under the block. A failing block fails the build with its page and line.
3. The results are cached in `docs/.cache/run` by the block's code. Delete that folder to run every block again.

Each ```` ```python run ```` block also gets a **Run** button that runs it in the browser (`LivePython`, see
[Try in the browser](/try)). Mark a block that needs a data file, a package Pyodide lacks, or a long run as
```` ```python run nolive ````: it gets no button. Check every button with `node test/live.mjs` after a build.

`./do lint` runs Vale on the docs and the docstrings (`docs/.vale.ini`), as warnings.

Each release deploys to its own folder of the site. The version is `DOCS_VERSION`, else the first entry of
`docs/versions.json`. Deploy with `npm run deploy` from `docs/`.

## Release qliff

The version is in `[workspace.package]` of the root `Cargo.toml`. `setup.py` and `qliff.__version__` read it. You
build a release on your own machine and upload it to PyPI:

```sh
./do build              # cp311-abi3 wheels into wheelhouse/ (logs in wheelhouse/_logs/), the sdist into dist/
./do deploy             # twine check, then upload what ./do build made; the token is in .vscode/token.env
```

`./do build` makes these wheels, in parallel:

- macOS: arm64 on the machine, x86_64 cross-built.
- Windows: x86_64 and arm64, cross-built with [llvm-mingw](https://github.com/mstorsjo/llvm-mingw), unpacked in
  `.llvm-mingw/` (or `LLVM_MINGW`). No Windows wheel runs here: run `tools/smoke.py` on a Windows machine to check one.
- Linux: manylinux_2_28, aarch64 and x86_64, with cibuildwheel in a container. Each wheel runs `tools/smoke.py`.
  Without a container engine (colima), `./do build` skips them and says so.

`./do build` adds the Rust targets and installs cibuildwheel itself. rustup's cargo must come before
the conda env's on `PATH`.

Then deploy the docs from the release commit: put the version at the head of `docs/versions.json`, run `./do docs`,
and run `npm run deploy` in `docs/`.
