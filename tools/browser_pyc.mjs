// node tools/browser_pyc.mjs <wheel> <out>: the wheel with each .py replaced by the .pyc Pyodide's own Python compiles,
// which imports faster. PYODIDE names pyodide.mjs (default: docs/node_modules/pyodide).
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const here = fileURLToPath(new URL("..", import.meta.url));
const { loadPyodide } = await import(process.env.PYODIDE ?? `${here}docs/node_modules/pyodide/pyodide.mjs`);
const [src, dst] = process.argv.slice(2);
const py = await loadPyodide();
py.FS.writeFile("/tmp/in.whl", readFileSync(src));
py.runPython(`
import base64, compileall, hashlib, os, sysconfig, zipfile
zipfile.ZipFile("/tmp/in.whl").extractall("/tmp/w")
if not compileall.compile_dir("/tmp/w", ddir=sysconfig.get_paths()["purelib"], legacy=True, quiet=1):
    raise SystemExit("tools/browser_pyc.mjs: a module of the wheel does not compile")
rows, record = [], None
with zipfile.ZipFile("/tmp/out.whl", "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for root, _, files in sorted(os.walk("/tmp/w")):
        for f in sorted(files):
            path = os.path.join(root, f)
            name = os.path.relpath(path, "/tmp/w")
            if name.endswith(".dist-info/RECORD"):
                record = name
            if name.endswith(".py") or name == record:
                continue
            data = open(path, "rb").read()
            z.writestr(name, data)
            rows.append(f"{name},sha256={base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode()},{len(data)}")
    z.writestr(record, "\\n".join([*rows, f"{record},,"]) + "\\n")
`);
writeFileSync(dst, py.FS.readFile("/tmp/out.whl"));
