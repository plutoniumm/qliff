# Read the test reports

Each test file `tests/<order>/test_<area>.py` can write one report, `<order>-<area>.md`. A report is a table with one row per test:
the test, what it checks (its docstring), and its result. Failures get their tracebacks below the table.

Write the reports into this folder, then build the site:

```sh
MDR_OUT="$(pwd)/docs/tests" ./do test && (cd docs && npm run build)
```

The sidebar lists every report it finds here. The reports are not checked in, so a fresh checkout has none: run
the line above for current results. How the tests run: [Run one test](/developer#run-one-test).
