// node tests/pyodide.mjs <qliff wheel> [--light]: tests/pyodide_run.py inside Pyodide, in Node (no browser).
// node tests/pyodide.mjs <qliff wheel> --suite tests.algo.test_dem ...: those test modules, one JSON line a test.
// PYODIDE names pyodide.mjs when the npm package is not on node's path; numpy and scipy load from its folder.
import { appendFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const { loadPyodide } = await import(process.env.PYODIDE ?? "pyodide");
const [wheel, ...args] = process.argv.slice(2);
// QLIFF_STDLIB=<zip>: the docs' standard library (tools/browser_stdlib.py) in place of Pyodide's
const py = await loadPyodide(process.env.QLIFF_STDLIB ? { stdLibURL: process.env.QLIFF_STDLIB } : {});
if (process.env.QLIFF_STDLIB) py.runPython("import _qliff_stdlib");
await py.loadPackage(["numpy", "scipy", wheel], { messageCallback: () => {} });
py.FS.mkdirTree("/repo");
py.FS.mount(py.FS.filesystems.NODEFS, { root: fileURLToPath(new URL("..", import.meta.url)) }, "/repo");
py.globals.set("ARGS", py.toPy(args));
// QLIFF_SRC=1: the repo's qliff/*.py over the wheel's (the wheel's core), to try a Python change without a build
py.globals.set("SRC", !!process.env.QLIFF_SRC);
py.runPython(`import os, shutil, sys, sysconfig
if SRC:
    shutil.copytree("/repo/qliff", sysconfig.get_paths()["purelib"] + "/qliff", dirs_exist_ok=True, ignore=shutil.ignore_patterns("*.so", "__pycache__"))
import qliff
os.chdir("/repo")
sys.path.append("/repo")
from tests import pyodide_run
pyodide_run.suite(ARGS[1:]) if ARGS[:1] == ["--suite"] else pyodide_run.main(heavy="--light" not in ARGS)`);
// QLIFF_MODULES=<file>: append the name of every module the run imported (tools/browser_stdlib.py keeps those)
if (process.env.QLIFF_MODULES) {
  await py.runPythonAsync("pass");
  appendFileSync(process.env.QLIFF_MODULES, py.runPython("'\\n'.join(sorted(__import__('sys').modules))") + "\n");
}
