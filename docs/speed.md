# Compare the speed

Every number here was measured on the qliff 1.0 tree before its release, with benchmark scripts that the repository
no longer holds. Each section names its date and machine.

## Read the main table

The main table was taken on 2026-11-15 on the qliff 1.0 tree of that day:

- Apple M4 Max, 16 cores, macOS, Python 3.12.
- A release build with `-Ctarget-cpu=native`.
- Each entry in its own process, one at a time, the best of its repeats, wall clock.

qliff's Rust loops use every core. stim, PyMatching, ldpc and tesseract-decoder use one. The last column is qliff's
time over the reference's: under 1 is faster.

| Job | Case | qliff | Reference | qliff / reference |
| --- | --- | --- | --- | --- |
| Pauli detector sampling | surface d = 7, 21 rounds, X, 1e6 shots | 0.0103 s | stim 1.06 s | 0.010 |
| Pauli detector sampling | surface d = 11, 33 rounds, X, 1e6 shots | 0.0537 s | stim 8.30 s | 0.006 |
| Pauli detector sampling | bivariate bicycle [[144, 12, 12]], 12 rounds, X, 1e6 shots | 0.0294 s | stim 2.18 s | 0.013 |
| DEM build | surface d = 13, 50 rounds, six pieces, both bases, cold | 0.153 s | stim 1.90 s | 0.08 |
| mwpm | surface d = 11, 11 rounds, p = 0.005, 20,000 shots a basis | 0.0968 s | PyMatching 0.923 s | 0.10 |
| correlated | surface d = 11, 11 rounds, p = 0.005, 20,000 shots a basis | 0.311 s | PyMatching 2.42 s | 0.13 |
| uf | surface d = 11, 11 rounds, p = 0.005, 20,000 shots a basis | 0.0665 s | qliff mwpm 0.0963 s | 0.69 |
| bp | [[144, 12, 12]], 12 rounds, p = 0.001, 10 shots a basis, 100 iterations | 0.614 s | ldpc 7.39 s | 0.08 |
| bposd | [[144, 12, 12]], 12 rounds, p = 0.001, 10 shots a basis, 100 iterations | 0.639 s | ldpc 179 s | 0.004 |
| tesseract | surface d = 7, 7 rounds, p = 1e-3, 2 x 200 shots | 0.0153 s | tesseract-decoder 0.414 s | 0.04 |
| tableau | random Clifford, 1000 qubits, 20,000 gates, then measure all | 0.0137 s | stim 0.0238 s | 0.58 |
| circuit build | surface d = 13, 50 rounds, both bases | 0.00088 s | stim 0.00041 s | 2.17 |

The last row is slower than stim: building a circuit is the one job where qliff takes more than twice the
reference's time.

Read these rows with care:

- Jobs time both bases where the case says so.
- `tesseract` and `trellis` run on one core.

## Compare GPU against CPU

These were measured on 2026-11-27 on the qliff 1.0 tree of that day, release builds with `-Ctarget-cpu=native`. The
GPU machine is an NVIDIA GH200 with Grace CPU cores. The Mac is the Apple M4 Max above.

Pauli sampling with records, surface memory, 5 rounds, Z, `Depolarize(1e-3) + Readout(1e-3)`, seconds a call:

| d | Shots | GH200 | 64 Grace threads | M4 Max (Metal) | 16 M4 Max cores |
| --- | --- | --- | --- | --- | --- |
| 3 | 1e6 | 0.0005 | 0.0014 | 0.0104 | 0.0017 |
| 3 | 1e8 | 0.0203 | 0.0776 | 0.0807 | 0.1455 |
| 7 | 1e7 | 0.0166 | 0.0315 | 0.0500 | 0.0546 |
| 11 | 1e7 | 0.0491 | 0.0741 | 0.2289 | 0.1245 |

Below 1e6 shots the CPU wins on both machines. That is why `auto` takes the GPU from 1M shots with records.

BP on CUDA in f64, `Depolarize(2e-3)`, 50 iterations, surface memory d = 7, 4096 shots: 550 ms on the CPU, 107 ms on
the GH200. At d = 3 the CPU wins small batches, by about 10 ms a call at most. qliff takes the GPU at any batch.

TN at `max_bond=8` on the GH200, in batches: 0.074, 1.4, 6.2, 25 and 55 ms a shot at d = 3, 5, 7, 9 and 11. Every
shot got the CPU's decision.

With f32 the answers changed (d = 11: 13 of 128 shots differ), so the GPU path is f64 only.

The tableau sampler on a GPU wins on circuits with many noise sites a gate. On a device model of a 90-qubit
chip (521 gates, 6000 sites), 1e6 coupled shots took 0.676 s on the GH200 and 1.518 s on 70 Grace cores.

Surface codes, with many gates and fewer sites a gate, tie or lose.

Where each part runs: [Choose CPU or GPU](/machine#choose-cpu-or-gpu).

## Compare the AVX2 core

On an Intel Xeon Gold 6542Y, one thread, the AVX2 core samples 6 to 9% faster than the baseline core and decodes TN
1.9x faster. How qliff picks the core: [Load the AVX2 core](/machine#load-the-avx2-core).
