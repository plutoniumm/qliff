import os
import re
import subprocess
from pathlib import Path

from setuptools import find_packages, setup

# the version from Cargo.toml, which pyo3 also reads
_cargo = Path(__file__).parent.joinpath("Cargo.toml").read_text(encoding="utf-8")
VERSION = re.search(r'(?m)^version\s*=\s*"([^"]+)"', _cargo).group(1)

# setup_requires installs setuptools-rust and runs this file again, so the first pass lacks it
try:
    from setuptools_rust import Binding, RustExtension

    core = dict(path="crates/py/Cargo.toml", binding=Binding.PyO3, py_limited_api=True)
    rust_extensions = [RustExtension("qliff._core", **core)]
    target = os.environ.get("CARGO_BUILD_TARGET") or re.search(
        r"host: (\S+)", subprocess.run(["rustc", "-vV"], capture_output=True, text=True).stdout
    ).group(1)

    # strip std's debug info as cargo would, except on macOS (Cargo.toml says why)
    if "apple" not in target:
        os.environ.setdefault("CARGO_PROFILE_RELEASE_STRIP", "debuginfo")

    # QLIFF_LEVELS=1 adds an x86-64-v3 core (qliff/_cpu.py), the named target keeping the flag off build scripts
    if os.environ.get("QLIFF_LEVELS") and target.startswith("x86_64"):
        flags = f"{os.environ.get('RUSTFLAGS', '')} -Ctarget-cpu=x86-64-v3".strip()
        env = dict(os.environ, RUSTFLAGS=flags, CARGO_BUILD_TARGET=target, CARGO_TARGET_DIR="target/x86-64-v3")
        rust_extensions.append(RustExtension("qliff._core_v3", env=env, **core))
except ImportError as e:
    # a wheel without the core would install and then fail at import
    raise SystemExit("qliff builds a Rust extension: install setuptools-rust") from e

with open("README.md", encoding="utf-8") as fh:
    long_description = fh.read()

setup(
    name="qliff",
    version=VERSION,
    description=(
        "Clifford + noisy stabilizer simulator: noise-free and noisy "
        "(importance-sampled) stabilizer simulation with a native core."
    ),
    long_description=long_description,
    long_description_content_type="text/markdown",
    author="plutoniumm",
    author_email="haskell-game@manav.ch",
    url="https://github.com/plutoniumm/qliff",
    license="MIT",
    keywords=[
        "quantum",
        "clifford",
        "stabilizer",
        "simulator",
        "noise",
        "qec",
        "tableau",
    ],
    classifiers=[
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Rust",
        "Topic :: Scientific/Engineering :: Physics",
    ],
    python_requires=">=3.11",
    packages=find_packages(include=["qliff", "qliff.*"]),
    entry_points={"console_scripts": ["qliff = qliff.__main__:main"]},
    install_requires=["numpy"],
    extras_require={
        "dev": ["setuptools-rust", "twine", "black", "wheel"],
        "forensics": ["scipy"],
        "test": ["stim", "pymatching", "ldpc", "beliefmatching", "tesseract-decoder", "scipy"],
    },
    setup_requires=["setuptools-rust"],
    rust_extensions=rust_extensions,
    # one cp311-abi3 wheel per platform serves every Python >= 3.11 (pyo3's abi3-py311)
    options={"bdist_wheel": {"py_limited_api": "cp311"}},
    zip_safe=False,
)
